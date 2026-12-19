import argparse
import json
from pathlib import Path

COLUMNS = ["correct", "retrieved", "cited", "avg_ms", "avg_llm_calls"]


def main() -> None:
    parser = argparse.ArgumentParser(description="Compare saved eval reports.")
    parser.add_argument("labels", nargs="+", help="report names, e.g. k4 k2")
    args = parser.parse_args()

    print(
        f"{'run':<12}{'model':<26}{'top_k':>6}" + "".join(f"{c:>15}" for c in COLUMNS)
    )
    for label in args.labels:
        report = json.loads(
            Path(f"evals/results/{label}.json").read_text(encoding="utf-8")
        )
        cfg, summary = report["config"], report["summary"]
        row = f"{label:<12}{cfg['model']:<26}{cfg['top_k']:>6}"
        print(row + "".join(f"{summary[c]:>15}" for c in COLUMNS))

    # Cases that pass in one run but fail in another are the interesting ones.
    by_run = {
        label: {
            r["id"]: r["correct"]
            for r in json.loads(Path(f"evals/results/{label}.json").read_text())[
                "results"
            ]
        }
        for label in args.labels
    }
    ids = sorted(set().union(*by_run.values()))
    changed = [i for i in ids if len({run.get(i) for run in by_run.values()}) > 1]
    if changed:
        print("\nCases that differ between runs:")
        for case_id in changed:
            marks = "  ".join(
                f"{label}={'PASS' if run.get(case_id) else 'FAIL'}"
                for label, run in by_run.items()
            )
            print(f"  {case_id:<20} {marks}")


if __name__ == "__main__":
    main()
