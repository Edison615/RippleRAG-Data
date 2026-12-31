"""Rebuild tables from the release. Writes only under the chosen output directory."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

from evaluation import tables, checks, status
from evaluation.metrics import require

ROOT = Path(__file__).resolve().parent


def verify():
    manifest = ROOT / "checksums.sha256"
    if not manifest.is_file():
        raise ValueError("Missing checksums.sha256")
    seen = set()
    for line in manifest.read_text(encoding="utf8").splitlines():
        expected, name = line.split("  ", 1)
        path = ROOT / name
        require(ROOT in path.resolve().parents and not path.is_symlink() and name not in seen, name)
        require(hashlib.sha256(path.read_bytes()).hexdigest() == expected, "Checksum mismatch for "+name)
        seen.add(name)
    for directory in ("data", "results"):
        for p in (ROOT/directory).rglob("*"):
            if p.is_file():
                require(p.relative_to(ROOT).as_posix() in seen, "Unlisted input "+p.name)


def compute(with_ci=True):
    meta, one = tables.questions(ROOT)
    two, details = tables.comparisons(ROOT, meta, tables.MAIN, "main_judgments", with_ci)
    three = tables.metaqa(ROOT)
    fig3, more = tables.comparisons(ROOT, meta, tables.ABL, "ablation_judgments", with_ci)
    evidence, coverage, fig4, b4 = tables.coverage(ROOT, meta)
    witness, extra = tables.witness(ROOT, meta, evidence, with_ci)
    out = dict(table_1=one, table_2=two, table_3=three, figure_3=fig3, figure_4=fig4,
                preference_details=details+more, coverage=coverage, table_b4=b4, witness=witness,
                witness_checks=extra, graph=tables.graph(ROOT))
    if with_ci:
        out["plan_interval_check"] = checks.plan_check(ROOT, meta, witness)
    out["metaqa_sensitivity"] = checks.metaqa_audit(ROOT)
    out["metaqa_status"] = status.status_breakdown(ROOT)
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT/"reproduced")
    folder = parser.parse_args().output.resolve()
    require(folder != ROOT and all((ROOT/d) not in (folder, *folder.parents)
            for d in ("data", "results", "tests", "evaluation")), "Use a separate output directory")
    verify()
    report = compute()
    folder.mkdir(parents=True, exist_ok=True)
    for name, rows in report.items():
        if isinstance(rows, list):
            with (folder/(name+".csv")).open("w", newline="", encoding="utf8") as f:
                writer = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
                writer.writeheader()
                writer.writerows(rows)
        else:
            (folder/(name+".json")).write_text(json.dumps(rows, indent=2)+"\n", encoding="utf8", newline="\n")
    print("RippleRAG | Offline statistical verification")
    for row in report["table_2"] + report["figure_3"]:
        print(f"{row['comparator']:16} overall {row['overall_quality']:.1f}% "
              f"[{row['ci_low']:.1f}, {row['ci_high']:.1f}]  both {row['both']}")
    for r in report["table_3"]:
        if r["hop"] == "all":
            print(f"{r['method']:16} ES {r['exact']}/{r['n']}  macro F1 {r['macro_f1']:.4f}")
    for r in report["coverage"]:
        print(f"{r['variant']:16} edge {r['edge_pct']:.2f}%  path {r['path_pct']:.2f}%  hits {r['hits']}")
    for r in report["witness"]:
        if r["group"] == "all":
            print(f"{r['metric']:16} n={r['n']}  B to A {r['B_pct']:.2f}% -> {r['A_pct']:.2f}%")
    c = report["plan_interval_check"]
    print("Plan gain intervals (percentage points), re-estimated")
    print("  Frozen order", c["sample_order_pp"], "ID order", c["id_order_pp"])
    print("  Exact conditional bootstrap", c["exact_conditional_bootstrap"]["percentile_limits_pp"])
    print("MetaQA status by depth and subset checks are in metaqa_status.csv and metaqa_sensitivity.csv.")
    for row in report["metaqa_status"]:
        if row["method"] == "NaiveRAG" and row["hop"] == "all":
            print(f"NaiveRAG: {row['generation_completed']} generation calls completed, "
                  f"{row['empty_after_generation']} empty sets, {row['not_executed']} unattempted.")
    print("For data provenance and exclusions, see DATA_AVAILABILITY.md.")


if __name__ == "__main__":
    main()
