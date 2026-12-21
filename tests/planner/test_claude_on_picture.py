#!/usr/bin/env python3
"""The presenter's ✨ colours and 🖼 landscape go through the claude CLI too.

Run:  py -m unittest tests.planner.test_claude_on_picture -v

claude works in a temp folder that holds only a copy of the picture: for the
colours it may only read it, for the landscape it may also run Python and
write out.png there. The host stays the other tier, in the order ⚙ Settings →
🤖 AI sets. Marcel: "cli like claude can make a picture with scripts so try it
this way".
"""
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_claude_pic_"))

from planner.generate import ai, llm, llm_backend

FLYER = b"\xff\xd8 flyer bytes"
PAINTED = b"\x89PNG painted bytes"


class FakeClaude:
    """Stands in for subprocess.Popen: records the call and the folder's
    files, writes out.png there when told to, and prints `stdout`."""

    def __init__(self, stdout="done", returncode=0, paint=None):
        self.seen = {}
        self.stdout, self.returncode, self.paint = stdout, returncode, paint

    def __call__(self, cmd, **kw):
        fake = self
        folder = kw["cwd"]
        fake.seen.update(cmd=cmd, env=kw["env"], cwd=folder,
                         files=sorted(os.listdir(folder)),
                         copy=Path(folder, "flyer.jpg").read_bytes())

        class Proc:
            returncode = fake.returncode
            pid = 1

            def communicate(self, input=None, timeout=None):
                if input is not None:
                    fake.seen["stdin"] = input
                if fake.paint is not None:
                    Path(folder, "out.png").write_bytes(fake.paint)
                return fake.stdout, ""
        return Proc()


class PictureCase(unittest.TestCase):

    def setUp(self):
        folder = Path(tempfile.mkdtemp(prefix="dp_claude_pic_case_"))
        self.flyer = folder / "Winterball.JPG"
        self.flyer.write_bytes(FLYER)

    def run_claude(self, fake, paint=False):
        with mock.patch.object(llm_backend, "resolve_claude_bin", return_value="claude.exe"), \
                mock.patch.object(llm_backend.subprocess, "Popen", fake):
            return llm_backend.call_claude_on_picture("the question", str(self.flyer),
                                                      paint=paint, model="opus",
                                                      config_dir="C:/login")


class CallTest(PictureCase):

    # ===== Acceptance criteria =====

    def test_claude_sees_only_a_copy_of_the_picture(self):
        fake = FakeClaude(stdout="the colours")
        said, painted = self.run_claude(fake)
        self.assertEqual(said, "the colours")
        self.assertIsNone(painted)
        self.assertEqual(fake.seen["files"], ["flyer.jpg"])
        self.assertEqual(fake.seen["copy"], FLYER)
        self.assertNotEqual(Path(fake.seen["cwd"]), self.flyer.parent)
        self.assertFalse(os.path.exists(fake.seen["cwd"]))

    def test_for_the_colours_it_may_only_read(self):
        fake = FakeClaude()
        self.run_claude(fake)
        cmd = fake.seen["cmd"]
        self.assertEqual(cmd[cmd.index("--tools") + 1], "Read")
        self.assertEqual(cmd[cmd.index("--permission-mode") + 1], "dontAsk")
        self.assertIn("Read(./**)", cmd)
        self.assertNotIn("Bash(python *)", cmd)

    def test_for_the_landscape_it_may_run_python_and_its_out_png_comes_back(self):
        fake = FakeClaude(paint=PAINTED)
        _said, painted = self.run_claude(fake, paint=True)
        self.assertEqual(painted, PAINTED)
        cmd = fake.seen["cmd"]
        self.assertEqual(cmd[cmd.index("--tools") + 1], "Read,Write,Edit,Bash")
        for rule in ("Edit(./**)", "Write(./**)", "Bash(python *)", "Bash(py *)"):
            self.assertIn(rule, cmd)

    def test_no_mcp_server_no_session_and_the_chosen_login(self):
        fake = FakeClaude()
        self.run_claude(fake)
        cmd = fake.seen["cmd"]
        self.assertIn("--strict-mcp-config", cmd)
        self.assertIn("--no-session-persistence", cmd)
        self.assertEqual(cmd[cmd.index("--model") + 1], "opus")
        self.assertEqual(fake.seen["env"]["CLAUDE_CONFIG_DIR"], "C:/login")
        self.assertNotIn("CLAUDECODE", fake.seen["env"])

    # ===== Core behavior =====

    def test_a_jfif_flyer_is_handed_over_as_jpg(self):
        """Found by hand: claude's Read takes a .jfif for text and never sees it."""
        self.flyer = self.flyer.rename(self.flyer.with_suffix(".jfif"))
        fake = FakeClaude()
        self.run_claude(fake)
        self.assertEqual(fake.seen["files"], ["flyer.jpg"])
        self.assertEqual(llm_backend.picture_file_name(str(self.flyer)), "flyer.jpg")

    def test_a_picture_painted_before_the_cli_failed_is_kept(self):
        """The spike: the host ran out of credit on the closing sentence."""
        fake = FakeClaude(stdout="API Error: 402", returncode=1, paint=PAINTED)
        _said, painted = self.run_claude(fake, paint=True)
        self.assertEqual(painted, PAINTED)

    def test_a_failure_without_a_picture_raises(self):
        fake = FakeClaude(stdout="API Error: 402", returncode=1)
        with self.assertRaisesRegex(RuntimeError, "402"):
            self.run_claude(fake, paint=True)

    # ===== Coverage and null checks =====

    def test_a_model_name_with_shell_syntax_is_refused(self):
        with self.assertRaises(ValueError):
            llm_backend.call_claude_on_picture("q", str(self.flyer), model="opus & calc")


class TierTest(PictureCase):

    def config(self, **over):
        return {"api_key": "k", "model": "host-model", "base_url": "", **over}

    def style(self, cfg, *, cli=None, host=None, on_step=None):
        cli = cli or mock.Mock(return_value=("by claude", None))
        host = host or mock.Mock(return_value="by host")
        with mock.patch.object(ai, "load_openrouter_config", return_value=cfg), \
                mock.patch.object(llm, "call_cli_on_picture", cli), \
                mock.patch.object(ai, "openrouter_chat", host):
            text, backend = llm.ask_about_picture("system", "pick a font", ["parts"],
                                                  str(self.flyer), model="opus",
                                                  config_dir="", on_step=on_step)
        return text, backend, cli, host

    def paint(self, cfg, *, cli=None, host=None, check=None, on_step=None):
        cli = cli or mock.Mock(return_value=("", PAINTED))
        host = host or mock.Mock(return_value=b"host picture")
        with mock.patch.object(ai, "load_openrouter_config", return_value=cfg), \
                mock.patch.object(llm, "call_cli_on_picture", cli), \
                mock.patch.object(ai, "openrouter_image", host):
            data, backend = llm.paint_picture("paint it", str(self.flyer), ["refs"],
                                              image_model="img", check=check or (lambda d: None),
                                              model="opus", config_dir="", on_step=on_step)
        return data, backend, cli, host

    # ===== Acceptance criteria =====

    def test_the_colours_come_from_claude_first(self):
        text, backend, cli, host = self.style(self.config())
        self.assertEqual(text, "by claude")
        self.assertEqual(backend, "claude -p (opus)")
        host.assert_not_called()
        self.assertEqual(cli.call_args.kwargs["cli"], "claude")
        self.assertIn("flyer.jpg", cli.call_args.kwargs["prompt"])
        self.assertIn("pick a font", cli.call_args.kwargs["prompt"])

    def test_host_first_asks_the_host_with_the_picture_parts(self):
        text, _backend, cli, host = self.style(self.config(ask_first=True))
        self.assertEqual(text, "by host")
        self.assertEqual(host.call_args.args[3], ["parts"])
        cli.assert_not_called()

    def test_the_landscape_comes_from_claudes_script(self):
        data, _backend, cli, host = self.paint(self.config())
        self.assertEqual(data, PAINTED)
        self.assertTrue(cli.call_args.kwargs["paint"])
        self.assertIn("out.png", cli.call_args.kwargs["prompt"])
        host.assert_not_called()

    def test_a_watcher_sees_the_question_and_the_answer(self):
        """Owner's request, 2026-12-20: the picture AI shows its progress in
        the transcript window like the other AI parts."""
        steps = []
        self.style(self.config(), on_step=lambda *step: steps.append(step))
        self.assertEqual([(role, title) for role, title, _ in steps],
                         [("sent", "The picture and the question"),
                          ("received", "Its colours and font — claude -p (opus)")])
        self.assertIn("pick a font", steps[0][2])
        self.assertEqual(steps[1][2], "by claude")

    def test_a_watcher_sees_the_painting_and_what_the_script_did(self):
        steps = []
        cli = mock.Mock(return_value=("Covered the text, widened.", PAINTED))
        self.paint(self.config(), cli=cli, on_step=lambda *step: steps.append(step))
        self.assertEqual([role for role, _, _ in steps], ["sent", "received"])
        self.assertIn("Covered the text, widened.", steps[1][2])
        self.assertIn("KB", steps[1][2])

    # ===== Core behavior =====

    def test_a_picture_the_check_refuses_goes_on_to_the_host(self):
        def check(data):
            if data == PAINTED:
                raise ValueError("the painted file is no picture")
        data, _backend, _cli, host = self.paint(self.config(), check=check)
        self.assertEqual(data, b"host picture")
        host.assert_called_once()

    def test_no_out_png_goes_on_to_the_host(self):
        data, _b, _c, _h = self.paint(self.config(),
                                      cli=mock.Mock(return_value=("I could not", None)))
        self.assertEqual(data, b"host picture")

    def test_the_chosen_cli_gets_the_picture_not_claude(self):
        """Owner's request, 2026-12-19: an own command may be claude under
        another login, so every CLI choice is asked, not claude alone."""
        cfg = self.config(cli="own", own_cli={"command": "claude1 -p --key=s3cret",
                                              "shell": "powershell"})
        text, backend, cli, host = self.style(cfg)
        self.assertEqual(text, "by claude")
        kw = cli.call_args.kwargs
        self.assertEqual((kw["cli"], kw["command"], kw["shell"]),
                         ("own", "claude1 -p --key=s3cret", "powershell"))
        self.assertEqual(backend, "own command (claude1)")
        host.assert_not_called()

    def test_codex_paints_with_its_own_model(self):
        _data, backend, cli, _host = self.paint(self.config(cli="codex",
                                                            cli_models={"codex": "gpt-5"}))
        self.assertEqual((cli.call_args.kwargs["cli"], cli.call_args.kwargs["model"]),
                         ("codex", "gpt-5"))
        self.assertEqual(backend, "codex exec (gpt-5)")

    def test_a_refused_painting_keeps_what_the_cli_said(self):
        """Owner's log, 2026-12-20: "the painted file is the flyer, unchanged"
        alone did not tell why; the CLI's own line does (the picture was a
        painted landscape already, with no text left to cover)."""
        def check(_data):
            raise ValueError("the painted file is the flyer, unchanged")
        cli = mock.Mock(return_value=("No text found, saved it as it is.", PAINTED))
        host = mock.Mock(side_effect=RuntimeError("no host"))
        with self.assertRaises(RuntimeError) as caught:
            self.paint(self.config(), cli=cli, host=host, check=check)
        self.assertIn("unchanged — No text found, saved it as it is.", str(caught.exception))

    def test_a_refused_painting_still_shows_what_the_cli_said(self):
        """Owner's report, 2026-12-20: the CLI's reason for leaving the flyer
        as it was came only inside the error, never as a bubble in the
        transcript window."""
        def check(_data):
            raise ValueError("the painted file is the flyer, unchanged")
        steps = []
        cli = mock.Mock(return_value=("Already 16:9 and no text, saved it as it is.", PAINTED))
        host = mock.Mock(side_effect=RuntimeError("no host"))
        with self.assertRaises(RuntimeError):
            self.paint(self.config(), cli=cli, host=host, check=check,
                       on_step=lambda *step: steps.append(step))
        answers = [(title, text) for role, title, text in steps if role == "received"]
        self.assertEqual(len(answers), 1)
        self.assertIn("not used", answers[0][0])
        self.assertIn("claude -p (opus)", answers[0][0])
        self.assertIn("Already 16:9 and no text, saved it as it is.", answers[0][1])
        self.assertIn("unchanged", answers[0][1])

    def test_both_failing_names_both(self):
        host = mock.Mock(side_effect=RuntimeError(
            "Pictures come from OpenRouter only, not from api.mammouth.ai."))
        with self.assertRaises(RuntimeError) as caught:
            self.paint(self.config(), cli=mock.Mock(side_effect=RuntimeError("claude gone")),
                       host=host)
        self.assertIn("claude gone", str(caught.exception))
        self.assertIn("OpenRouter only", str(caught.exception))


class FakeCli(FakeClaude):
    """FakeClaude that also writes codex's -o answer file."""

    def __call__(self, cmd, **kw):
        proc = super().__call__(cmd, **kw)
        if isinstance(cmd, list) and "-o" in cmd:
            Path(cmd[cmd.index("-o") + 1]).write_text(self.stdout, encoding="utf-8")
        return proc


class OtherCliOnPictureTest(PictureCase):
    """Every CLI choice works on a copy of the picture in a folder of its own."""

    def run_cli(self, cli, fake, paint=False, **extra):
        with mock.patch.object(llm_backend, "_cli_binary", return_value=cli + ".exe"), \
                mock.patch.object(llm_backend.subprocess, "Popen", fake):
            return llm_backend.call_cli_on_picture(cli, "the question", str(self.flyer),
                                                   paint=paint, **extra)

    # ===== Acceptance criteria =====

    def test_an_own_command_runs_beside_the_copy_and_may_paint(self):
        fake = FakeCli(stdout="painted it", paint=PAINTED)
        said, painted = self.run_cli("own", fake, paint=True, command="my-ai --go",
                                     shell="program")
        self.assertEqual((said, painted), ("painted it", PAINTED))
        self.assertEqual(fake.seen["files"], ["flyer.jpg"])
        self.assertEqual(fake.seen["copy"], FLYER)
        self.assertEqual(fake.seen["stdin"], "the question")

    def test_codex_sees_the_picture_and_reads_only_for_the_colours(self):
        fake = FakeCli(stdout="#123456 Georgia")
        said, painted = self.run_cli("codex", fake)
        self.assertEqual((said, painted), ("#123456 Georgia", None))
        cmd = fake.seen["cmd"]
        self.assertEqual(cmd[cmd.index("--image") + 1], "flyer.jpg")
        self.assertEqual(cmd[cmd.index("--sandbox") + 1], "read-only")

    def test_codex_may_write_in_its_folder_for_the_landscape(self):
        fake = FakeCli(stdout="done", paint=PAINTED)
        _said, painted = self.run_cli("codex", fake, paint=True)
        self.assertEqual(painted, PAINTED)
        cmd = fake.seen["cmd"]
        self.assertEqual(cmd[cmd.index("--sandbox") + 1], "workspace-write")

    def test_opencode_gets_the_picture_attached(self):
        fake = FakeCli(stdout="#123456 Georgia")
        said, _painted = self.run_cli("opencode", fake)
        self.assertEqual(said, "#123456 Georgia")
        cmd = fake.seen["cmd"]
        self.assertEqual(cmd[cmd.index("--file") + 1], "flyer.jpg")

    # ===== Edge cases =====

    def test_opencode_cannot_paint_with_its_tools_off(self):
        fake = FakeCli()
        with self.assertRaises(RuntimeError) as caught:
            self.run_cli("opencode", fake, paint=True)
        self.assertIn("cannot edit the picture", str(caught.exception))
        self.assertEqual(fake.seen, {})


if __name__ == "__main__":
    unittest.main()
