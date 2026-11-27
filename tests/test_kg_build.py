import copy
import csv

import pytest

import kg_build
from kg_build import build, build_edges, build_nodes, load_sources, validate


def test_node_counts_and_ids():
    nodes = build_nodes(load_sources())
    assert len(nodes["asymptom"]) == 14
    assert len(nodes["bsymptom"]) == 901
    assert len(nodes["disease"]) == 19
    assert "guideline_syndrome" not in nodes
    assert len(nodes["syndrome"]) == 154
    assert len(nodes["formula"]) == 391
    assert len(nodes["herb"]) == 615
    assert len(nodes["contraindication_rule"]) == 13

    b_ids = {n["id"] for n in nodes["bsymptom"]}
    assert "B:胃脘胀痛" in b_ids
    assert "B:脘腹胀" in b_ids
    assert "B:大便或溏" not in b_ids


def test_syndrome_nodes_include_guideline_sources():
    nodes = build_nodes(load_sources())
    by_id = {n["id"]: n for n in nodes["syndrome"]}
    assert "SyndromeG:肝胃不和证" in by_id
    assert set(by_id["SyndromeG:肝胃不和证"]["source_type"].split("|")) == {
        "consensus",
        "standard",
    }
    assert by_id["SyndromeG:肝胃不和证"]["source_ids"].startswith("GL-")
    assert by_id["Syndrome213"]["source_type"] == "sofda"
    assert by_id["Syndrome213"]["source_ids"] == "SoFDA"
    assert len([n for n in nodes["syndrome"] if n["source_type"] == "sofda"]) == 99


def test_atom_category_and_layer():
    nodes = build_nodes(load_sources())
    by_name = {n["name"]: n for n in nodes["bsymptom"]}
    assert by_name["脉沉细弱"]["category"] == "脉象"
    assert by_name["舌淡苔薄白"]["category"] == "舌象"
    assert by_name["胃脘胀痛"]["category"] == "症状"
    assert by_name["胃脘胀痛"]["source_layer"] in {"main", "classical", "excluded", "unknown"}
    assert by_name["胃脘胀痛"]["source_layer"] == "main"


def test_formula_info_fields():
    nodes = build_nodes(load_sources())
    by_id = {n["id"]: n for n in nodes["formula"]}
    assert "霍乱论" in by_id["FormulaG:连朴饮"]["source"]
    assert by_id["FormulaG:连朴饮"]["function"]
    assert by_id["FormulaG:连朴饮"]["ingredient"]
    assert by_id["FormulaG:连朴饮"]["usage"]
    assert by_id["FormulaG:连朴饮"]["source_url"].startswith("http")
    assert sum(1 for n in nodes["formula"] if n["source"]) == 62
    assert sum(1 for n in nodes["formula"] if n["source_url"]) == 62


def test_syndrome_is_core_is_int():
    nodes = build_nodes(load_sources())
    by_id = {n["id"]: n for n in nodes["syndrome"]}
    assert by_id["Syndrome213"]["is_core"] == 1
    assert isinstance(by_id["Syndrome213"]["is_core"], int)


def _all():
    src = load_sources()
    nodes = build_nodes(src)
    return nodes, build_edges(src, nodes)


def test_edge_counts():
    _, edges = _all()
    assert "same_as" not in edges
    assert len(edges["projects_to"]) == 81
    assert len(edges["has_symptom"]) == 2151
    assert len(edges["has_syndrome"]) == 97
    assert len(edges["approx_of"]) == 30
    assert len(edges["has_manifestation"]) == 43
    assert len(edges["tcm_name_of"]) == 19
    assert len(edges["recommends"]) == 479
    assert len(edges["contains"]) == 3667
    assert len(edges["has_herb"]) == 53


def test_annotation_projection_and_syndrome_edges():
    _, edges = _all()
    assert any(
        e["from_id"] == "B:脘腹胀" and e["to_id"] == "A:腹胀" and e["origin"] == "annotation"
        for e in edges["projects_to"]
    )
    s213 = [e for e in edges["has_symptom"] if e["from_id"] == "Syndrome213"]
    assert len(s213) == 10
    assert {e["role"] for e in s213} <= {"主症", "次症", "舌脉"}


def test_guideline_edges_have_no_same_as():
    _, edges = _all()
    assert any(e["to_id"].startswith("SyndromeG:") for e in edges["has_syndrome"])
    assert all(e["relation"] in {"同义", "高度近义"} for e in edges["approx_of"])


def test_guideline_symptom_edges_carry_guideline_id():
    _, edges = _all()
    rows = [e for e in edges["has_symptom"] if e["from_id"].startswith("SyndromeG:")]
    assert all(e["guideline_id"] for e in rows)


def test_guideline_recommends_carry_guideline_id():
    _, edges = _all()
    rows = [e for e in edges["recommends"] if e["from_id"].startswith("SyndromeG:")]
    assert all(e["guideline_id"] for e in rows)


def test_contains_only_herbs_and_endpoints_exist():
    nodes, edges = _all()
    herb_ids = {n["id"] for n in nodes["herb"]}
    assert all(e["to_id"] in herb_ids for e in edges["contains"])
    assert all(e["ingredient_type"] == "herb" for e in edges["contains"])


def test_has_herb_edges_and_herb_properties():
    nodes, edges = _all()
    assert len(edges["has_herb"]) == 53
    herb_ids = {n["id"] for n in nodes["herb"]}
    rule_ids = {n["id"] for n in nodes["contraindication_rule"]}
    assert all(e["to_id"] in herb_ids for e in edges["has_herb"])
    assert all(e["from_id"] in rule_ids for e in edges["has_herb"])
    assert {e["side"] for e in edges["has_herb"]} == {"A", "B"}
    assert all(n["herb_b"] for n in nodes["contraindication_rule"])
    assert any(h["pregnancy_use"] == "禁用" for h in nodes["herb"])
    assert any(h["toxicity"] == "有毒" for h in nodes["herb"])


def test_validate_passes_and_reports_counts():
    nodes, edges = _all()
    report = validate(nodes, edges)
    assert report["ok"] is True
    assert report["errors"] == []
    assert report["counts"]["nodes"] == 2107
    assert report["counts"]["edges"] == 6620


def test_all_guideline_syndromes_have_symptom_edges():
    nodes, edges = _all()
    guideline_ids = {n["id"] for n in nodes["syndrome"] if n["source_type"] != "sofda"}
    assert guideline_ids <= {e["from_id"] for e in edges["has_symptom"]}


def test_validate_allows_guideline_without_formula():
    nodes, edges = _all()
    broken_nodes = copy.deepcopy(nodes)
    broken_edges = copy.deepcopy(edges)
    gid = next(n["id"] for n in broken_nodes["syndrome"] if n["source_type"] != "sofda")
    broken_edges["recommends"] = [e for e in broken_edges["recommends"] if e["from_id"] != gid]
    assert validate(broken_nodes, broken_edges)["ok"] is True


def test_validate_rejects_bad_approx_of():
    nodes, edges = _all()
    broken = copy.deepcopy(edges)
    broken["approx_of"].append(
        {
            "from_id": "SyndromeG:肝胃不和证",
            "to_id": "Syndrome213",
            "relation": "部分近似",
            "confidence": "中",
            "basis": "test",
            "source_ids": "GL-TEST",
        }
    )
    with pytest.raises(kg_build.BuildError):
        validate(nodes, broken)


def test_validate_rejects_missing_composition_with_contains():
    nodes, edges = _all()
    broken_nodes = copy.deepcopy(nodes)
    broken_edges = copy.deepcopy(edges)
    broken_nodes["formula"].append(
        {
            "id": "FormulaG:测试缺组成方",
            "name": "测试缺组成方",
            "dosage_form": "",
            "formula_type": "",
            "composition_status": "missing",
            "function": "",
            "ingredient": "",
            "usage": "",
            "source": "",
            "source_url": "",
        }
    )
    broken_edges["contains"].append(
        {
            "from_id": "FormulaG:测试缺组成方",
            "to_id": "H:甘草",
            "position": 1,
            "ingredient_type": "herb",
        }
    )
    with pytest.raises(kg_build.BuildError):
        validate(broken_nodes, broken_edges)


def test_validate_rejects_missing_reference():
    nodes, edges = _all()
    broken_nodes = copy.deepcopy(nodes)
    broken_nodes["herb"] = broken_nodes["herb"][1:]
    with pytest.raises(kg_build.BuildError):
        validate(broken_nodes, edges)


def test_validate_rejects_duplicate_node_id():
    nodes, edges = _all()
    broken = copy.deepcopy(nodes)
    broken["asymptom"].append(dict(broken["asymptom"][0]))
    with pytest.raises(kg_build.BuildError):
        validate(broken, edges)


def test_validate_warns_on_count_drift(monkeypatch):
    nodes, edges = _all()
    monkeypatch.setitem(kg_build.BASELINE, "nodes", 1)
    report = validate(nodes, edges)
    assert report["ok"] is True
    assert report["warnings"]


def test_build_writes_files_and_is_deterministic(tmp_path):
    first = build(tmp_path / "a")
    second = build(tmp_path / "b")
    names = sorted(f["path"] for f in first["files"])
    assert len(names) == 16
    for name in names:
        assert (tmp_path / "a" / name).read_bytes() == (tmp_path / "b" / name).read_bytes()
    assert (tmp_path / "a" / "manifest.json").exists()
    assert (tmp_path / "a" / "validation.json").exists()
    assert first["counts"]["nodes"] == 2107
    assert first["counts"]["edges"] == 6620


def test_no_review_status_in_headers(tmp_path):
    build(tmp_path)
    for path in tmp_path.glob("*.csv"):
        assert "review_status" not in path.open(encoding="utf-8-sig").readline()


def test_no_guideline_syndrome_or_same_as_files(tmp_path):
    build(tmp_path)
    names = {path.name for path in tmp_path.glob("*.csv")}
    assert "nodes_guideline_syndrome.csv" not in names
    assert "edges_same_as.csv" not in names
