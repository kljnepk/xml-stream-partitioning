"""Small complete-archive checks for the published XML experiments."""
import contextlib
import io
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "reproduction"), str(ROOT / "reproduction/reference")]
from compare_backend import compare_brotli, compare_bzip2
from replay import compare
from two_channel import decode, encode


class Roundtrip(unittest.TestCase):
    def test_xz_paths_on_incomplete_xml(self):
        data = "<page><id>7</id><title>β</title><text>A &amp; B".encode()
        with tempfile.TemporaryDirectory() as work:
            src = Path(work) / "fragment.xml"
            src.write_bytes(data)
            with contextlib.redirect_stderr(io.StringIO()):
                result = compare(src)
        self.assertTrue(result["byte_exact"])
        self.assertEqual(result["input_bytes"], len(data))
        self.assertEqual(result["two_channel_xz_bytes"], len(encode(data)))
        self.assertEqual(decode(encode(data)), data)

    def test_bzip2_keeps_all_bytes(self):
        src = ROOT / "examples/entries.xml"
        with tempfile.TemporaryDirectory() as work:
            results = compare_bzip2(src, src.stat().st_size, Path(work))
        self.assertEqual(set(results), {"plain", "tag", "sem"})
        self.assertTrue(all(size > 0 for size in results.values()))

    @unittest.skipUnless(shutil.which("brotli"), "install the Brotli CLI to exercise this optional backend")
    def test_brotli_keeps_all_bytes(self):
        src = ROOT / "examples/entries.xml"
        with tempfile.TemporaryDirectory() as work:
            results = compare_brotli(src, src.stat().st_size, Path(work), shutil.which("brotli"))
        self.assertEqual(set(results), {"plain", "sem"})
        self.assertGreater(results["sem"], 144)
