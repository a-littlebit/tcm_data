import os

import pytest

from kg_build import build
from kg_import_neo4j import cast_rows, load_build, main


def test_cast_rows_converts_int_and_empty_to_none():
    rows = [{"position": "3", "note": ""}]
    out = cast_rows(rows, {"position"})
    assert out[0]["position"] == 3
    assert out[0]["note"] is None


def test_load_build_matches_manifest(tmp_path):
    build(tmp_path)
    manifest, nodes, edges = load_build(tmp_path)
    assert manifest["counts"]["nodes"] == 1891
    assert sum(len(v) for v in nodes.values()) == 1891
    assert sum(len(v) for v in edges.values()) == 5232


def test_main_dry_run_needs_no_password(tmp_path, monkeypatch, capsys):
    build(tmp_path)
    monkeypatch.delenv("NEO4J_PASSWORD", raising=False)
    assert main(["--build", str(tmp_path), "--dry-run"]) == 0
    assert "1891" in capsys.readouterr().out


def test_import_plan_excludes_removed_types():
    from kg_import_neo4j import EDGE_TYPES, NODE_LABELS

    assert "guideline_syndrome" not in NODE_LABELS
    assert "same_as" not in EDGE_TYPES


def test_main_missing_password_exits_without_connecting(tmp_path, monkeypatch):
    build(tmp_path)
    monkeypatch.delenv("NEO4J_PASSWORD", raising=False)
    assert main(["--build", str(tmp_path)]) == 2


@pytest.mark.skipif(
    not os.getenv("NEO4J_PASSWORD"),
    reason="需要 NEO4J_PASSWORD 才能测试 Neo4j 导入",
)
def test_import_and_verify(tmp_path):
    build(tmp_path)
    assert main(["--build", str(tmp_path), "--wipe"]) == 0
