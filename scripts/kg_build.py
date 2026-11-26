from __future__ import annotations

from collections import defaultdict

from kg_common import BuildError, read_csv, split_list

Row = dict[str, object]

SOURCE_PATHS = {
    "subgraph": "generated/sofda/spleen_stomach_subgraph_v2.csv",
    "a_layer": "generated/symptom/a_layer_categories.csv",
    "atom_index": "generated/symptom/symptom_atomic_index.csv",
    "b_to_a": "generated/symptom/b_to_a_projection.csv",
    "phrases": "generated/symptom/symptom_phrases.csv",
    "draft": "generated/symptom/symptom_atomic_draft.csv",
    "annotations": "curated/pending_review/symptom_unparsed_annotations.csv",
    "disease_nodes": "official/guideline/guideline_disease_nodes.csv",
    "disease_map": "official/guideline/guideline_disease_map.csv",
    "disease_syndrome": "official/guideline/guideline_disease_syndrome.csv",
    "disease_symptom": "curated/pending_review/guideline_disease_symptom.csv",
    "deferred": "curated/pending_review/guideline_mapping_deferred.csv",
    "dropped": "curated/rejected/guideline_mapping_dropped.csv",
    "formula_nodes": "generated/formula/nodes_formula.csv",
    "herb_nodes": "generated/formula/nodes_herb.csv",
    "syndrome_formula": "generated/formula/edges_syndrome_formula.csv",
    "formula_herb": "generated/formula/edges_formula_herb.csv",
    "rules": "generated/contraindication/herb_contraindication.csv",
    "herb_alias": "generated/contraindication/herb_alias.csv",
}


def load_sources() -> dict[str, list[dict[str, str]]]:
    return {key: read_csv(path) for key, path in SOURCE_PATHS.items()}


def _category(name: str) -> str:
    if name.startswith("脉"):
        return "脉象"
    if name.startswith(("舌", "苔", "镜面")):
        return "舌象"
    return "症状"


def _draft_atoms(draft: list[dict[str, str]]) -> set[str]:
    atoms: set[str] = set()
    for row in draft:
        atoms.update(split_list(row.get("B层原子词", "")))
    return atoms


def _unparsed_atoms(draft: list[dict[str, str]]) -> set[str]:
    atoms: set[str] = set()
    for row in draft:
        if row.get("建议状态") == "unparsed":
            atoms.update(split_list(row.get("B层原子词", "")))
    return atoms


def _atom_layers(src: dict[str, list[dict[str, str]]]) -> dict[str, set[str]]:
    syndrome_layers = {row["Syndrome_ID"]: row.get("layer", "") for row in src["subgraph"]}
    phrase_atoms = {row["原始短语"]: split_list(row.get("B层原子词", "")) for row in src["draft"]}
    layers: dict[str, set[str]] = defaultdict(set)
    for row in src["phrases"]:
        for atom in phrase_atoms.get(row["原始短语"], []):
            layers[atom].add(syndrome_layers.get(row["Syndrome_ID"], ""))
    for row in src["annotations"]:
        layers[row["拟原子词"]].add(syndrome_layers.get(row["来源证型ID"], ""))
    return layers


def _source_layer(atom: str, atom_layers: dict[str, set[str]]) -> str:
    values = atom_layers.get(atom, set())
    for layer in ("main", "classical", "excluded"):
        if layer in values:
            return layer
    return "unknown"


def build_nodes(src: dict[str, list[dict[str, str]]]) -> dict[str, list[Row]]:
    asymptom = sorted(
        (
            {"id": f"A:{row['A层核心主症']}", "name": row["A层核心主症"], "category": "症状"}
            for row in src["a_layer"]
        ),
        key=lambda row: row["id"],
    )

    atom_layers = _atom_layers(src)
    pseudo_atoms = _unparsed_atoms(src["draft"])
    all_atoms = (_draft_atoms(src["draft"]) - pseudo_atoms) | {
        row["拟原子词"] for row in src["annotations"]
    }
    bsymptom = sorted(
        (
            {
                "id": f"B:{atom}",
                "name": atom,
                "category": _category(atom),
                "source_layer": _source_layer(atom, atom_layers),
            }
            for atom in all_atoms
        ),
        key=lambda row: row["id"],
    )

    disease = sorted(
        (
            {"id": row["disease_id"], "name": row["name"], "type": row["type"]}
            for row in src["disease_nodes"]
        ),
        key=lambda row: row["id"],
    )

    guideline_syndrome: dict[str, Row] = {}
    for row in src["disease_syndrome"]:
        gs_id = f"GS:{row['guideline_id']}#{row['syndrome_id']}"
        item = {
            "id": gs_id,
            "name": row["syndrome_guideline"],
            "guideline_id": row["guideline_id"],
            "source_url": row["source_url"],
        }
        if gs_id in guideline_syndrome and guideline_syndrome[gs_id]["name"] != item["name"]:
            raise BuildError(f"指南证名冲突: {gs_id}")
        guideline_syndrome[gs_id] = item
    for row in src["deferred"]:
        gs_id = f"GS:{row['guideline_id']}#{row['syndrome_id']}"
        item = {
            "id": gs_id,
            "name": row["syndrome_guideline"],
            "guideline_id": row["guideline_id"],
            "source_url": row["source_url"],
        }
        if gs_id in guideline_syndrome and guideline_syndrome[gs_id]["name"] != item["name"]:
            raise BuildError(f"指南证名冲突: {gs_id}")
        guideline_syndrome[gs_id] = item

    syndrome = sorted(
        (
            {
                "id": row["Syndrome_ID"],
                "name": row["证候名称"],
                "aliases": row.get("证候异名", ""),
                "location_pattern": row.get("病位证素", ""),
                "nature_pattern": row.get("病性证素", ""),
                "scope_class": row.get("scope_class", ""),
                "is_core": int(row.get("is_core") or 0),
            }
            for row in src["subgraph"]
        ),
        key=lambda row: row["id"],
    )

    syndrome_ids = {row["Syndrome_ID"] for row in src["subgraph"]}
    formula_ids = {
        row["Formula_ID"] for row in src["syndrome_formula"] if row["Syndrome_ID"] in syndrome_ids
    }
    formula = sorted(
        (
            {
                "id": row["Formula_ID"],
                "name": row["Formula_name"],
                "dosage_form": row["dosage_form"],
                "formula_type": row["formula_type"],
            }
            for row in src["formula_nodes"]
            if row["Formula_ID"] in formula_ids
        ),
        key=lambda row: row["id"],
    )

    herb_names = {
        row["herb_name"]
        for row in src["formula_herb"]
        if row["Formula_ID"] in formula_ids and row["ingredient_type"] == "herb"
    }
    alias_map: dict[str, set[str]] = defaultdict(set)
    for row in src["herb_alias"]:
        alias_map[row["规范名"]].add(row["原始名"])
    herb_by_name: dict[str, Row] = {}
    for row in src["herb_nodes"]:
        name = row["herb_name"]
        if name not in herb_names:
            continue
        herb_by_name[name] = {
            "id": f"H:{name}",
            "name": name,
            "ingredient_type": row["ingredient_type"],
            "aliases": "；".join(sorted(alias_map.get(name, set()))),
        }
    herb = sorted(herb_by_name.values(), key=lambda row: row["id"])

    rules = sorted(src["rules"], key=lambda row: (row["type"], row["herb_a"], row["herb_b"]))
    contraindication_rule = [
        {
            "id": f"CR{index:03d}",
            "type": row["type"],
            "herb_a": row["herb_a"],
            "herb_b": row["herb_b"],
            "severity": row["severity"],
            "source": row["source"],
            "note": row["note"],
        }
        for index, row in enumerate(rules, 1)
    ]

    return {
        "asymptom": asymptom,
        "bsymptom": bsymptom,
        "disease": disease,
        "guideline_syndrome": sorted(guideline_syndrome.values(), key=lambda row: row["id"]),
        "syndrome": syndrome,
        "formula": formula,
        "herb": herb,
        "contraindication_rule": contraindication_rule,
    }
