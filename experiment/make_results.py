"""Compute TPR, ND, TDT from experiment/results.json and produce a table and a chart.

1. Copy results_template.json to results.json and fill in YOUR real measurements.
2. python experiment/make_results.py

The script refuses to run while any value is missing, so that nothing is invented.
Outputs: experiment/results_table.md and experiment/results_chart.png (chart needs matplotlib).
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CATEGORIES = ("Logic", "Format", "Integration")


def fail(message):
    sys.exit("ERROR: " + message)


def load():
    path = HERE / "results.json"
    if not path.exists():
        fail("experiment/results.json not found. Copy results_template.json to results.json and fill it in.")
    data = json.loads(path.read_text(encoding="utf-8"))
    total = data.get("total_tests")
    if not isinstance(total, int) or total <= 0:
        fail("total_tests must be a positive integer")
    for name in ("A", "B"):
        d = data.get(name, {})
        for key in ("passed_tests", "implementation_min", "verification_min", "correction_min"):
            if not isinstance(d.get(key), (int, float)) or isinstance(d.get(key), bool):
                fail(f"{name}.{key} is missing or not a number")
        if not 0 <= d["passed_tests"] <= total:
            fail(f"{name}.passed_tests must be between 0 and total_tests")
        if not isinstance(d.get("defects"), list):
            fail(f"{name}.defects must be a list")
        for defect in d["defects"]:
            if defect.get("category") not in CATEGORIES:
                fail(f"{name}: defect {defect.get('id')} has an invalid category (use {CATEGORIES})")
        if d["passed_tests"] < total and not d["defects"]:
            fail(f"{name}: some tests failed but no defects are listed")
    return data


def metrics(data, name):
    d = data[name]
    total = data["total_tests"]
    by_cat = {c: sum(1 for x in d["defects"] if x["category"] == c) for c in CATEGORIES}
    return {
        "total": total,
        "passed": d["passed_tests"],
        "failed": total - d["passed_tests"],
        "tpr": round(d["passed_tests"] / total * 100, 1),
        "nd": len(d["defects"]),
        "by_cat": by_cat,
        "impl": d["implementation_min"],
        "verif": d["verification_min"],
        "corr": d["correction_min"],
        "tdt": d["implementation_min"] + d["verification_min"] + d["correction_min"],
    }


def table(a, b):
    rows = [
        ("Total evaluation tests", a["total"], b["total"]),
        ("Number of passed tests", a["passed"], b["passed"]),
        ("Number of failed tests", a["failed"], b["failed"]),
        ("Test Pass Rate, %", a["tpr"], b["tpr"]),
        ("Number of identified defects (ND)", a["nd"], b["nd"]),
        ("  of which Logic", a["by_cat"]["Logic"], b["by_cat"]["Logic"]),
        ("  of which Format", a["by_cat"]["Format"], b["by_cat"]["Format"]),
        ("  of which Integration", a["by_cat"]["Integration"], b["by_cat"]["Integration"]),
        ("Implementation time, min", a["impl"], b["impl"]),
        ("Verification time, min", a["verif"], b["verif"]),
        ("Correction time, min", a["corr"], b["corr"]),
        ("Total Development Time, min", a["tdt"], b["tdt"]),
    ]
    lines = ["| Metric | Exp. A (minimal context) | Exp. B (extended context) |", "|---|---|---|"]
    lines += [f"| {name} | {x} | {y} |" for name, x, y in rows]
    return "\n".join(lines) + "\n"


def chart(a, b):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib is not installed: run  pip install matplotlib  and repeat to get the chart.")
        return
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.6))
    panels = [("Test Pass Rate, %", a["tpr"], b["tpr"], (0, 115)),
              ("Identified defects (ND)", a["nd"], b["nd"], None),
              ("Total Development Time, min", a["tdt"], b["tdt"], None)]
    for ax, (title, va, vb, ylim) in zip(axes, panels):
        bars = ax.bar(["A: minimal", "B: extended"], [va, vb], color=["#7a8aa6", "#3d6b8f"])
        ax.set_title(title, fontsize=10)
        if ylim:
            ax.set_ylim(*ylim)
        else:
            ax.set_ylim(0, max(va, vb, 1) * 1.25)
        if "defects" in title:
            from matplotlib.ticker import MaxNLocator
            ax.yaxis.set_major_locator(MaxNLocator(integer=True))
        for bar, v in zip(bars, (va, vb)):
            ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height(), str(v), ha="center", va="bottom")
    fig.tight_layout()
    fig.savefig(HERE / "results_chart.png", dpi=200)
    print("Wrote experiment/results_chart.png")


def main():
    data = load()
    a, b = metrics(data, "A"), metrics(data, "B")
    (HERE / "results_table.md").write_text(table(a, b), encoding="utf-8")
    print(table(a, b))
    print("Wrote experiment/results_table.md")
    chart(a, b)


if __name__ == "__main__":
    main()
