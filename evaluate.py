"""Run benchmark fixtures locally, or include the paid LLM baseline with --llm."""
import argparse
from collections import Counter
from decimal import Decimal
import json
from pathlib import Path

from auditor import ROOT, Profile, evaluate, load_bundle


def summarize(labels, predictions):
    confusion = Counter(zip(labels, predictions))
    return {
        "cases": len(labels),
        "accuracy": sum(a == b for a, b in zip(labels, predictions)) / len(labels),
        "false_eligible": sum(a != "Eligible" and b == "Eligible" for a, b in zip(labels, predictions)),
        "false_ineligible": sum(a != "Ineligible" and b == "Ineligible" for a, b in zip(labels, predictions)),
        "review_rate": predictions.count("Needs review") / len(labels),
        "confusion": {f"{expected} → {actual}": n for (expected, actual), n in confusion.items()},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--llm", action="store_true")
    parser.add_argument("--manifest", type=Path, default=ROOT / "data" / "demo.json")
    parser.add_argument("--cases", type=Path, default=ROOT / "data" / "cases.json")
    args = parser.parse_args()
    bundle, pages = load_bundle(args.manifest)
    cases = json.loads(args.cases.read_text(encoding="utf-8"))
    labels, reviewed, direct, valid = [], [], [], []
    failures, indexes = [], {}
    for case in cases:
        name, branch, year, cgpa, backlogs, expected = case
        profile = Profile(branch, year, Decimal(cgpa), backlogs)
        drive = bundle["drives"][name]
        labels.append(expected)
        verdict = evaluate(profile, drive, pages)["verdict"]
        reviewed.append(verdict)
        if verdict != expected:
            failures.append({"case": case, "mode": "reviewed rules", "actual": verdict})
        if args.llm:
            from rag import RAG
            if name not in indexes:
                indexes[name] = RAG([p for p in pages.values() if p.source in drive["sources"]])
            guess = indexes[name].baseline(profile)
            direct.append(guess["verdict"])
            valid.append(guess["citation_valid"])
            if guess["verdict"] != expected or not guess["citation_valid"]:
                failures.append({"case": case, "mode": "direct RAG", "result": guess})

    report = {"dataset": bundle["dataset"], "reviewed_rules": summarize(labels, reviewed),
              "failures": failures}
    if args.llm:
        report["direct_rag"] = summarize(labels, direct)
        report["direct_rag"]["verbatim_citation_rate"] = sum(valid) / len(valid)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()

