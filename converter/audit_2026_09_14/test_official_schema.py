"""Exercise the real offline Yomitan validators with small LDOCE packages."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
import zipfile

HERE = Path(__file__).resolve().parent


class SchemaTests(unittest.TestCase):
    def test_package_coverage(self):
        files = {
            "index.json": {"format": 3, "title": "Test", "revision": "1"},
            "term_bank_1.json": [["word", "", "", "", 10, ["definition"], 0, ""]],
            "tag_bank_1.json": [["noun", "partOfSpeech", 0, "Noun", 0]],
        }
        cases = [files]
        for missing in files:
            cases.append({k: v for k, v in files.items() if k != missing})
        cases.extend([
            {**files, "term_meta_bank_1.json": [["word", "freq", 1000]]},
            {**files, "term_bank_3.json": files["term_bank_1.json"]},
            {**files, "tag_bank_1.json": []},
            {**files, "term_meta_bank_1.json": [["word", "unknown", 1]]},
            {**files, "term_bank_bad.json": []},
        ])
        results = HERE / "results"
        results.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=results) as tmp:
            paths = []
            for i, package in enumerate(cases):
                paths.append(Path(tmp) / f"{i}.zip")
                with zipfile.ZipFile(paths[-1], "w") as archive:
                    for name, data in package.items():
                        archive.writestr(name, json.dumps(data))
            report = Path(tmp) / "report.json"
            command = ["node", HERE / "official_schema.mjs", "--output", report]
            subprocess.run([*command, paths[0]], check=True, capture_output=True)
            run = subprocess.run([*command, *paths], capture_output=True)
            self.assertEqual(run.returncode, 1, run.stderr)
            packages = json.loads(report.read_text(encoding="utf-8"))["packages"]
            self.assertEqual([bool(p["failures"]) for p in packages],
                             [False] + [True] * (len(cases) - 1))


if __name__ == "__main__":
    unittest.main()
