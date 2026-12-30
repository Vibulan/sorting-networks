"""Run with uv run python -m unittest. LRAT tests require both command-line tools."""

import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import verify


class VerifyTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.network = self.write("three", N=3, nw=[[0, 1], [1, 2], [0, 1]])

    def write(self, name, **data):
        path = self.root / (name + ".json")
        path.write_text(json.dumps(data))
        return path

    def cli(self, *args, expected=0):
        result = subprocess.run([sys.executable, verify.__file__, *args],
                                capture_output=True, text=True, cwd=self.root)
        self.assertEqual(result.returncode, expected, result.stderr)
        return result

    def test_mixed_widths_and_optional_metadata(self):
        two = self.write("two", N=2, L=1, D=1, nw=[[0, 1]])
        four = self.write("four", N=4, nw=[[0, 1], [2, 3], [0, 2], [1, 3], [1, 2]])
        result = self.cli(two, self.network, four)
        self.assertEqual(result.stdout.count("UNSAT"), 3)
        self.assertIn("4 wires, 5 gates, depth 3", result.stdout)
        self.assertIn("expected 2", self.cli("--width", "2", self.network, expected=1).stderr)

    def test_bad_circuit_and_batch_continuation(self):
        bad = self.write("broken", N=3, nw=[[0, 1], [1, 2]])
        result = self.cli(bad, self.network, expected=1)
        self.assertIn("input 110 produces 101, inversion at wires 0 and 1", result.stderr)
        self.assertIn("UNSAT", result.stdout)

    def test_bad_metadata_and_wiring(self):
        for change in ({"N": False}, {"N": 0}, {"L": 2}, {"L": True}, {"D": 0},
                       {"nw": [[0, 2]]}, {"nw": [[1, 0]]}, {"nw": [[0, True]]},
                       {"nw": [[1, 1]]}, {"nw": [[0]]}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                verify.read_network(self.write("bad", **({"N": 2, "nw": [[0, 1]]} | change)))

    @unittest.skipUnless(shutil.which("cadical") and shutil.which("lrat-trim"),
                         "needs cadical and lrat-trim")
    def test_certificate(self):
        folder = self.root / "proofs"
        self.cli("--proof-dir", folder, self.network)
        proof = folder / "three.lrat"
        saved = proof.read_bytes()
        self.assertTrue(saved)
        self.assertTrue((folder / "three.cnf").read_text().startswith("p cnf "))
        self.cli("--proof-dir", folder, self.network, expected=1)
        self.assertEqual(proof.read_bytes(), saved)
        # Rechecking uses the actual circuit, even without the exported CNF.
        (folder / "three.cnf").unlink()
        self.cli("--check-proof-dir", folder, self.network)
        proof.write_bytes(b"")
        self.cli("--check-proof-dir", folder, self.network, expected=1)
        proof.write_bytes(saved)
        self.write("three", N=3, nw=[[0, 1], [1, 2]])
        self.cli("--check-proof-dir", folder, self.network, expected=1)


if __name__ == "__main__":
    unittest.main()
