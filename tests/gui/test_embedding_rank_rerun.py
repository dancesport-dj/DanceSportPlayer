"""🧠 A second embedding rank replaces the first cleanly (#65)."""
import unittest
from types import SimpleNamespace
from unittest import mock

from gui.dialogs import similar_dialog, similar_ranking
from gui.dialogs.similar_dialog import SimilarTracksDialog


class RankRerunTest(unittest.TestCase):

    def start_two(self):
        busies, workers = [], []

        def make_busy(*_a, **_k):
            busies.append(mock.Mock())
            return busies[-1]

        def make_worker(*_a, **_k):
            workers.append(mock.Mock())
            return workers[-1]

        dlg = SimpleNamespace(
            method="mert", _source=object(), emb_busy=None, rank_worker=None,
            same_dance=False, _limits=lambda: (100, 0.5),
            _get_store=lambda: object(), _emb_pool=list,
            _emb_info=lambda m: ("mert", True, "MERT"),
            _on_embedding_ranked=mock.Mock(), _on_embed_error=mock.Mock())
        with (mock.patch.object(similar_ranking, "BusyDialog", side_effect=make_busy),
              mock.patch.object(similar_ranking, "EmbeddingRankWorker", side_effect=make_worker)):
            SimilarTracksDialog._run_embedding_rank(dlg)
            SimilarTracksDialog._run_embedding_rank(dlg)
        return dlg, busies, workers

    def test_the_first_busy_dialog_is_closed_by_the_second_run(self):
        _dlg, busies, _workers = self.start_two()
        busies[0].finish.assert_called_once_with()
        busies[1].finish.assert_not_called()

    def test_only_the_latest_worker_reports(self):
        dlg, _busies, workers = self.start_two()
        workers[0].done.connect.call_args.args[0]("src", ["old"])
        dlg._on_embedding_ranked.assert_not_called()
        workers[1].done.connect.call_args.args[0]("src", ["new"])
        dlg._on_embedding_ranked.assert_called_once_with("src", ["new"])
        workers[0].error.connect.call_args.args[0]("boom")
        dlg._on_embed_error.assert_not_called()


    def test_a_switch_while_ranking_drops_the_running_rank(self):
        # Switched to librosa or playlist mode inside the 300 ms before the busy
        # dialog blocks: the MERT answer filled the table under the new method.
        dlg, busies, workers = self.start_two()
        dlg.lib = None                     # _recompute stops right after the drop
        SimilarTracksDialog._recompute(dlg)
        busies[1].finish.assert_called_once_with()
        self.assertIsNone(dlg.emb_busy)
        workers[1].done.connect.call_args.args[0]("src", ["stale"])
        dlg._on_embedding_ranked.assert_not_called()


class RankReadsNoWidgetTest(unittest.TestCase):
    """B5: the rank job runs on the worker thread, so it takes the limit and
    the dance filter as plain values read on the GUI thread first. Asking the
    dialog there read a QCheckBox across threads, and a closed window's
    deleted one."""

    def test_the_job_uses_the_values_of_the_moment_it_was_started(self):
        jobs = []
        dlg = SimpleNamespace(
            method="mert", _source="src", emb_busy=None, rank_worker=None,
            same_dance=True, _limits=lambda: (77, 0.5),
            _get_store=lambda: "store", _emb_pool=lambda: ["pool"],
            _emb_info=lambda m: ("mert", True, "MERT"))
        with (mock.patch.object(similar_ranking, "BusyDialog"),
              mock.patch.object(similar_ranking, "EmbeddingRankWorker",
                                side_effect=lambda job, _parent: jobs.append(job) or mock.Mock())):
            SimilarTracksDialog._run_embedding_rank(dlg)
        dlg._limits = mock.Mock(side_effect=AssertionError("read on the worker thread"))
        dlg.same_dance = False
        with mock.patch("planner.music.embeddings.embedding_similar",
                        return_value=["hit"]) as rank:
            self.assertEqual(jobs[0](), ("src", ["hit"]))
        rank.assert_called_once_with("src", ["pool"], "store", "mert", n=77, same_dance=True)


class ChainedDropTest(unittest.TestCase):
    """A dropped file waits while an embedding index build or rank is running (#73)."""

    def drop(self, emb_busy):
        dlg = SimpleNamespace(worker=None, emb_busy=emb_busy, status=mock.Mock(),
                             lib=object(), cache=object(),
                             _on_worker_done=mock.Mock(), _on_worker_error=mock.Mock())
        dlg._limits = lambda: (50, 0.5)
        dlg._round_only = lambda: False
        with (mock.patch.object(similar_ranking, "SimilarFromFileWorker") as worker,
              mock.patch.object(similar_ranking, "BusyDialog")):
            SimilarTracksDialog._on_dropped(dlg, "x.mp3")
        return worker

    def test_a_running_embedding_job_refuses_the_drop(self):
        self.drop(mock.Mock()).assert_not_called()


class DuplicateHidingTest(unittest.TestCase):
    """Tracks whose title key is empty are not duplicates of each other (#75)."""

    def test_empty_keys_are_all_kept(self):
        dlg = SimpleNamespace(dedup_chk=mock.Mock())
        dlg.dedup_chk.isChecked.return_value = True
        a = SimpleNamespace(path="a.mp3", title="")
        b = SimpleNamespace(path="b.mp3", title="")
        c = SimpleNamespace(path="c.mp3", title="")
        keys = {"a.mp3": "", "b.mp3": "", "c.mp3": "song"}
        with mock.patch.object(similar_dialog, "song_title_key", side_effect=keys.get):
            out, hidden = SimilarTracksDialog._visible_results(dlg, [(0.9, a), (0.8, b), (0.7, c)])
        self.assertEqual([e.path for _s, e in out], ["a.mp3", "b.mp3", "c.mp3"])
        self.assertEqual(hidden, 0)


if __name__ == "__main__":
    unittest.main()
