#!/usr/bin/env python3
"""🧪 `reap_widget` takes a window down without leaving calls into it behind.

Run:  py -m pytest tests/app/test_reap_widget.py
"""
import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QThread, Signal
from PySide6.QtWidgets import QApplication, QLabel

from tests.qt_test_support import reap_widget

app = QApplication.instance() or QApplication([])


class _Worker(QThread):
    done = Signal(str)

    def run(self):
        self.msleep(100)
        self.done.emit("loaded")


class ReapWidgetTest(unittest.TestCase):

    def test_a_result_that_arrives_during_the_join_reaches_a_whole_widget(self):
        """The join waits for the worker, whose last signal is queued by then:
        delivered after the delete, it raised in the next test instead."""
        label = QLabel()
        worker = _Worker(label)
        heard = []

        def show(text):
            label.setText(text)
            heard.append(text)

        worker.done.connect(show)
        worker.start()
        reap_widget(label)
        app.processEvents()
        self.assertEqual(heard, ["loaded"])


if __name__ == "__main__":
    unittest.main()
