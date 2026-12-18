"""Offline replay in an isolated directory. No original CSV is changed."""

import os, shutil, tempfile, subprocess, sys
from pathlib import Path
import pandas as pd

root = Path(__file__).resolve().parent


def run():
    from verify_official import verify

    count = verify(root / "evidence/official.csv")
    print(f"Official observations matched: {count}/30 profiles, {count*2}/60 totals")
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        for name in ["project_a", "project_b", "evidence", "analysis"]:
            shutil.copytree(root / name, d / name)
        shutil.copy(root / "checksums.json", d)
        for file in root.glob("*.py"):
            shutil.copy(file, d)
        for script in (
            "unittest",
            "page5.py",
            "run_all.py",
            "audit_results.py",
            "retest.py",
            "extended.py",
            "experiments.py",
            "program_replay.py",
            "replay_migration.py",
        ):
            print("Checking", script, flush=True)
            result = subprocess.run(
                (
                    [sys.executable, "-m", "unittest", "discover"]
                    if script == "unittest"
                    else [sys.executable, script]
                ),
                cwd=d,
                capture_output=True,
                encoding="utf8",
                env=dict(os.environ, PYTHONIOENCODING="utf8"),
            )
            if result.returncode:
                raise RuntimeError(result.stdout + result.stderr)
            if script in (
                "page5.py",
                "unittest",
                "extended.py",
                "experiments.py",
                "program_replay.py",
                "replay_migration.py",
            ):
                print(result.stdout, result.stderr)
            if script == "run_all.py":
                print(result.stdout[:480])
        subprocess.run([sys.executable, "-m", "project_b.robust"], cwd=d, check=True)
        subprocess.run([sys.executable, "quality_replay.py"], cwd=d, check=True)
        for f, skip in [
            ("analysis/expanded.csv", []),
            ("analysis/expanded_usage.csv", []),
            ("evidence/cases.csv", ["us", "compiled_us"]),
            ("evidence/detectors.csv", ["rows_sec"]),
            ("evidence/profile.csv", []),
            ("analysis/followup_a.csv", []),
            ("analysis/followup_b.csv", []),
            ("analysis/matched.csv", []),
            ("analysis/month_profile.csv", []),
            ("analysis/equal_batches.csv", []),
            ("analysis/token_split.csv", []),
            ("analysis/robust.csv", []),
            ("analysis/intervals.csv", []),
        ]:
            pd.testing.assert_frame_equal(
                pd.read_csv(root / f).drop(columns=skip),
                pd.read_csv(d / f).drop(columns=skip),
                check_exact=False,
            )
        a = pd.read_csv(d / "analysis/tax_scored.csv").query("trial==0")
        print("Paired exact", a.groupby("year").both.agg(["sum", "size"]))
        t = pd.read_csv(d / "analysis/followup_a.csv")
        g = t.groupby(["year", "index"])
        assert len(g) == 40 and g.trial.nunique().eq(10).all()
        stable = g[["old", "new"]].nunique().eq(1).all(axis=1) & g[
            ["old", "new"]
        ].count().eq(10).all(axis=1)
        print("Stable", stable.sum(), "of 40. Exact pairs", t.exact.sum(), "of", len(t))
        b = pd.read_csv(d / "analysis/followup_b.csv")
        print(
            "B original 20-row pilot macro rates",
            b.groupby("batch").rate.mean(),
            "Tokens",
            b.tokens.sum(),
            "Seconds",
            b.seconds.sum(),
        )
        print(
            "Expanded B macro rates",
            pd.read_csv(d / "analysis/expanded.csv")
            .groupby("method")[["recall", "control_alarm"]]
            .mean(),
            "\n",
            "Offline replay passed. External calculator status is reported separately above.",
        )


if __name__ == "__main__":
    import argparse
    from experiments import fresh, verify

    os.chdir(root)
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--live", action="store_true")
    mode.add_argument("--verify", action="store_true")
    parser.add_argument(
        "--section",
        choices=["compiler", "direct", "quality", "all"],
        default="compiler",
    )
    parser.add_argument("--resume")
    options = parser.parse_args()
    if options.live or options.verify:
        verify()
    if options.live:
        fresh(options.section, options.resume)
    else:
        run()
