#!/usr/bin/env python3
"""💾 A settings save leaves the GUI thread (review 2026-12-03, P3).

JsonStore.write syncs gui_settings.json to disk and waits out a scanner's lock
for up to ¾ s; some sixty callers save on the GUI thread, several of them while
the music plays. The write now goes through a thread of its own; callers that
need the real result use save_settings_now, and the quit flushes it.

The suite runs every other test with DANCEPLAYLIST_SYNC_SETTINGS=1 (tests/
__init__.py), so a test that reads the file right after a click still finds it.
These tests build their own writer with the thread switched on.

Run:  .venv/Scripts/python.exe -m unittest tests.shared.test_settings_writer -v
"""
import threading
import unittest
from unittest import mock

from shared import stores


class _Store:
    """Records what reached the disk and on which thread; `gate` holds the
    first write until the test lets it go."""

    def __init__(self, ok=True):
        self.ok = ok
        self.docs = []
        self.threads = []
        self.gate = threading.Event()
        self.gate.set()
        self.started = threading.Event()

    def write(self, doc):
        self.started.set()
        self.gate.wait(10)
        self.docs.append(doc)
        self.threads.append(threading.current_thread())
        return self.ok


class _GoWhenTheTestWaits:
    """The writer's condition, which lets the held request go the moment the
    test's own thread starts waiting on it: write_now waiting is the cue."""

    def __init__(self, cond, go):
        self.cond = cond
        self.go = go
        self.test_thread = threading.current_thread()

    def __enter__(self):
        return self.cond.__enter__()

    def __exit__(self, *exc):
        return self.cond.__exit__(*exc)

    def notify_all(self):
        self.cond.notify_all()

    def wait_for(self, predicate, timeout=None):
        if threading.current_thread() is self.test_thread:
            self.go.set()
        return self.cond.wait_for(predicate, timeout)


def _writer(store):
    return stores.SettingsWriter(store, inline=False)


class SettingsWriterTest(unittest.TestCase):

    # ===== Acceptance criteria =====

    def test_the_write_happens_off_the_calling_thread(self):
        store = _Store()
        w = _writer(store)
        w.post({"a": 1})
        self.assertTrue(w.flush(10))
        self.assertEqual(store.docs, [{"a": 1}])
        self.assertIsNot(store.threads[0], threading.current_thread())

    def test_save_settings_does_not_write_on_the_caller_thread(self):
        store = _Store()
        w = _writer(store)
        with mock.patch.object(stores, "SETTINGS_WRITER", w):
            self.assertTrue(stores.save_settings({"b": 2}))
            self.assertTrue(w.flush(10))
        self.assertEqual(store.docs, [{"b": 2}])
        self.assertIsNot(store.threads[0], threading.current_thread())

    def test_save_settings_now_returns_the_real_result(self):
        store = _Store(ok=False)
        w = _writer(store)
        with mock.patch.object(stores, "SETTINGS_WRITER", w):
            self.assertFalse(stores.save_settings_now({"c": 3}, report=False))
        self.assertEqual(store.docs, [{"c": 3}])

    # ===== Core behavior =====

    def test_only_the_last_waiting_request_is_written(self):
        store = _Store()
        store.gate.clear()
        w = _writer(store)
        w.post({"n": 1})
        self.assertTrue(store.started.wait(10))   # n=1 is being written
        w.post({"n": 2})
        w.post({"n": 3})
        store.gate.set()
        self.assertTrue(w.flush(10))
        self.assertEqual(store.docs, [{"n": 1}, {"n": 3}])

    def test_the_caller_may_change_its_dict_after_posting(self):
        store = _Store()
        store.gate.clear()
        w = _writer(store)
        doc = {"list": [1]}
        w.post(doc)
        doc["list"].append(2)
        doc["new"] = True
        store.gate.set()
        self.assertTrue(w.flush(10))
        self.assertEqual(store.docs, [{"list": [1]}])

    def test_a_failed_background_write_tells_the_hook(self):
        told = []
        stores.report_settings_failures(lambda: told.append(1))
        self.addCleanup(stores.report_settings_failures, None)
        w = _writer(_Store(ok=False))
        w.post({}, report=True)
        self.assertTrue(w.flush(10))
        self.assertEqual(told, [1])

    def test_a_failed_write_without_report_tells_nobody(self):
        told = []
        stores.report_settings_failures(lambda: told.append(1))
        self.addCleanup(stores.report_settings_failures, None)
        w = _writer(_Store(ok=False))
        w.post({}, report=False)
        self.assertTrue(w.flush(10))
        self.assertEqual(told, [])

    def test_save_now_lands_after_a_save_still_waiting(self):
        store = _Store()
        store.gate.clear()
        w = _writer(store)
        w.post({"n": 1})
        self.assertTrue(store.started.wait(10))
        w.post({"n": 2})
        result = []
        t = threading.Thread(target=lambda: result.append(w.write_now({"n": 3})))
        t.start()
        store.gate.set()
        t.join(10)
        self.assertEqual(result, [True])
        self.assertEqual(store.docs[-1], {"n": 3})

    def test_save_now_lands_after_a_save_taken_but_not_yet_writing(self):
        # Review 2026-12-04: the thread had taken the older request and let go
        # of the condition, but not yet of the disk; write_now slipped in
        # between and the older request then overwrote it.
        store = _Store()
        w = _writer(store)
        taken, go = threading.Event(), threading.Event()
        carry_out = w._carry_out

        def held_carry_out(op):
            taken.set()
            go.wait(10)
            carry_out(op)

        w._carry_out = held_carry_out
        w.cond = _GoWhenTheTestWaits(w.cond, go)
        w.post({"n": 1})
        self.assertTrue(taken.wait(10))
        self.assertTrue(w.write_now({"n": 2}))
        go.set()
        self.assertTrue(w.flush(10))
        self.assertEqual(store.docs, [{"n": 1}, {"n": 2}])

    def test_reading_the_settings_waits_for_a_save_still_on_its_way(self):
        # load_settings right after a save (the venue pack, the export) must
        # not read the file from before it.
        calls = []
        w = _writer(_Store())
        with mock.patch.object(stores, "SETTINGS_WRITER", w), \
                mock.patch.object(w, "flush", lambda *a, **k: calls.append("flush") or True), \
                mock.patch.object(stores.SETTINGS, "read",
                                  lambda: calls.append("read") or {"x": 1}):
            self.assertEqual(stores.read_settings(), {"x": 1})
        self.assertEqual(calls, ["flush", "read"])

    # ===== Coverage and null checks =====

    def test_inline_mode_writes_on_the_calling_thread(self):
        store = _Store()
        w = stores.SettingsWriter(store, inline=True)
        w.post({"d": 4})
        self.assertEqual(store.threads, [threading.current_thread()])

    def test_the_suite_runs_the_shared_writer_inline(self):
        self.assertTrue(stores.SETTINGS_WRITER.inline)


if __name__ == "__main__":
    unittest.main()
