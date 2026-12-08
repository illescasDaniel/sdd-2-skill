import pathlib
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]


class GoldenTest(unittest.TestCase):
    def test_default_output_matches_golden(self):
        out = subprocess.run([sys.executable, str(ROOT / "greet.py")], capture_output=True, text=True, check=True)
        self.assertEqual(out.stdout, (ROOT / "tests" / "golden" / "greet.txt").read_text())


if __name__ == "__main__":
    unittest.main()
