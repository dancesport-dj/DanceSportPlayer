#!/usr/bin/env python3
"""Tests for tools/audio/announce_eq.py — the EQ baked into the announcement clips.

Run:  py -m unittest tests.app.test_announce_eq -v

The tool overwrites the operator's recordings, and the one thing that makes
that safe is that every run reads from the untouched master rather than from
the file the last run wrote. Get that wrong and the second --apply stacks a
second EQ on the first, with nothing left to go back to. So that is what is
tested here, not the sound.
"""

import contextlib
import io
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tools.audio import announce_eq as eq


class ChainTest(unittest.TestCase):

    def test_a_preset_is_one_ffmpeg_argument(self):
        self.assertEqual(eq.chain("clear"), ",".join(eq.PRESETS["clear"]))
        self.assertIn("highpass=f=110", eq.chain("clear"))

    def test_the_reference_preset_filters_nothing(self):
        # `off` exists to hear the clip untreated through the same re-encode.
        self.assertEqual(eq.chain("off"), "")

    def test_every_preset_ends_in_a_limiter(self):
        # The makeup gain of the compressor is what makes this necessary: a
        # loud word would otherwise clip in the hall rather than in a meter.
        for name, filters in eq.PRESETS.items():
            if not filters:
                continue
            self.assertTrue(filters[-1].startswith("alimiter"), name)

    def test_the_default_audition_plays_clips_that_exist(self):
        # A missing one is skipped without a word, so a clip renamed under it
        # (SA became SB) quietly dropped out of every audition.
        root = eq.announce.CLIP_DIR / eq.announce.CLIP_FALLBACK
        for voice in eq.announce.CLIP_GENDERS:
            for stem in eq.AUDITION_CLIPS:
                self.assertTrue((root / voice / f"{stem}.mp3").is_file(),
                                f"{voice}/{stem}")


class _ClipTree(unittest.TestCase):
    """Two recorded voices whose clips are files with known contents, so a
    "treated" file can be told apart from an untouched one by reading it."""

    def setUp(self):
        # The tool is a CLI and says what it is doing; under the full suite the
        # stream it would say it on is gone, so catch it rather than write to it.
        self.said = self.enterContext(contextlib.redirect_stdout(io.StringIO()))
        self.root = Path(tempfile.mkdtemp(prefix="dp_eq_"))
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        for gender in ("female", "male"):
            folder = self.root / gender
            folder.mkdir()
            for name in ("next_dance", "LW", "SA"):
                (folder / f"{name}.mp3").write_bytes(b"recorded " + name.encode())
        self.folder = self.root / "female"

    def fake_render(self, _ffmpeg, src, dst, _filters):
        """Stand in for ffmpeg: writes what it read, marked as treated."""
        dst.write_bytes(b"EQ(" + src.read_bytes() + b")")
        return True, ""


class MasterTest(_ClipTree):
    """Where the untouched recording lives, and that it stays untouched."""

    def test_the_masters_sit_beside_the_clips_not_among_them(self):
        clip = self.folder / "LW.mp3"
        eq.keep_master(clip)
        self.assertTrue((self.folder / eq.ORIGINAL_DIR / "LW.mp3").is_file())
        self.assertNotIn("LW.mp3",
                         [p.name for p in eq.clips_of(self.folder)
                          if p.parent.name == eq.ORIGINAL_DIR])

    def test_the_clip_list_never_picks_up_a_master(self):
        eq.keep_master(self.folder / "LW.mp3")
        self.assertEqual([p.name for p in eq.clips_of(self.folder)],
                         ["LW.mp3", "next_dance.mp3", "SA.mp3"])

    def test_a_master_that_exists_is_never_written_over(self):
        """The only untreated copy left — overwriting it with a treated clip
        would be the one unrecoverable mistake this tool can make."""
        clip = self.folder / "LW.mp3"
        eq.keep_master(clip)
        clip.write_bytes(b"EQ(recorded LW)")     # as an --apply leaves it
        eq.keep_master(clip)
        self.assertEqual(eq.master_of(clip).read_bytes(), b"recorded LW")


class _Stubbed(_ClipTree):
    """A clip tree whose ffmpeg is the fake above, so a treated file can be
    recognised by reading it."""

    def setUp(self):
        super().setUp()
        self.real_render = eq.render
        eq.render = self.fake_render
        self.addCleanup(setattr, eq, "render", self.real_render)
        # Nothing here is real audio to measure; a word from the first sample.
        self.enterContext(mock.patch.object(eq, "lead_of", return_value=0))


class LeadTest(_Stubbed):
    """Qt's FFmpeg backend drops up to ~30 ms of audio somewhere in the first
    80 ms of every clip it starts. A word that begins at once loses part of its
    first syllable — the "e-eins" stutter — so every clip is given the silence
    ahead of its word for the backend to lose instead."""

    def setUp(self):
        super().setUp()
        self.filters = []
        eq.render = self.recording_render

    def recording_render(self, ffmpeg, src, dst, filters):
        self.filters.append(filters)
        return self.fake_render(ffmpeg, src, dst, filters)

    def treat(self, lead_ms, preset="clear"):
        """The chain the clip was finally rendered with, `lead_ms` being the
        silence the treated clip had ahead of its word (it is measured with the
        pre-roll already added)."""
        with mock.patch.object(eq, "lead_of",
                               return_value=lead_ms + eq.announce.PREROLL_MS):
            eq.apply_voice("ffmpeg", self.folder, preset)
        return self.filters[-1]

    def test_a_word_that_starts_at_once_gets_silence_ahead(self):
        self.assertEqual(self.treat(0), eq.chain("clear")
                         + f",adelay={eq.announce.PREROLL_MS}:all=1")

    def test_only_the_missing_silence_is_added(self):
        self.assertTrue(self.treat(50).endswith(
            f",adelay={eq.announce.PREROLL_MS - 50}:all=1"))

    def test_the_lead_is_measured_on_the_treated_clip(self):
        """The makeup gain lifts a breath ahead of the word above the probe's
        floor, so the recording's lead is not the clip's."""
        measured = []
        with mock.patch.object(eq, "lead_of",
                               side_effect=lambda _ff, p: measured.append(
                                   p.read_bytes()) or 0):
            eq.apply_voice("ffmpeg", self.folder, "clear")
        self.assertTrue(measured)
        self.assertTrue(all(m.startswith(b"EQ(") for m in measured))

    def test_the_lead_is_measured_with_the_pre_roll_ahead_of_it(self):
        """silencedetect reports no silence shorter than 50 ms: a clip with 40
        ms ahead of its word reads as none, and got all of the pre-roll more."""
        chains = []
        with mock.patch.object(eq, "lead_of",
                               side_effect=lambda _ff, _p: chains.append(
                                   self.filters[-1]) or eq.announce.PREROLL_MS):
            eq.apply_voice("ffmpeg", self.folder, "clear")
        self.assertTrue(chains)
        self.assertEqual(set(chains), {
            eq.chain("clear") + f",adelay={eq.announce.PREROLL_MS}:all=1"})

    def test_an_unmeasured_clip_keeps_the_probe_chain(self):
        """The probe clip carries the pre-roll, so a measured lead of 0 means the
        probe said nothing: the clip is not given the pre-roll a second time."""
        with mock.patch.object(eq, "lead_of", return_value=0):
            eq.apply_voice("ffmpeg", self.folder, "clear")
        self.assertEqual(self.filters[-1], eq.chain("clear")
                         + f",adelay={eq.announce.PREROLL_MS}:all=1")

    def test_a_clip_with_the_lead_already_is_only_treated(self):
        self.assertEqual(self.treat(eq.announce.PREROLL_MS), eq.chain("clear"))

    def test_more_silence_is_cut_back_to_the_lead(self):
        """Playback would seek past it, and a seek ~185 ms deep put a 2 ms hole
        into the word after it (23 calls in 72); a few ms deep, none."""
        cut = (400 - eq.announce.PREROLL_MS) / 1000
        self.assertEqual(self.treat(400), eq.chain("clear")
                         + f",atrim=start={cut},asetpts=PTS-STARTPTS")

    def test_the_reference_preset_still_gets_the_silence(self):
        self.assertEqual(self.treat(0, "off"),
                         f"adelay={eq.announce.PREROLL_MS}:all=1")


def measure_leads(ffmpeg, clips) -> tuple[dict[str, int], list[str]]:
    """The silence ahead of each clip's word in ms, and the clips whose probe
    gave no answer (`lead_of` calls those 0 ms, the same as no silence)."""
    leads, unmeasured = {}, []
    for clip in clips:
        name = f"{clip.parent.parent.name}/{clip.parent.name}/{clip.stem}"
        said = eq.announce._silencedetect(ffmpeg, clip)
        if said is None:
            unmeasured.append(name)
        else:
            leads[name] = eq.announce.lead_silence_ms(said)
    return leads, unmeasured


class MeasureLeadsTest(unittest.TestCase):

    def test_a_probe_that_times_out_is_no_clip_without_silence(self):
        with mock.patch.object(eq.announce.subprocess, "run",
                               side_effect=subprocess.TimeoutExpired("ffmpeg", 20)):
            leads, unmeasured = measure_leads("ffmpeg", [Path("german/female/SB.mp3")])
        self.assertEqual((leads, unmeasured), ({}, ["german/female/SB"]))


class InstalledClipsTest(unittest.TestCase):
    """The clips that ship: each one has the silence ahead of its word, so a
    take recorded again (the speech script writes straight over the file)
    cannot bring the stutter back unnoticed. Run --apply after recording."""

    measured: dict[str, int]
    unmeasured: list[str]

    @classmethod
    def setUpClass(cls):
        ffmpeg = eq.find_ffmpeg()
        if not ffmpeg:
            raise unittest.SkipTest("no ffmpeg to measure the clips with")
        cls.measured, cls.unmeasured = measure_leads(
            ffmpeg, sorted(eq.announce.CLIP_DIR.glob("*/*/*.mp3")))

    def test_every_clip_could_be_measured(self):
        """A probe that timed out on a busy computer says nothing about its clip;
        taken as "0 ms of silence" it called a good clip bad."""
        self.assertTrue(self.measured)
        self.assertEqual(self.unmeasured, [], "ffmpeg gave no answer (busy?): measure again")

    def test_every_clip_starts_with_silence_for_the_backend(self):
        short = {c: lead for c, lead in self.measured.items()
                 if lead < eq.announce.PREROLL_MS - 20}
        self.assertEqual(short, {})

    def test_no_clip_makes_playback_seek_deep(self):
        """Playback seeks past what a clip has beyond the lead; deep seeks hole
        the word after them (see LeadTest)."""
        long = {c: lead for c, lead in self.measured.items()
                if lead > eq.announce.PREROLL_MS + 30}
        self.assertEqual(long, {})


class ApplyTest(_Stubbed):

    def test_every_clip_of_the_voice_is_treated(self):
        done, failed = eq.apply_voice("ffmpeg", self.folder, "clear")
        self.assertEqual((done, failed), (3, 0))
        self.assertEqual((self.folder / "LW.mp3").read_bytes(),
                         b"EQ(recorded LW)")

    def test_a_second_run_does_not_stack_a_second_eq(self):
        """The whole reason the masters exist: --apply twice, or --apply with
        another preset, must treat the RECORDING again, not its own output."""
        eq.apply_voice("ffmpeg", self.folder, "clear")
        eq.apply_voice("ffmpeg", self.folder, "bright")
        self.assertEqual((self.folder / "LW.mp3").read_bytes(),
                         b"EQ(recorded LW)")

    def test_no_half_written_clip_is_left_behind(self):
        eq.render = lambda *a: (False, "Error while filtering")
        done, failed = eq.apply_voice("ffmpeg", self.folder, "clear")
        self.assertEqual((done, failed), (0, 3))
        # The clip is still the recording, and no scratch file survives.
        self.assertEqual((self.folder / "LW.mp3").read_bytes(), b"recorded LW")
        self.assertEqual([p.name for p in eq.clips_of(self.folder)],
                         ["LW.mp3", "next_dance.mp3", "SA.mp3"])
        # And it says which clip it could not treat, with ffmpeg's own words.
        self.assertIn("LW.mp3: Error while filtering", self.said.getvalue())

    def test_the_recordings_come_back(self):
        eq.apply_voice("ffmpeg", self.folder, "clear")
        self.assertEqual(eq.restore_voice(self.folder), 3)
        self.assertEqual((self.folder / "LW.mp3").read_bytes(), b"recorded LW")

    def test_restoring_a_voice_that_was_never_treated_changes_nothing(self):
        self.assertEqual(eq.restore_voice(self.folder), 0)
        self.assertEqual((self.folder / "LW.mp3").read_bytes(), b"recorded LW")

    def test_an_interrupted_run_leaves_no_scratch_file_among_the_clips(self):
        """A scratch file named *.mp3 left in the voice folder would be played
        as a clip, and treated as one by the next --apply."""
        def interrupted(_ffmpeg, _src, dst, _filters):
            dst.write_bytes(b"half an EQ")
            raise KeyboardInterrupt
        eq.render = interrupted
        with self.assertRaises(KeyboardInterrupt):
            eq.apply_voice("ffmpeg", self.folder, "clear")
        self.assertEqual(sorted(p.name for p in self.folder.iterdir() if p.is_file()),
                         ["LW.mp3", "SA.mp3", "next_dance.mp3"])
        self.assertEqual((self.folder / "LW.mp3").read_bytes(), b"recorded LW")


class RerecordedTest(_Stubbed):
    """A clip recorded again after an --apply is the new master, not the old one."""

    def rerecord(self, name: str, take: bytes) -> Path:
        # As the speech script writes it: straight over the clip. Dated before
        # the note, as a copy or checkout may leave it: the bytes tell, not the time.
        clip = self.folder / name
        clip.write_bytes(take)
        note = (self.folder / eq.NOTE_NAME).stat().st_mtime_ns
        os.utime(clip, ns=(note - 10**9, note - 10**9))
        return clip

    def touch_all(self):
        """What a git checkout or a copy does: every clip newer than the note."""
        note = (self.folder / eq.NOTE_NAME).stat().st_mtime_ns
        for clip in eq.clips_of(self.folder):
            os.utime(clip, ns=(note + 10**9, note + 10**9))

    def test_a_checkout_that_touches_the_clips_does_not_stack_a_second_eq(self):
        eq.apply_voice("ffmpeg", self.folder, "clear")
        self.touch_all()
        eq.apply_voice("ffmpeg", self.folder, "clear")
        clip = self.folder / "LW.mp3"
        self.assertEqual(clip.read_bytes(), b"EQ(recorded LW)")
        self.assertEqual(eq.master_of(clip).read_bytes(), b"recorded LW")

    def test_a_checkout_that_touches_the_clips_does_not_overwrite_the_masters_on_restore(self):
        eq.apply_voice("ffmpeg", self.folder, "clear")
        self.touch_all()
        eq.restore_voice(self.folder)
        clip = self.folder / "LW.mp3"
        self.assertEqual(clip.read_bytes(), b"recorded LW")
        self.assertEqual(eq.master_of(clip).read_bytes(), b"recorded LW")

    def test_a_take_recorded_again_after_a_restore_becomes_the_master(self):
        eq.apply_voice("ffmpeg", self.folder, "clear")
        eq.restore_voice(self.folder)
        clip = self.folder / "LW.mp3"     # no note now to date it against
        clip.write_bytes(b"new take LW")
        eq.apply_voice("ffmpeg", self.folder, "clear")
        self.assertEqual(clip.read_bytes(), b"EQ(new take LW)")
        self.assertEqual(eq.master_of(clip).read_bytes(), b"new take LW")

    def test_without_a_record_of_the_bytes_the_master_is_kept(self):
        """A voice treated by an older version of the tool has a note but no
        record of what it wrote: a newer clip proves nothing, so the master,
        the only untreated copy, is never written over."""
        eq.apply_voice("ffmpeg", self.folder, "clear")
        eq.hashes_path(self.folder).unlink()
        self.touch_all()
        eq.apply_voice("ffmpeg", self.folder, "clear")
        clip = self.folder / "LW.mp3"
        self.assertEqual(eq.master_of(clip).read_bytes(), b"recorded LW")
        self.assertEqual(clip.read_bytes(), b"EQ(recorded LW)")

    def test_a_run_stopped_halfway_does_not_take_its_clips_for_new_takes(self):
        """The record of what a clip now holds was written after the loop: a run
        stopped after one clip left that clip looking "recorded again", and the
        next run copied it, EQ and all, over its master."""
        eq.apply_voice("ffmpeg", self.folder, "clear")
        def other_preset_stopped_at_the_second_clip(_ffmpeg, src, dst, _filters):
            if src.name == "next_dance.mp3":
                raise KeyboardInterrupt
            dst.write_bytes(b"EQ2(" + src.read_bytes() + b")")
            return True, ""
        eq.render = other_preset_stopped_at_the_second_clip
        with self.assertRaises(KeyboardInterrupt):
            eq.apply_voice("ffmpeg", self.folder, "bright")
        eq.render = self.fake_render
        eq.apply_voice("ffmpeg", self.folder, "clear")
        clip = self.folder / "LW.mp3"
        self.assertEqual(eq.master_of(clip).read_bytes(), b"recorded LW")
        self.assertEqual(clip.read_bytes(), b"EQ(recorded LW)")

    def test_applying_again_treats_the_new_take(self):
        eq.apply_voice("ffmpeg", self.folder, "clear")
        clip = self.rerecord("LW.mp3", b"new take LW")
        eq.apply_voice("ffmpeg", self.folder, "clear")
        self.assertEqual(clip.read_bytes(), b"EQ(new take LW)")
        self.assertEqual(eq.master_of(clip).read_bytes(), b"new take LW")
        # The clips that were not recorded again still come from their masters.
        self.assertEqual((self.folder / "SA.mp3").read_bytes(), b"EQ(recorded SA)")

    def test_restoring_keeps_the_new_take(self):
        eq.apply_voice("ffmpeg", self.folder, "clear")
        clip = self.rerecord("LW.mp3", b"new take LW")
        eq.restore_voice(self.folder)
        self.assertEqual(clip.read_bytes(), b"new take LW")
        self.assertEqual((self.folder / "SA.mp3").read_bytes(), b"recorded SA")


class NoteTest(_Stubbed):
    """What was baked in is written down beside the clips it describes."""

    def note(self) -> Path:
        return self.folder / eq.NOTE_NAME

    def test_treating_a_voice_writes_down_what_it_now_carries(self):
        eq.apply_voice("ffmpeg", self.folder, "clear")
        said = self.note().read_text(encoding="utf-8")
        self.assertIn("**clear**", said)
        self.assertIn("Clips treated: 3", said)
        # The parameters themselves, so the note answers "what exactly" and not
        # only "which preset" - a preset can be retuned, a baked clip cannot.
        for f in eq.PRESETS["clear"]:
            self.assertIn(f, said)

    def test_an_off_preset_note_still_says_the_pre_roll_was_applied(self):
        eq.apply_voice("ffmpeg", self.folder, "off")
        said = self.note().read_text(encoding="utf-8")
        self.assertIn("pre-roll", said)
        self.assertIn(f"{eq.announce.PREROLL_MS} ms", said)

    def test_treating_it_again_replaces_the_note(self):
        eq.apply_voice("ffmpeg", self.folder, "clear")
        eq.apply_voice("ffmpeg", self.folder, "bright")
        said = self.note().read_text(encoding="utf-8")
        self.assertIn("**bright**", said)
        self.assertNotIn("**clear**", said)
        self.assertIn("deesser=i=0.4", said)

    def test_a_note_never_outlives_the_clips_it_describes(self):
        eq.apply_voice("ffmpeg", self.folder, "clear")
        eq.restore_voice(self.folder)
        self.assertFalse(self.note().exists())

    def test_nothing_is_written_down_when_nothing_was_treated(self):
        eq.render = lambda *a: (False, "Error while filtering")
        eq.apply_voice("ffmpeg", self.folder, "clear")
        self.assertFalse(self.note().exists())

    def test_the_note_is_not_mistaken_for_a_clip(self):
        eq.apply_voice("ffmpeg", self.folder, "clear")
        self.assertEqual([p.name for p in eq.clips_of(self.folder)],
                         ["LW.mp3", "next_dance.mp3", "SA.mp3"])


class VoiceDirsTest(_ClipTree):

    def test_both_means_every_voice_installed(self):
        self.assertEqual([p.name for p in eq.voice_dirs(self.root, "both")],
                         ["female", "male"])

    def test_one_voice_is_worked_on_alone(self):
        self.assertEqual([p.name for p in eq.voice_dirs(self.root, "male")],
                         ["male"])

    def test_a_voice_that_was_never_recorded_is_not_invented(self):
        (self.root / "male").rename(self.root / "kid")
        self.assertEqual([p.name for p in eq.voice_dirs(self.root, "both")],
                         ["female"])


if __name__ == "__main__":
    unittest.main()
