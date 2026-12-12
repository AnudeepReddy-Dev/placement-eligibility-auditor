"""Interactive, dependency-free demonstration."""
from decimal import Decimal, InvalidOperation

from auditor import ROOT, Profile, evaluate, load_bundle


def main():
    dataset = input("Dataset: 1 synthetic demo, 2 public notices [1]: ").strip()
    filename = "public_notices.json" if dataset == "2" else "demo.json"
    bundle, pages = load_bundle(ROOT / "data" / filename)
    drives = list(bundle["drives"])
    print("PLACEMENT ELIGIBILITY AUDITOR")
    print(bundle["dataset"])
    while True:
        print()
        for number, name in enumerate(drives, 1):
            print(f"{number}. {name}")
        selection = input("Choose a drive (Enter for Orchid, Q to quit): ").strip().lower()
        if selection == "q":
            return
        try:
            index = int(selection or "1") - 1
            if not 0 <= index < len(drives):
                raise ValueError("Choose a drive from the list.")
            name = drives[index]
            profile = Profile(
                input("Branch [CSE]: ").strip() or "CSE",
                int(input("Graduation year [2026]: ").strip() or "2026"),
                Decimal(input("CGPA [7.2]: ").strip() or "7.2"),
                int(input("Active backlogs [0]: ").strip() or "0"),
            )
            result = evaluate(profile, bundle["drives"][name], pages)
        except (ValueError, InvalidOperation) as exc:
            print(f"Input error: {exc}")
            continue
        print(f"\n{name}: {result['verdict']}")
        if result["manual_review"]:
            print(result["manual_review"])
        for check in result["checks"] + result["preferences"]:
            print(f"  {check['field'].upper()} [{check['status']}]: {check['explanation']}")
            for group in ("evidence", "superseded"):
                for citation in check.get(group, []):
                    earlier = "Superseded: " if group == "superseded" else ""
                    print(f"    {earlier}{citation['source']}, p. {citation['page']}: {citation['quote']}")
                    source = pages[citation["source"], citation["page"]]
                    if source.url:
                        print(f"    {source.url}")


if __name__ == "__main__":
    try:
        main()
    except (EOFError, KeyboardInterrupt):
        print()

