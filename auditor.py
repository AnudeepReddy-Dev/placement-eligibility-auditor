"""Deterministic eligibility decisions and exact source validation."""
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parent
FIELDS = ("branch", "year", "cgpa", "backlogs")


@dataclass(frozen=True)
class Page:
    source: str
    page: int
    text: str
    url: str = ""


@dataclass(frozen=True)
class Profile:
    branch: str
    year: int
    cgpa: Decimal
    backlogs: int

    def __post_init__(self):
        if not self.branch.strip() or not 1900 <= self.year <= 2200:
            raise ValueError("Enter a branch and a valid graduation year.")
        if not self.cgpa.is_finite() or not 0 <= self.cgpa <= 10 or self.backlogs < 0:
            raise ValueError("CGPA must be 0–10 and backlogs must be nonnegative.")


@dataclass(frozen=True)
class Rule:
    field: str
    value: object
    source: str
    page: int
    quote: str


def load_bundle(manifest=ROOT / "data" / "demo.json"):
    manifest = Path(manifest)
    bundle = json.loads(manifest.read_text(encoding="utf-8"))
    pages = {}
    for source, document in bundle["sources"].items():
        if "pdf" in document:
            from pypdf import PdfReader
            contents = [page.extract_text() or "" for page in
                        PdfReader(manifest.parent / document["pdf"]).pages]
            if any(not content.strip() for content in contents):
                raise ValueError(f"{source} has an empty or scanned page. Supply a text PDF.")
        else:
            contents = document["pages"]
        for number, content in enumerate(contents, 1):
            pages[source, number] = Page(source, number, content, document.get("url", ""))
    return bundle, pages


def normalized_value(field, value):
    if field == "branch" and isinstance(value, list) and value and all(
        isinstance(item, str) and item.strip() for item in value
    ):
        return frozenset(item.strip().upper() for item in value)
    if field == "year" and isinstance(value, list) and value and all(
        type(item) is int and 1900 <= item <= 2200 for item in value
    ):
        return frozenset(value)
    if field == "cgpa" and type(value) in (int, float, str):
        try:
            number = Decimal(str(value))
        except ArithmeticError as exc:
            raise ValueError("Invalid CGPA threshold.") from exc
        if number.is_finite() and 0 <= number <= 10:
            return number
    if field == "backlogs" and type(value) is int and value >= 0:
        return value
    raise ValueError(f"Invalid value for {field}: {value!r}")


def validate_rule(rule, pages):
    page = pages.get((rule.source, rule.page))
    normalize = lambda text: " ".join(text.split()).casefold()
    quote = normalize(rule.quote)
    if not page or not quote or quote not in normalize(page.text):
        raise ValueError(f"Evidence not found for {rule.field} in {rule.source}, p. {rule.page}")
    return normalized_value(rule.field, rule.value)


def evaluate(profile, drive, pages):
    """Apply only reviewed rules and explicit field-scoped precedence."""
    sources = drive["sources"]
    if len(sources) != len(set(sources)):
        raise ValueError("A source may appear only once per drive.")
    by_field = {field: [] for field in FIELDS}
    precedence = drive.get("supersedes", [])
    for field, newer, older in precedence:
        if field not in FIELDS or newer not in sources or older not in sources or newer == older:
            raise ValueError("Invalid source precedence.")
    for entry in drive["rules"]:
        rule = Rule(**entry)
        if rule.source not in sources:
            raise ValueError("Rule cites a source outside the selected drive.")
        by_field[rule.field].append((validate_rule(rule, pages), rule))

    checks = []
    for field, candidates in by_field.items():
        actual = getattr(profile, field)
        if field == "branch":
            actual = actual.strip().upper()
        top = [item for item in candidates if not any(
            [field, higher[1].source, item[1].source] in precedence
            for higher in candidates
        )]
        values = {item[0] for item in top}
        evidence = [item[1] for item in top]
        if not values:
            status, explanation = "review", "No reviewed rule found."
        elif len(values) > 1:
            status, explanation = "review", "Sources disagree and precedence is unresolved."
        else:
            expected = next(iter(values))
            if field in {"branch", "year"}:
                passed = actual in expected
                explanation = "Allowed: " + ", ".join(map(str, sorted(expected)))
            elif field == "cgpa":
                passed, explanation = actual >= expected, f"Minimum CGPA: {expected}"
            else:
                passed, explanation = actual <= expected, f"Maximum active backlogs: {expected}"
            status = "pass" if passed else "fail"
        checks.append({"field": field, "status": status, "explanation": explanation,
                       "evidence": [vars(rule) for rule in evidence],
                       "superseded": [vars(item[1]) for item in candidates if item not in top]})

    preferences = []
    for entry in drive.get("preferences", []):
        rule = Rule(**entry)
        if rule.field != "cgpa" or rule.source not in sources:
            raise ValueError("Only source-backed CGPA preferences are supported.")
        threshold = validate_rule(rule, pages)
        preferences.append({
            "field": "cgpa", "status": "met" if profile.cgpa > threshold else "unmet",
            "explanation": f"Preferred CGPA: strictly above {threshold}.",
            "evidence": [vars(rule)],
        })
    statuses = {check["status"] for check in checks}
    verdict = ("Needs review" if drive.get("manual_review") else
               "Ineligible" if "fail" in statuses else
               "Needs review" if "review" in statuses else "Eligible")
    return {"verdict": verdict, "checks": checks, "preferences": preferences,
            "manual_review": drive.get("manual_review", "")}

