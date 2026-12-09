import hashlib
import io
import unittest
from unittest.mock import patch

from updates import INSTALLER, download, select_release


class UpdateTests(unittest.TestCase):
    def test_selection_and_verified_bytes(self):
        body = b"installer test fixture"
        asset = {"id": 23, "name": INSTALLER, "digest": "sha256:"+hashlib.sha256(body).hexdigest(),
                 "size": len(body)}
        release = {"assets": [asset], "tag_name": "windows-v1.3.0"}
        self.assertEqual(select_release(release), ("1.3.0", asset))
        self.assertIsNone(select_release(dict(release, prerelease=True)))
        self.assertIsNone(select_release(dict(release, tag_name="windows-v1.1.0")))
        with patch("updates.github", return_value=io.BytesIO(body)):
            installer = download(asset)
            self.assertEqual(installer.read_bytes(), body)
            installer.unlink()
            installer.parent.rmdir()
        with patch("updates.github", return_value=io.BytesIO(b"X"*len(body))):
            with self.assertRaises(ValueError):
                download(asset)
