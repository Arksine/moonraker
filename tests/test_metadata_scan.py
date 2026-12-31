import pathlib
import tempfile
import unittest
from unittest import mock

from moonraker.components.file_manager import file_manager as fm


class MetadataScanTests(unittest.TestCase):
    def test_disappearing_subdirectory(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            observer = mock.Mock()
            missing = root / "gone"
            walk = [(str(root), ["gone"], [])]
            exists = pathlib.Path.exists
            with mock.patch.object(fm.os, "walk", return_value=walk):
                with mock.patch.object(pathlib.Path, "exists",
                                       lambda p: p == missing or exists(p)):
                    result = fm.BaseFileSystemObserver._scan_directory_metadata(
                        observer, root)
            self.assertIsNone(result)
            observer.parse_gcode_metadata.assert_not_called()
