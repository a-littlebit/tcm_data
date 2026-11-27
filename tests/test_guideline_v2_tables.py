import csv
from pathlib import Path

from check_guideline_v2_tables import check

REPO = Path(__file__).resolve().parents[1]


def _read(rel):
    with (REPO / rel).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def test_check_reports_no_errors_on_current_tables():
    assert check(REPO) == []


def test_node_ids_follow_prefix_and_names_unique():
    rows = _read("data/official/guideline/guideline_syndrome_nodes.csv")
    ids = [r["syndrome_id"] for r in rows]
    names = [r["name"] for r in rows]
    assert all(i.startswith("SyndromeG:") for i in ids)
    assert len(ids) == len(set(ids))
    assert len(names) == len(set(names))
    assert len(rows) == 55


def test_sources_cover_all_guideline_syndromes():
    nodes = _read("data/official/guideline/guideline_syndrome_nodes.csv")
    sources = _read("data/official/guideline/guideline_syndrome_sources.csv")
    node_ids = {r["syndrome_id"] for r in nodes}
    assert {r["syndrome_id"] for r in sources} <= node_ids


def test_disease_syndrome_has_v2_fields():
    rows = _read("data/official/guideline/guideline_disease_syndrome.csv")
    assert set(rows[0]) == {
        "disease_id",
        "western_disease",
        "tcm_disease",
        "syndrome_id",
        "guideline_id",
        "source_text",
        "note",
    }
