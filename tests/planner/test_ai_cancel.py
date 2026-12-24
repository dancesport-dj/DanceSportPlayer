#!/usr/bin/env python3
"""An AI playlist run can be stopped.

Run:  py -m unittest tests.planner.test_ai_cancel -v

A run is two turns, each on up to two backends with three retries between
them, and nothing could end it early: the button stayed greyed out until the
thread gave up on its own. Stopping now kills a `claude -p` that is still
thinking, cuts a retry wait short and never starts the fallback.
"""
import http.client
import json
import ntpath
import os
import socket
import subprocess
import tempfile
import threading
import time
import unittest
from unittest import mock

os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_ai_cancel_"))

from planner.generate import ai, llm, llm_backend
from tests.planner.test_tls import has_certifi_roots


class _Proc:
    """A `claude -p` that thinks forever — until it is killed."""

    def __init__(self, on_wait=None):
        self.killed = False
        self.waits = 0
        self.on_wait = on_wait
        self.returncode = None

    def communicate(self, input=None, timeout=None):
        if self.killed:
            return "", ""
        self.waits += 1
        if self.on_wait:
            self.on_wait()
        raise subprocess.TimeoutExpired("claude", timeout)

    pid = 4242

    def kill(self):
        self.killed = True
        self.returncode = 1


class _ShimProc(_Proc):
    """The claude.cmd npm shim: kill() ends cmd.exe, but the node it started
    keeps the pipes open, so draining them waits for node."""

    def __init__(self, **kw):
        super().__init__(**kw)
        self.node_alive = threading.Event()
        self.node_alive.set()
        self.node_dead = threading.Event()

    def kill_node(self):
        self.node_alive.clear()
        self.node_dead.set()

    def communicate(self, input=None, timeout=None):
        if not self.killed:
            return super().communicate(input, timeout)
        if self.node_alive.is_set():
            if timeout is None:
                # The real one would wait forever; 10 s stands in for that.
                self.node_dead.wait(10)
                raise AssertionError("drained the pipes with no timeout")
            if not self.node_dead.wait(timeout):
                raise subprocess.TimeoutExpired("claude", timeout)
        return "", ""


class _Answers:
    """A `claude -p` that answers at once."""
    pid = 4242
    returncode = 0

    def communicate(self, input=None, timeout=None):
        return "the answer", ""


class CliFolderTest(unittest.TestCase):

    @unittest.skipUnless(os.name == "nt", "only Windows refuses to delete an open file")
    def test_a_file_left_open_in_its_folder_keeps_the_answer(self):
        """Review 2026-11-29: a file the CLI (or a node it left behind) still
        held open in its empty folder made the cleanup raise PermissionError,
        after the answer was in, and the run counted as failed."""
        held = []

        def start(*_a, cwd, **_kw):
            f = open(os.path.join(cwd, "lock"), "w")   # noqa: SIM115 (held open on purpose)
            held.append(f)
            self.addCleanup(f.close)
            return _Answers()

        with mock.patch.object(llm_backend, "resolve_claude_bin", return_value="claude.exe"), \
             mock.patch.object(llm_backend.subprocess, "Popen", side_effect=start):
            self.assertEqual(llm_backend.call_claude_cli("hi"), "the answer")


class CliCancelTest(unittest.TestCase):

    def _run(self, proc, run=None, **kw):
        with mock.patch.object(llm_backend, "resolve_claude_bin", return_value="claude.exe"), \
             mock.patch.object(llm_backend.subprocess, "Popen", return_value=proc), \
             mock.patch.object(llm_backend.subprocess, "run", run or mock.Mock()):
            return llm_backend.call_claude_cli("hi", **kw)

    # ===== Acceptance criteria =====
    def test_stopping_the_npm_shim_kills_its_whole_tree_on_windows(self):
        cancel = threading.Event()
        proc = _ShimProc(on_wait=cancel.set)
        run = mock.Mock(side_effect=lambda *_a, **_kw: proc.kill_node())
        started = time.monotonic()
        with mock.patch.object(llm_backend, "WINDOWS", True), self.assertRaises(llm_backend.Cancelled):
            self._run(proc, run=run, cancel=cancel, timeout=600)
        self.assertLess(time.monotonic() - started, 3)
        program, *switches = run.call_args.args[0]
        self.assertEqual(switches, ["/T", "/F", "/PID", "4242"])
        # Review 2026-12-22 PG7: a bare name is looked up in the current folder first.
        self.assertTrue(ntpath.isabs(program), program)
        self.assertEqual(ntpath.basename(program), "taskkill.exe")

    def test_a_tree_that_outlives_the_kill_does_not_hang_the_stop(self):
        cancel = threading.Event()
        proc = _ShimProc(on_wait=cancel.set)    # taskkill leaves node running
        started = time.monotonic()
        with mock.patch.object(llm_backend, "WINDOWS", True), \
             mock.patch.object(llm_backend, "DRAIN_SECS", 0.2), \
             self.assertRaises(llm_backend.Cancelled):
            self._run(proc, cancel=cancel, timeout=600)
        self.assertLess(time.monotonic() - started, 3)

    def test_a_timeout_that_outlives_the_kill_does_not_hang_either(self):
        proc = _ShimProc()
        started = time.monotonic()
        with mock.patch.object(llm_backend, "WINDOWS", True), \
             mock.patch.object(llm_backend, "DRAIN_SECS", 0.2), \
             self.assertRaises(subprocess.TimeoutExpired):
            self._run(proc, timeout=0)
        self.assertLess(time.monotonic() - started, 3)

    # ===== Core behavior =====
    def test_off_windows_the_cli_is_killed_without_taskkill(self):
        cancel = threading.Event()
        proc = _Proc(on_wait=cancel.set)
        run = mock.Mock()
        with mock.patch.object(llm_backend, "WINDOWS", False), self.assertRaises(llm_backend.Cancelled):
            self._run(proc, run=run, cancel=cancel, timeout=600)
        self.assertTrue(proc.killed)
        run.assert_not_called()

    def test_stopping_kills_the_cli_that_is_still_thinking(self):
        cancel = threading.Event()
        proc = _Proc(on_wait=cancel.set)      # stop is pressed while it runs
        with self.assertRaises(llm_backend.Cancelled):
            self._run(proc, cancel=cancel, timeout=600)
        self.assertTrue(proc.killed)
        self.assertEqual(proc.waits, 1)

    def test_the_timeout_still_ends_it(self):
        proc = _Proc()
        with self.assertRaises(subprocess.TimeoutExpired):
            self._run(proc, timeout=0)
        self.assertTrue(proc.killed)


class AskCancelTest(unittest.TestCase):

    def setUp(self):
        self.cfg = {"api_key": "k", "model": "m",
                    "base_url": "https://api.mammouth.ai/v1"}

    def _ask(self, cli, chat, cancel):
        with mock.patch.object(llm, "call_claude_cli", cli), \
             mock.patch.object(ai, "load_openrouter_config",
                               return_value=self.cfg), \
             mock.patch.object(ai, "openrouter_chat", chat):
            return llm._ask("s", "u", model="opus", config_dir="", timeout=5,
                            cancel=cancel)

    def test_a_stop_during_the_retry_wait_ends_it_without_the_fallback(self):
        cancel = threading.Event()

        def overloaded(*_a, **_kw):
            cancel.set()
            raise RuntimeError("HTTP 529: overloaded")

        cli = mock.Mock(side_effect=overloaded)
        chat = mock.Mock(return_value="from the other")
        started = time.monotonic()
        with self.assertRaises(llm_backend.Cancelled):
            self._ask(cli, chat, cancel)
        self.assertLess(time.monotonic() - started, 5, "the 10 s wait was cut short")
        self.assertEqual(cli.call_count, 1)
        chat.assert_not_called()

    def test_a_request_cut_short_by_the_stop_is_no_failure(self):
        """The stop shuts the socket. Off Windows the read under way then ends
        as a short answer (CI, Linux, 2026-12-24), and the run was reported as
        "Both backends failed"."""
        cancel = threading.Event()

        def cut_short(*_a, **_kw):
            cancel.set()
            raise http.client.IncompleteRead(b"{", 9)

        with self.assertRaises(llm_backend.Cancelled):
            self._ask(mock.Mock(side_effect=RuntimeError("no CLI")),
                      mock.Mock(side_effect=cut_short), cancel)

    def test_an_answer_that_lands_after_the_stop_is_thrown_away(self):
        cancel = threading.Event()

        def late(*_a, **_kw):
            cancel.set()
            return "too late"

        with self.assertRaises(llm_backend.Cancelled):
            self._ask(mock.Mock(side_effect=late), mock.Mock(), cancel)

    def test_a_stopped_search_round_is_not_swept_over(self):
        cancel = threading.Event()
        cancel.set()
        with mock.patch.object(llm, "_ask", side_effect=llm_backend.Cancelled()), self.assertRaises(llm_backend.Cancelled):
            llm.search_rows("rules", "task", [], cancel=cancel)


class HttpsTrustTest(unittest.TestCase):
    """On a Mac, Python has no CA file of its own: an https host answered
    "certificate verify failed" until certifi's roots came along."""

    def _answer(self, payload):
        body = json.dumps(payload).encode()
        return mock.MagicMock(__enter__=lambda s: mock.Mock(read=lambda: body, headers={}),
                              __exit__=lambda s, *a: False)

    def test_the_model_list_is_fetched_with_certifi_too(self):
        with mock.patch.object(ai.urllib.request, "urlopen",
                               return_value=self._answer({"data": []})) as urlopen:
            ai.openrouter_free_models(base_url="https://openrouter.ai/api/v1")
        self.assertTrue(has_certifi_roots(urlopen.call_args.kwargs["context"]))

    def test_the_chat_is_sent_with_certifi_too(self):
        reply = {"choices": [{"message": {"content": "ok"}}]}
        with mock.patch.object(ai.urllib.request, "urlopen",
                               return_value=self._answer(reply)) as urlopen:
            ai.openrouter_chat("k", "m", "s", "u", base_url="https://openrouter.ai/api/v1")
        self.assertTrue(has_certifi_roots(urlopen.call_args.kwargs["context"]))

    def test_a_stoppable_chat_is_sent_with_certifi_too(self):
        handler = ai._KeptHttps([])
        self.assertTrue(has_certifi_roots(handler.tls))


class HttpCancelTest(unittest.TestCase):
    """The fallback host's request was the one thing a stop could not end: it
    sat in urlopen for its whole timeout (600 s in a run). A stop now shuts
    its socket, so the run ends at once and the host sees the client leave."""

    def setUp(self):
        self.srv = socket.create_server(("127.0.0.1", 0))
        self.addCleanup(self.srv.close)
        self.hung_up = threading.Event()
        self.first_bytes = b""
        threading.Thread(target=self._never_answer, daemon=True).start()
        self.base = f"http://127.0.0.1:{self.srv.getsockname()[1]}/v1"

    def _never_answer(self):
        """Takes the request, sends no more than `first_bytes`, notes when the
        client hangs up."""
        try:
            conn, _addr = self.srv.accept()
        except OSError:
            return
        with conn:
            conn.settimeout(10)
            try:
                conn.sendall(self.first_bytes)
                while conn.recv(65536):
                    pass
                self.hung_up.set()
            except OSError:
                self.hung_up.set()

    def _stop_soon(self):
        cancel = threading.Event()
        timer = threading.Timer(0.3, cancel.set)
        timer.start()
        self.addCleanup(timer.cancel)
        return cancel

    def test_a_stop_cuts_the_chat_request_on_the_wire(self):
        cancel = self._stop_soon()
        started = time.monotonic()
        with self.assertRaises(OSError):
            ai.openrouter_chat("k", "m", "s", "u", timeout=30,
                               base_url=self.base, cancel=cancel)
        self.assertLess(time.monotonic() - started, 5, "not the 30 s timeout")
        self.assertTrue(self.hung_up.wait(5), "the host saw no hang-up")

    def test_a_stop_while_the_fallback_waits_ends_the_run(self):
        cancel = self._stop_soon()
        cfg = {"api_key": "k", "model": "m", "base_url": self.base}
        started = time.monotonic()
        with mock.patch.object(llm, "call_claude_cli",
                               side_effect=RuntimeError("no CLI")), \
             mock.patch.object(ai, "load_openrouter_config", return_value=cfg), \
             self.assertRaises(llm_backend.Cancelled):
            llm._ask("s", "u", model="opus", config_dir="", timeout=30,
                     cancel=cancel)
        self.assertLess(time.monotonic() - started, 5, "not the 30 s timeout")

    def _paint_until_stopped(self):
        cancel = self._stop_soon()
        cfg = {"api_key": "k", "model": "m", "base_url": self.base}
        started = time.monotonic()
        with mock.patch.object(llm, "call_cli_on_picture", side_effect=RuntimeError("no CLI")), \
             mock.patch.object(ai, "load_openrouter_config", return_value=cfg), \
             mock.patch.object(ai, "is_openrouter", return_value=True), \
             mock.patch.object(ai, "IMAGE_TIMEOUT", 30), \
             self.assertRaises(llm_backend.Cancelled):
            llm.paint_picture("paint it", "flyer.jpg", [], image_model="img",
                              check=lambda _data: None, model="opus", config_dir="",
                              cancel=cancel)
        self.assertLess(time.monotonic() - started, 5, "the picture was waited for")

    def test_a_stop_while_the_host_paints_ends_the_run(self):
        """Review 2026-12-22 PG8: ⏹ Stop stayed on "Stopping…" until the
        picture was there, up to three minutes."""
        self._paint_until_stopped()
        self.assertTrue(self.hung_up.wait(5), "the host saw no hang-up")

    def test_a_stop_while_the_picture_comes_in_ends_the_run(self):
        self.first_bytes = b'HTTP/1.1 200 OK\r\nContent-Length: 9999\r\n\r\n{"data": ['
        self._paint_until_stopped()


if __name__ == "__main__":
    unittest.main(verbosity=2)
