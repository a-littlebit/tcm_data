from kg_build import build_nodes, load_sources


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
