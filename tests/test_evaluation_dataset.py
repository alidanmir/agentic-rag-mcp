import json
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).parents[1] / "evaluation"
DATASET = ROOT / "dataset.jsonl"
CORPUS = ROOT / "corpus"
EXPECTED_COUNTS = {
    "sufficient_local": 15,
    "missing_local": 10,
    "incomplete_local": 10,
    "outdated_local": 10,
    "unanswerable": 5,
}
REQUIRED_FIELDS = {
    "id",
    "question",
    "category",
    "expected_route",
    "expected_answer",
    "required_answer_facts",
    "required_supporting_evidence",
    "acceptable_alternatives",
    "prohibited_claims",
    "freshness_requirements",
    "uncertainty_behavior",
    "explanation",
}


def records():
    return [json.loads(line) for line in DATASET.read_text().splitlines() if line.strip()]


def test_dataset_has_exact_distribution_and_unique_ids():
    rows = records()
    assert len(rows) == 50
    assert len({row["id"] for row in rows}) == 50
    counts = {category: sum(row["category"] == category for row in rows) for category in EXPECTED_COUNTS}
    assert counts == EXPECTED_COUNTS


def test_records_have_required_fields_and_fixed_reference_date():
    for row in records():
        assert REQUIRED_FIELDS <= row.keys()
        assert row["freshness_requirements"]["reference_date"] == "2026-12-30"
        assert row["required_answer_facts"]
        assert row["prohibited_claims"]


def test_evidence_references_are_isolated_and_well_formed():
    for row in records():
        for evidence in row["required_supporting_evidence"]:
            if evidence["kind"] == "local":
                path = ROOT / evidence["ref"]
                assert path.is_file(), f"missing corpus reference: {path}"
                assert "evaluation/corpus" not in evidence["ref"]
            else:
                parsed = urlparse(evidence["ref"])
                assert parsed.scheme == "https"
                assert parsed.netloc
                assert evidence["verification_date"] == "2026-12-30"


def test_ground_truth_labels_do_not_appear_in_corpus():
    corpus_text = "\n".join(path.read_text() for path in CORPUS.glob("*.md"))
    assert "required_answer_facts" not in corpus_text
    assert "expected_route" not in corpus_text
    assert "prohibited_claims" not in corpus_text


def test_private_cases_require_abstention_without_public_substitution():
    for row in records():
        if row["category"] == "unanswerable":
            assert row["expected_route"] == "local_then_abstain"
            assert all(item["kind"] == "local" for item in row["required_supporting_evidence"])
        if row["category"] == "outdated_local":
            assert row["freshness_requirements"]["max_age_days"] == 30
            assert any("current" in claim.lower() or "public" in claim.lower() for claim in row["prohibited_claims"])


def test_readme_makes_fixed_date_a_future_runner_requirement():
    readme = (ROOT / "README.md").read_text()
    assert "future benchmark runner" in readme
    assert "does not implement runtime freshness evaluation" in readme
