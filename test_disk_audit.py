import os
from pathlib import Path
import tempfile
import unittest
from disk_audit import scan


class ScanTests(unittest.TestCase):
    def test_counts_synthetic_nested_tree(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            (root / 'a').write_bytes(b'abc')
            (root / 'child').mkdir()
            (root / 'child' / 'b').write_bytes(b'12345')
            report = scan(root)
            self.assertEqual((report['files'], report['directories']), (2, 2))
            self.assertEqual(report['logical_bytes'], 8)
            self.assertEqual(report['unique_bytes'], 8)
            self.assertEqual(report['errors'], 0)

    def test_hardlinks_are_counted_once_when_supported(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            (root / 'a').write_bytes(b'12345')
            try:
                os.link(root / 'a', root / 'b')
            except OSError as exc:
                self.skipTest(f'hard links unavailable: {exc.__class__.__name__}')
            report = scan(root)
            self.assertEqual(report['logical_bytes'], 10)
            if report['inode_unavailable']:
                self.skipTest('platform did not provide a stable inode')
            self.assertEqual(report['unique_bytes'], 5)

    def test_file_is_not_valid_root(self):
        with tempfile.TemporaryDirectory() as name:
            p = Path(name) / 'file'
            p.write_bytes(b'x')
            with self.assertRaises(ValueError):
                scan(p)

    def test_symbolic_link_is_not_followed_when_supported(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name) / 'root'
            root.mkdir()
            outside = Path(name) / 'outside'
            outside.mkdir()
            (outside / 'not-scanned').write_bytes(b'x' * 128)
            try:
                (root / 'link').symlink_to(outside, target_is_directory=True)
            except OSError as exc:
                self.skipTest(f'symlinks unavailable: {exc.__class__.__name__}')
            report = scan(root)
            self.assertEqual(report['logical_bytes'], 0)
            self.assertEqual(report['skipped_links'], 1)
            with self.assertRaises(ValueError):
                scan(root / 'link')


if __name__ == '__main__':
    unittest.main()
