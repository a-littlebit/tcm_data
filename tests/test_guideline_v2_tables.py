from pathlib import Path

from check_guideline_v2_tables import check_tables
from migrate_guideline_v2 import build_tables

REPO = Path(__file__).resolve().parents[1]


def test_tables_have_expected_shapes():
    tables = build_tables(REPO)
    assert len(tables["nodes"]) == 48
    assert len(tables["sources"]) == 83
    assert tables["disease_syndrome"]
    assert {(r["original_name"], r["canonical_name"]) for r in tables["alias"]} == {
        ("脾胃虚寒（弱）证", "脾胃虚寒证"),
        ("脾胃虚弱（寒）证", "脾胃虚弱证"),
        ("脾胃虚弱证（脾胃虚寒证）", "脾胃虚弱证"),
    }


def test_node_ids_follow_prefix_and_names_unique():
    tables = build_tables(REPO)
    ids = [r["syndrome_id"] for r in tables["nodes"]]
    names = [r["name"] for r in tables["nodes"]]
    assert all(i.startswith("SyndromeG:") for i in ids)
    assert len(ids) == len(set(ids))
    assert len(names) == len(set(names))


def test_sources_cover_all_guideline_syndromes():
    tables = build_tables(REPO)
    node_ids = {r["syndrome_id"] for r in tables["nodes"]}
    source_ids = {r["syndrome_id"] for r in tables["sources"]}
    assert source_ids <= node_ids
    assert len(tables["sources"]) == 83


def test_disease_syndrome_has_v2_fields():
    rows = build_tables(REPO)["disease_syndrome"]
    assert set(rows[0]) == {
        "disease_id",
        "western_disease",
        "tcm_disease",
        "syndrome_id",
        "guideline_id",
        "source_text",
        "note",
    }


def test_check_reports_no_errors_on_fresh_tables():
    assert check_tables(build_tables(REPO)) == []
