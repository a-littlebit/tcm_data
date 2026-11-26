from kg_build import build_edges, build_nodes, load_sources


def test_node_counts_and_ids():
    nodes = build_nodes(load_sources())
    assert len(nodes["asymptom"]) == 14
    assert len(nodes["bsymptom"]) == 781
    assert len(nodes["disease"]) == 19
    assert len(nodes["guideline_syndrome"]) == 75
    assert len(nodes["syndrome"]) == 99
    assert len(nodes["formula"]) == 338
    assert len(nodes["herb"]) == 579
    assert len(nodes["contraindication_rule"]) == 141

    b_ids = {n["id"] for n in nodes["bsymptom"]}
    assert "B:胃脘胀痛" in b_ids
    assert "B:脘腹胀" in b_ids
    assert "B:大便或溏" not in b_ids
    gs_ids = {n["id"] for n in nodes["guideline_syndrome"]}
    assert "GS:GL-PM-2023#PM-D1" in gs_ids


def test_atom_category_and_layer():
    nodes = build_nodes(load_sources())
    by_name = {n["name"]: n for n in nodes["bsymptom"]}
    assert by_name["脉沉细弱"]["category"] == "脉象"
    assert by_name["舌淡苔薄白"]["category"] == "舌象"
    assert by_name["胃脘胀痛"]["category"] == "症状"
    assert by_name["胃脘胀痛"]["source_layer"] in {"main", "classical", "excluded", "unknown"}
    assert by_name["胃脘胀痛"]["source_layer"] == "main"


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
    assert len(edges["projects_to"]) == 81
    assert len(edges["has_symptom"]) == 1327
    assert len(edges["has_manifestation"]) == 43
    assert len(edges["has_syndrome"]) == 75
    assert len(edges["same_as"]) == 17
    assert len(edges["approx_of"]) == 57
    assert len(edges["tcm_name_of"]) == 19
    assert len(edges["recommends"]) == 369
    assert len(edges["contains"]) == 3262


def test_annotation_projection_and_syndrome_edges():
    _, edges = _all()
    assert any(
        e["from_id"] == "B:脘腹胀" and e["to_id"] == "A:腹胀" and e["origin"] == "annotation"
        for e in edges["projects_to"]
    )
    s213 = [e for e in edges["has_symptom"] if e["from_id"] == "Syndrome213"]
    assert len(s213) == 10
    assert {e["role"] for e in s213} <= {"主症", "次症", "舌脉"}


def test_deferred_concepts_have_no_syndrome_mapping():
    _, edges = _all()
    deferred = "GS:GL-PM-2023#PM-D1"
    assert any(e["to_id"] == deferred for e in edges["has_syndrome"])
    assert not any(e["from_id"] == deferred for e in edges["same_as"] + edges["approx_of"])


def test_contains_only_herbs_and_endpoints_exist():
    nodes, edges = _all()
    herb_ids = {n["id"] for n in nodes["herb"]}
    assert all(e["to_id"] in herb_ids for e in edges["contains"])
    assert all(e["ingredient_type"] == "herb" for e in edges["contains"])
