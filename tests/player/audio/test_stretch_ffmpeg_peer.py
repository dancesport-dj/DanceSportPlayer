"""Only the ffmpeg the stretch started gets the title.

Run:  .venv/Scripts/python.exe -m pytest tests/player/audio/test_stretch_ffmpeg_peer.py -n0

The stretch listens on a local port for its ffmpeg and took the first
connection there. Another local program connecting first got the title, and
the real ffmpeg found nobody listening: Rubber Band was gone for the title.
"""
import os
import socket
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from player.audio import stretch_ffmpeg as sf
from player.audio.tcp_peer import peer_pid

# Stands in for ffmpeg: connects a moment late, then reads until the end.
LATE_FFMPEG = """
import socket, sys, time
url = sys.argv[sys.argv.index("-i") + 1]
host, port = url[len("tcp://"):].split(":")
time.sleep(0.3)
conn = socket.create_connection((host, int(port)))
while conn.recv(65536):
    pass
"""


@unittest.skipUnless(sys.platform == "win32", "the peer's process is looked up on Windows")
class OwnFfmpegOnlyTest(unittest.TestCase):

    def setUp(self):
        self.script = os.path.join(tempfile.mkdtemp(), "late_ffmpeg.py")
        with open(self.script, "w") as f:
            f.write(LATE_FFMPEG)
        self.intruders = []
        self.real_popen = subprocess.Popen   # sf.subprocess is this module

    def _popen_with_an_intruder_first(self, cmd, **kw):
        # The base interpreter: the venv's python.exe is a launcher whose child connects.
        proc = self.real_popen([sys._base_executable, self.script, *cmd[1:]], **kw)
        url = cmd[cmd.index("-i") + 1]
        port = int(url.rsplit(":", 1)[1])
        intruder = socket.create_connection(("127.0.0.1", port))
        intruder.settimeout(5)
        self.intruders.append(intruder)
        self.addCleanup(intruder.close)
        return proc

    # ===== Core behavior =====
    def test_a_program_connecting_first_does_not_get_the_title(self):
        with mock.patch.object(sf.subprocess, "Popen", self._popen_with_an_intruder_first):
            proc = sf._Process("ffmpeg", "rubberband", 48000, 2, 1.05)
        self.addCleanup(proc.kill)
        self.assertTrue(proc.ready(5))
        assert proc.conn is not None
        self.assertEqual(peer_pid(proc.conn), proc.proc.pid)
        self.assertEqual(self.intruders[0].recv(1), b"")   # turned away

    def test_the_peer_of_a_local_connection_is_its_process(self):
        server = socket.create_server(("127.0.0.1", 0))
        self.addCleanup(server.close)
        client = socket.create_connection(server.getsockname())
        self.addCleanup(client.close)
        conn, _ = server.accept()
        self.addCleanup(conn.close)
        self.assertEqual(peer_pid(conn), os.getpid())


if __name__ == "__main__":
    unittest.main()
