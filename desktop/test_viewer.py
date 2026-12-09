import os
import tempfile
import time
import tkinter as tk
import unittest
from pathlib import Path

import cv2
import numpy as np

from main import ReviewDesk


@unittest.skipUnless(os.name == "nt" or os.environ.get("DISPLAY"), "Requires a display")
class ViewerIntegrationTests(unittest.TestCase):
    def test_playback_snapshot_and_verification(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            clip = folder / "sample.avi"
            writer = cv2.VideoWriter(str(clip), cv2.VideoWriter_fourcc(*"MJPG"), 10, (64, 48))
            self.assertTrue(writer.isOpened())
            for shade in range(15):
                writer.write(np.full((48, 64, 3), shade * 10, dtype=np.uint8))
            writer.release()
            root = tk.Tk()
            app = ReviewDesk(root, folder / "catalog.sqlite3")
            try:
                root.update()
                app.viewer.play(str(clip), "Recording")
                self.pump(root, lambda: app.viewer.photo is not None)
                app.viewer.snapshot()
                self.pump(root, lambda: not app.busy)
                row, = app.catalog.records()
                self.assertEqual(row["status"], "Catalogued")
                self.assertEqual(Path(row["path"]).suffix, ".png")
                self.assertEqual(app.catalog.inspect(row["path"]), "Verified")
                self.pump(root, lambda: app.viewer.status.get() == "End of recording")
                app.viewer.stop()
                self.assertIsNone(app.viewer.frame)
            finally:
                app.close()

    def pump(self, root, ready):
        deadline = time.monotonic() + 15
        while not ready() and time.monotonic() < deadline:
            root.update()
            time.sleep(0.01)
        self.assertTrue(ready())
