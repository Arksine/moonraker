import pathlib
import tempfile
import unittest
from unittest import mock

from moonraker.components.file_manager import file_manager as fm


class InotifyScanTests(unittest.TestCase):
    def test_visited_inode_skips_scan(self):
        with tempfile.TemporaryDirectory() as tmp:
            node = mock.Mock()
            node.get_path.return_value = tmp
            st = pathlib.Path(tmp).stat()
            visited = {(st.st_dev, st.st_ino)}
            with mock.patch.object(fm.os, "listdir") as listdir:
                self.assertEqual(fm.InotifyNode.scan_node(node, visited), [])
                listdir.assert_not_called()

    def test_independent_scans_do_not_share_visited_inodes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / "child").mkdir()
            node = mock.Mock()
            node.get_path.return_value = tmp
            node.get_root.return_value = "gcodes"
            manager = node.iobsvr.file_manager
            manager.check_reserved_path.return_value = False
            child = node.create_child_node.return_value
            child.scan_node.return_value = []
            fm.InotifyNode.scan_node(node)
            fm.InotifyNode.scan_node(node)
            first, second = [call.args[0] for call in child.scan_node.call_args_list]
            self.assertIsNot(first, second)
            st = root.stat()
            self.assertEqual(first, {(st.st_dev, st.st_ino)})
            self.assertEqual(first, second)
