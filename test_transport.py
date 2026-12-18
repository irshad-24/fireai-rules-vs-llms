"""No API calls. Test isolated fresh run and resume with deliberately fake responses."""

import io, json, os, tempfile, unittest, shutil
from contextlib import chdir, redirect_stdout
from unittest.mock import patch
from pathlib import Path
from experiments import fresh, reference
from project_a.program import bind


class Transport(unittest.TestCase):
    def test_isolation(self):
        def fake(req, timeout):
            p = json.loads(req.data)["contents"][0]["parts"][0]["text"]
            if "Compile only" in p:
                answer = reference(int(p[3:7]))
            elif "Compute independently" in p:
                answer = [dict(old=-1, new=-1)] * len(
                    json.loads(p.split("input order. ")[1])
                )
            else:
                answer = {"indices": []}
            return io.BytesIO(
                json.dumps(
                    dict(
                        usageMetadata={"totalTokenCount": 1},
                        candidates=[
                            dict(content=dict(parts=[dict(text=json.dumps(answer))]))
                        ],
                    )
                ).encode()
            )

        with tempfile.TemporaryDirectory() as tmp, patch.dict(
            os.environ, {"GEMINI_API_KEY": "mock", "DELAY": "0"}
        ), patch("urllib.request.urlopen", side_effect=fake) as calls, patch(
            "builtins.input", return_value="APPROVE"
        ), redirect_stdout(
            io.StringIO()
        ):
            dest = Path(tmp) / "evidence"
            dest.mkdir()
            shutil.copy("checksums.json", tmp)
            for name in ("cases.csv", "sample.csv.gz"):
                shutil.copy(Path("evidence") / name, dest)
            with chdir(tmp):
                fresh("all")
                run = next(Path("runs").iterdir())
                self.assertEqual(calls.call_count, 164)
                self.assertEqual(
                    json.loads((run / "complete.json").read_text())["requests"], 164
                )
                fresh("all", run.name)
                self.assertEqual(calls.call_count, 164)

    def test_rejection(self):
        bad = reference(2025)
        bad["old"]["claims"]["interest"][1] = 1
        with self.assertRaises(ValueError):
            bind(2025, bad)


if __name__ == "__main__":
    unittest.main()
