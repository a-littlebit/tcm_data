from __future__ import annotations

import argparse
import json
import platform
import shutil
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

from kg_common import (
    BUILD_DIR,
    BuildError,
    git_commit,
    git_dirty,
    read_csv,
    replace_dir,
    sha256_file,
    split_list,
    write_csv,
)

Row = dict[str, object]

# 事实来源用 15 个病种短名，disease_nodes 用规范病名；补齐中医病名的短名映射。
DISEASE_NAME_ALIASES = {
    "痞满": "DIS-T-WP",
    "胃痛": "DIS-T-WT",
    "泄泻": "DIS-T-XE",
    "腹痛": "DIS-T-FT",
    "呕吐": "DIS-T-OT",
    "胃下垂": "DIS-T-WX",
    "便血": "DIS-T-BX",
}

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
    "guideline_syndrome_nodes": "official/guideline/guideline_syndrome_nodes.csv",
    "guideline_syndrome_similarity": "curated/pending_review/guideline_syndrome_similarity.csv",
    "guideline_syndrome_symptoms": "curated/pending_review/guideline_syndrome_symptoms.csv",
    "guideline_symptom_atom_additions": "curated/pending_review/guideline_symptom_atom_additions.csv",
    "guideline_syndrome_formulas": "curated/pending_review/guideline_syndrome_formulas.csv",
    "guideline_formula_herbs": "curated/pending_review/guideline_formula_herbs.csv",
    "formula_nodes": "generated/formula/nodes_formula.csv",
    "formula_info": "curated/pending_review/guideline_formula_info_web.csv",
    "herb_nodes": "generated/formula/nodes_herb.csv",
    "syndrome_formula": "generated/formula/edges_syndrome_formula.csv",
    "formula_herb": "generated/formula/edges_formula_herb.csv",
    "rules": "generated/contraindication/herb_contraindication.csv",
    "herb_alias": "generated/contraindication/herb_alias.csv",
}

NODE_FILES: dict[str, tuple[str, list[str]]] = {
    "asymptom": ("nodes_asymptom.csv", ["id", "name", "category"]),
    "bsymptom": ("nodes_bsymptom.csv", ["id", "name", "category", "source_layer"]),
    "disease": ("nodes_disease.csv", ["id", "name", "type"]),
    "syndrome": (
        "nodes_syndrome.csv",
        [
            "id",
            "name",
            "aliases",
            "location_pattern",
            "nature_pattern",
            "scope_classes",
            "is_core",
            "source_type",
            "source_ids",
        ],
    ),
    "formula": (
        "nodes_formula.csv",
        [
            "id",
            "name",
            "dosage_form",
            "formula_type",
            "composition_status",
            "function",
            "ingredient",
            "usage",
            "source",
            "source_url",
        ],
    ),
    "herb": (
        "nodes_herb.csv",
        [
            "id",
            "name",
            "ingredient_type",
            "aliases",
            "pregnancy_use",
            "toxicity",
            "contraindication_source",
            "contraindication_note",
            "source_type",
            "source_ids",
        ],
    ),
    "contraindication_rule": (
        "nodes_contraindication_rule.csv",
        ["id", "type", "herb_a", "herb_b", "severity", "source", "note"],
    ),
}

EDGE_FILES: dict[str, tuple[str, list[str]]] = {
    "projects_to": ("edges_projects_to.csv", ["from_id", "to_id", "basis", "origin"]),
    "has_symptom": (
        "edges_has_symptom.csv",
        ["from_id", "to_id", "role", "evidence_phrase", "guideline_id"],
    ),
    "has_manifestation": (
        "edges_has_manifestation.csv",
        ["from_id", "to_id", "guideline_id", "evidence_phrases"],
    ),
    "has_syndrome": ("edges_has_syndrome.csv", ["from_id", "to_id"]),
    "approx_of": (
        "edges_approx_of.csv",
        ["from_id", "to_id", "relation", "confidence", "basis", "source_ids"],
    ),
    "tcm_name_of": ("edges_tcm_name_of.csv", ["from_id", "to_id", "subtype"]),
    "recommends": (
        "edges_recommends.csv",
        [
            "from_id",
            "to_id",
            "source",
            "ambiguous_name",
            "guideline_id",
            "evidence_level",
            "recommendation_level",
            "note",
        ],
    ),
    "contains": (
        "edges_contains.csv",
        ["from_id", "to_id", "position", "ingredient_type"],
    ),
    "has_herb": (
        "edges_has_herb.csv",
        ["from_id", "to_id", "side", "category"],
    ),
}

EDGE_ENDPOINTS: dict[str, tuple[str, str]] = {
    "projects_to": ("bsymptom", "asymptom"),
    "has_symptom": ("syndrome", "bsymptom"),
    "has_manifestation": ("disease", "asymptom"),
    "has_syndrome": ("disease", "syndrome"),
    "approx_of": ("syndrome", "syndrome"),
    "tcm_name_of": ("disease", "disease"),
    "recommends": ("syndrome", "formula"),
    "contains": ("formula", "herb"),
    "has_herb": ("contraindication_rule", "herb"),
}

BASELINE: dict[str, int] = {
    "nodes": 2107,
    "edges": 6620,
    "asymptom": 14,
    "bsymptom": 901,
    "disease": 19,
    "syndrome": 154,
    "formula": 391,
    "herb": 615,
    "contraindication_rule": 13,
    "projects_to": 81,
    "has_symptom": 2151,
    "has_manifestation": 43,
    "has_syndrome": 97,
    "approx_of": 30,
    "tcm_name_of": 19,
    "recommends": 479,
    "contains": 3667,
    "has_herb": 53,
}

ROLE_VALUES = {"主症", "次症", "舌脉"}
PAIR_RULE_TYPES = {"十八反", "十九畏"}


def load_sources() -> dict[str, list[dict[str, str]]]:
    return {key: read_csv(path) for key, path in SOURCE_PATHS.items()}


def _category(name: str) -> str:
    if name.startswith("脉"):
        return "脉象"
    if name.startswith(("舌", "苔", "镜面")):
        return "舌象"
    return "症状"


def _normalize_aliases(value: str) -> str:
    text = str(value or "").replace("虛", "虚")
    for sep in ("；", "，", ",", ";", "／", "/"):
        text = text.replace(sep, "、")
    parts = [part.strip() for part in text.split("、") if part.strip()]
    return "、".join(dict.fromkeys(parts))


DOSAGE_FORM_BY_SUFFIX = [("汤", "汤剂"), ("饮", "汤剂"), ("煎", "汤剂"), ("丸", "丸剂"), ("散", "散剂")]
DOSAGE_FORM_OVERRIDES = {"痛泻要方": "汤剂"}


def _dosage_form(name: str) -> str:
    if name in DOSAGE_FORM_OVERRIDES:
        return DOSAGE_FORM_OVERRIDES[name]
    if "合" in name:
        return "汤剂"
    for suffix, form in DOSAGE_FORM_BY_SUFFIX:
        if name.endswith(suffix):
            return form
    return ""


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


def _category_map(alias_rows: list[dict[str, str]]) -> dict[str, set[str]]:
    mapping: dict[str, set[str]] = defaultdict(set)
    for row in alias_rows:
        mapping[row["规范名"]].add(row["原始名"])
    return mapping


def _expand_herb(
    name: str,
    category_map: dict[str, set[str]],
    herb_names: set[str],
) -> set[str]:
    return ((set(category_map.get(name, set())) | {name}) - {""}) & herb_names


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
    guideline_atoms = {row["atom"] for row in src["guideline_symptom_atom_additions"]}
    all_atoms = (
        _draft_atoms(src["draft"]) - pseudo_atoms
    ) | {row["拟原子词"] for row in src["annotations"]} | guideline_atoms
    bsymptom = sorted(
        (
            {
                "id": f"B:{atom}",
                "name": atom,
                "category": _category(atom),
                "source_layer": (
                    "guideline" if atom in guideline_atoms else _source_layer(atom, atom_layers)
                ),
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

    syndrome = [
        {
            "id": row["Syndrome_ID"],
            "name": row["证候名称"],
            "aliases": _normalize_aliases(row.get("证候异名", "")),
            "location_pattern": row.get("病位证素", ""),
            "nature_pattern": row.get("病性证素", ""),
            "scope_classes": row.get("scope_class", ""),
            "is_core": int(row.get("is_core") or 0),
            "source_type": "sofda",
            "source_ids": "SoFDA",
        }
        for row in src["subgraph"]
    ]
    syndrome += [
        {
            "id": row["syndrome_id"],
            "name": row["name"],
            "aliases": _normalize_aliases(row["aliases"]),
            "location_pattern": "",
            "nature_pattern": "",
            "scope_classes": row["scope_classes"],
            "is_core": 0,
            "source_type": row["source_types"],
            "source_ids": row["source_ids"],
        }
        for row in src["guideline_syndrome_nodes"]
    ]
    syndrome.sort(key=lambda row: row["id"])

    syndrome_ids = {row["Syndrome_ID"] for row in src["subgraph"]}
    formula_ids = {
        row["Formula_ID"] for row in src["syndrome_formula"] if row["Syndrome_ID"] in syndrome_ids
    }
    formula_ids |= {
        row["formula_id"]
        for row in src["guideline_syndrome_formulas"]
        if row["match_type"] in {"exact", "alias"} and row["formula_id"]
    }
    formula_info = {row["formula_id"]: row for row in src["formula_info"]}

    def _formula_info(formula_id: str, key: str) -> str:
        return formula_info.get(formula_id, {}).get(key, "")

    formula = sorted(
        (
            {
                "id": row["Formula_ID"],
                "name": row["Formula_name"],
                "dosage_form": row["dosage_form"],
                "formula_type": row["formula_type"],
                "composition_status": "complete",
                "function": _formula_info(row["Formula_ID"], "function"),
                "ingredient": _formula_info(row["Formula_ID"], "ingredient"),
                "usage": _formula_info(row["Formula_ID"], "usage"),
                "source": _formula_info(row["Formula_ID"], "source"),
                "source_url": _formula_info(row["Formula_ID"], "source_url"),
            }
            for row in src["formula_nodes"]
            if row["Formula_ID"] in formula_ids
        ),
        key=lambda row: row["id"],
    )

    formula_by_guideline: dict[str, Row] = {}
    for row in src["guideline_syndrome_formulas"]:
        if row["match_type"] != "new":
            continue
        name = row["formula_name"]
        formula_id = f"FormulaG:{name}"
        item = formula_by_guideline.setdefault(
            name,
            {
                "id": formula_id,
                "name": name,
                "dosage_form": _dosage_form(name),
                "formula_type": "传统剂型" if _dosage_form(name) else "",
                "composition_status": row["composition_status"],
                "function": _formula_info(formula_id, "function"),
                "ingredient": _formula_info(formula_id, "ingredient"),
                "usage": _formula_info(formula_id, "usage"),
                "source": _formula_info(formula_id, "source"),
                "source_url": _formula_info(formula_id, "source_url"),
            },
        )
        if row["composition_status"] == "missing":
            item["composition_status"] = "missing"
    formula = sorted(formula + list(formula_by_guideline.values()), key=lambda row: row["id"])

    herb_names = {
        row["herb_name"]
        for row in src["formula_herb"]
        if row["Formula_ID"] in formula_ids and row["ingredient_type"] == "herb"
    }
    guideline_herb_sources: dict[str, set[str]] = defaultdict(set)
    for row in src["guideline_formula_herbs"]:
        guideline_herb_sources[row["herb_name"]].update(
            value for value in row["source_ids"].split("|") if value
        )
    herb_names |= set(guideline_herb_sources)

    alias_map: dict[str, set[str]] = defaultdict(set)
    for row in src["herb_alias"]:
        alias_map[row["规范名"]].add(row["原始名"])
    category_map = _category_map(src["herb_alias"])

    pregnancy: dict[str, set[str]] = defaultdict(set)
    toxicity: dict[str, set[str]] = defaultdict(set)
    contra_source: dict[str, set[str]] = defaultdict(set)
    contra_note: dict[str, set[str]] = defaultdict(set)
    for row in src["rules"]:
        if row["herb_b"]:
            continue
        for name in _expand_herb(row["herb_a"], category_map, herb_names):
            if row["type"] in {"妊娠禁用", "妊娠慎用"}:
                pregnancy[name].add(row["type"])
            if row["type"] in {"有毒", "小毒"}:
                toxicity[name].add(row["type"])
            contra_source[name].add(row["source"])
            contra_note[name].add(row["note"])

    def _herb_row(name: str, ingredient_type: str, source_type: str, source_ids: str) -> Row:
        return {
            "id": f"H:{name}",
            "name": name,
            "ingredient_type": ingredient_type,
            "aliases": "；".join(sorted(alias_map.get(name, set()))),
            "pregnancy_use": (
                "禁用"
                if "妊娠禁用" in pregnancy.get(name, set())
                else ("慎用" if "妊娠慎用" in pregnancy.get(name, set()) else "")
            ),
            "toxicity": (
                "有毒"
                if "有毒" in toxicity.get(name, set())
                else ("小毒" if "小毒" in toxicity.get(name, set()) else "")
            ),
            "contraindication_source": "；".join(sorted(contra_source.get(name, set()))),
            "contraindication_note": "；".join(sorted(contra_note.get(name, set()))),
            "source_type": source_type,
            "source_ids": source_ids,
        }

    herb_by_name: dict[str, Row] = {}
    for row in src["herb_nodes"]:
        name = row["herb_name"]
        if name not in herb_names:
            continue
        herb_by_name[name] = _herb_row(name, row["ingredient_type"], "sofda", "SoFDA")
    sofda_herb_names = {row["herb_name"] for row in src["herb_nodes"]}
    for name in sorted(set(guideline_herb_sources) - sofda_herb_names):
        herb_by_name[name] = _herb_row(
            name,
            "herb",
            "guideline",
            "|".join(sorted(guideline_herb_sources[name])),
        )
    herb = sorted(herb_by_name.values(), key=lambda row: row["id"])

    rules = sorted(src["rules"], key=lambda row: (row["type"], row["herb_a"], row["herb_b"]))
    contraindication_rule: list[Row] = []
    for index, row in enumerate(rules, 1):
        if not row["herb_b"]:
            continue
        side_a = _expand_herb(row["herb_a"], category_map, herb_names)
        side_b = _expand_herb(row["herb_b"], category_map, herb_names)
        if not side_a or not side_b:
            continue
        contraindication_rule.append(
            {
                "id": f"CR{index:03d}",
                "type": row["type"],
                "herb_a": row["herb_a"],
                "herb_b": row["herb_b"],
                "severity": row["severity"],
                "source": row["source"],
                "note": row["note"],
            }
        )

    return {
        "asymptom": asymptom,
        "bsymptom": bsymptom,
        "disease": disease,
        "syndrome": syndrome,
        "formula": formula,
        "herb": herb,
        "contraindication_rule": contraindication_rule,
    }


def _put_edge(index: dict[tuple, Row], key: tuple, item: Row, label: str) -> None:
    if key in index:
        existing = index[key]
        if existing == item:
            return
        raise BuildError(f"{label} 重复且内容不一致: {key}")
    index[key] = item


def _merge_symptom_edge(index: dict[tuple, Row], key: tuple, item: Row) -> None:
    if key not in index:
        index[key] = item
        return
    existing = index[key]
    if existing["role"] != item["role"]:
        if not (existing["guideline_id"] or item["guideline_id"]):
            raise BuildError(f"HAS_SYMPTOM 角色冲突: {key}")
        priority = {"主症": 0, "次症": 1, "舌脉": 2}
        keep = item if priority[item["role"]] < priority[existing["role"]] else existing
        keep["guideline_id"] = "|".join(
            sorted(
                {value for value in existing["guideline_id"].split("|") if value}
                | {value for value in item["guideline_id"].split("|") if value}
            )
        )
        index[key] = keep
        return
    existing["guideline_id"] = "|".join(
        sorted(
            {value for value in existing["guideline_id"].split("|") if value}
            | {value for value in item["guideline_id"].split("|") if value}
        )
    )
    if item["evidence_phrase"] < existing["evidence_phrase"]:
        existing["evidence_phrase"] = item["evidence_phrase"]


def _put_contains(index: dict[tuple, Row], key: tuple, item: Row) -> None:
    if key not in index:
        index[key] = item
        return
    if int(item["position"]) < int(index[key]["position"]):
        index[key] = item


def build_edges(
    src: dict[str, list[dict[str, str]]],
    nodes: dict[str, list[Row]],
) -> dict[str, list[Row]]:
    syndrome_ids = {row["Syndrome_ID"] for row in src["subgraph"]}
    formula_ids = {
        row["Formula_ID"] for row in src["syndrome_formula"] if row["Syndrome_ID"] in syndrome_ids
    }
    formula_ids |= {
        row["formula_id"]
        for row in src["guideline_syndrome_formulas"]
        if row["match_type"] in {"exact", "alias"} and row["formula_id"]
    }
    pseudo_atoms = _unparsed_atoms(src["draft"])
    unparsed_phrases = {
        row["原始短语"] for row in src["draft"] if row.get("建议状态") == "unparsed"
    }
    phrase_atoms = {
        row["原始短语"]: split_list(row.get("B层原子词", "")) for row in src["draft"]
    }

    projects: dict[tuple, Row] = {}
    basis_by_atom = {row["B层原子词"]: row["投影依据"] for row in src["b_to_a"]}
    for row in src["atom_index"]:
        atom = row["原子词"]
        a_layer = row.get("A层核心主症", "").strip()
        if not a_layer or atom in pseudo_atoms:
            continue
        item = {
            "from_id": f"B:{atom}",
            "to_id": f"A:{a_layer}",
            "basis": basis_by_atom.get(atom, "atomic_index"),
            "origin": "index",
        }
        _put_edge(projects, (item["from_id"],), item, "PROJECTS_TO")
    for row in src["annotations"]:
        a_layer = row.get("A层核心主症", "").strip()
        if not a_layer:
            continue
        from_id = f"B:{row['拟原子词']}"
        if (from_id,) in projects:
            continue
        item = {
            "from_id": from_id,
            "to_id": f"A:{a_layer}",
            "basis": "manual_annotation",
            "origin": "annotation",
        }
        _put_edge(projects, (from_id,), item, "PROJECTS_TO")

    has_symptom: dict[tuple, Row] = {}
    for row in src["phrases"]:
        phrase = row["原始短语"]
        if phrase in unparsed_phrases:
            continue
        for atom in phrase_atoms.get(phrase, []):
            item = {
                "from_id": row["Syndrome_ID"],
                "to_id": f"B:{atom}",
                "role": row["字段"],
                "evidence_phrase": phrase,
                "guideline_id": "",
            }
            _merge_symptom_edge(
                has_symptom,
                (item["from_id"], item["to_id"]),
                item,
            )
    for row in src["annotations"]:
        item = {
            "from_id": row["来源证型ID"],
            "to_id": f"B:{row['拟原子词']}",
            "role": row["字段"],
            "evidence_phrase": row["原始短语"],
            "guideline_id": "",
        }
        _merge_symptom_edge(
            has_symptom,
            (item["from_id"], item["to_id"]),
            item,
        )
    for row in src["guideline_syndrome_symptoms"]:
        item = {
            "from_id": row["syndrome_id"],
            "to_id": f"B:{row['b_atom']}",
            "role": row["role"],
            "evidence_phrase": row["original_phrase"],
            "guideline_id": row["guideline_id"],
        }
        _merge_symptom_edge(
            has_symptom,
            (item["from_id"], item["to_id"]),
            item,
        )

    manifestation_groups: dict[tuple, dict[str, set[str] | str]] = {}
    for row in src["disease_symptom"]:
        key = (row["disease_id"], row["a_layer"])
        group = manifestation_groups.setdefault(
            key,
            {
                "from_id": row["disease_id"],
                "to_id": f"A:{row['a_layer']}",
                "guideline_ids": set(),
                "evidence": set(),
            },
        )
        group["guideline_ids"].add(row["source_id"])
        group["evidence"].add(row["guideline_symptom"])
    has_manifestation = [
        {
            "from_id": group["from_id"],
            "to_id": group["to_id"],
            "guideline_id": "；".join(sorted(group["guideline_ids"])),
            "evidence_phrases": "；".join(sorted(group["evidence"])),
        }
        for group in manifestation_groups.values()
    ]
    has_manifestation.sort(key=lambda row: (row["from_id"], row["to_id"]))

    has_syndrome: dict[tuple, Row] = {}
    for row in src["disease_syndrome"]:
        item = {"from_id": row["disease_id"], "to_id": row["syndrome_id"]}
        _put_edge(has_syndrome, (item["from_id"], item["to_id"]), item, "HAS_SYNDROME")

    source_ids_by_syndrome = {row["id"]: row["source_ids"] for row in nodes["syndrome"]}
    approx_of: dict[tuple, Row] = {}
    for row in src["guideline_syndrome_similarity"]:
        if row["relation"] not in {"同义", "高度近义"}:
            continue
        item = {
            "from_id": row["syndrome_id"],
            "to_id": row["sofda_syndrome_id"],
            "relation": row["relation"],
            "confidence": row["confidence"],
            "basis": row["basis"],
            "source_ids": source_ids_by_syndrome.get(row["syndrome_id"], ""),
        }
        _put_edge(approx_of, (item["from_id"], item["to_id"]), item, "APPROX_OF")

    tcm_name_of: dict[tuple, Row] = {}
    for row in src["disease_map"]:
        key = (row["western_id"], row["tcm_id"], row["subtype"])
        item = {"from_id": row["western_id"], "to_id": row["tcm_id"], "subtype": row["subtype"]}
        _put_edge(tcm_name_of, key, item, "TCM_NAME_OF")

    recommends: dict[tuple, Row] = {}
    for row in src["syndrome_formula"]:
        if row["Syndrome_ID"] not in syndrome_ids:
            continue
        item = {
            "from_id": row["Syndrome_ID"],
            "to_id": row["Formula_ID"],
            "source": row["source"],
            "ambiguous_name": int(row.get("ambiguous_name") or 0),
            "guideline_id": "",
            "evidence_level": "",
            "recommendation_level": "",
            "note": "",
        }
        _put_edge(recommends, (item["from_id"], item["to_id"], ""), item, "RECOMMENDS")
    for row in src["guideline_syndrome_formulas"]:
        formula_id = row["formula_id"] or f"FormulaG:{row['formula_name']}"
        item = {
            "from_id": row["syndrome_id"],
            "to_id": formula_id,
            "source": "guideline",
            "ambiguous_name": 0,
            "guideline_id": row["guideline_id"],
            "evidence_level": row["evidence_level"],
            "recommendation_level": row["recommendation_level"],
            "note": row["note"],
        }
        _put_edge(
            recommends,
            (item["from_id"], item["to_id"], item["guideline_id"]),
            item,
            "RECOMMENDS",
        )

    contains: dict[tuple, Row] = {}
    for row in src["formula_herb"]:
        if row["Formula_ID"] not in formula_ids or row["ingredient_type"] != "herb":
            continue
        position = int(row.get("position") or 0)
        item = {
            "from_id": row["Formula_ID"],
            "to_id": f"H:{row['herb_name']}",
            "position": position,
            "ingredient_type": row["ingredient_type"],
        }
        _put_contains(
            contains,
            (item["from_id"], item["to_id"]),
            item,
        )
    for row in src["guideline_formula_herbs"]:
        position = int(row["position"])
        item = {
            "from_id": row["formula_id"],
            "to_id": f"H:{row['herb_name']}",
            "position": position,
            "ingredient_type": "herb",
        }
        _put_contains(
            contains,
            (item["from_id"], item["to_id"]),
            item,
        )

    has_herb: dict[tuple, Row] = {}
    category_map = _category_map(src["herb_alias"])
    herb_names = {row["name"] for row in nodes["herb"]}
    for rule in nodes["contraindication_rule"]:
        for side, raw in (("A", rule["herb_a"]), ("B", rule["herb_b"])):
            for name in _expand_herb(raw, category_map, herb_names):
                item = {
                    "from_id": rule["id"],
                    "to_id": f"H:{name}",
                    "side": side,
                    "category": raw,
                }
                _put_edge(
                    has_herb,
                    (item["from_id"], item["to_id"]),
                    item,
                    "HAS_HERB",
                )

    ordered_contains = sorted(
        contains.values(), key=lambda row: (row["from_id"], int(row["position"]))
    )
    position_counter: dict[str, int] = defaultdict(int)
    for row in ordered_contains:
        position_counter[row["from_id"]] += 1
        row["position"] = position_counter[row["from_id"]]

    return {
        "projects_to": sorted(projects.values(), key=lambda row: row["from_id"]),
        "has_symptom": sorted(has_symptom.values(), key=lambda row: (row["from_id"], row["to_id"])),
        "has_manifestation": has_manifestation,
        "has_syndrome": sorted(has_syndrome.values(), key=lambda row: (row["from_id"], row["to_id"])),
        "approx_of": sorted(approx_of.values(), key=lambda row: (row["from_id"], row["to_id"])),
        "tcm_name_of": sorted(
            tcm_name_of.values(), key=lambda row: (row["from_id"], row["to_id"], row["subtype"])
        ),
        "recommends": sorted(
            recommends.values(),
            key=lambda row: (row["from_id"], row["to_id"], row["guideline_id"]),
        ),
        "contains": ordered_contains,
        "has_herb": sorted(has_herb.values(), key=lambda row: (row["from_id"], row["to_id"])),
    }


def _edge_key(edge_type: str, row: Row) -> tuple:
    if edge_type == "projects_to":
        return (row["from_id"],)
    if edge_type == "tcm_name_of":
        return (row["from_id"], row["to_id"], row["subtype"])
    if edge_type == "contains":
        return (row["from_id"], row["to_id"])
    if edge_type == "recommends":
        return (row["from_id"], row["to_id"], row["guideline_id"])
    return (row["from_id"], row["to_id"])


def _counts(
    nodes: dict[str, list[Row]],
    edges: dict[str, list[Row]],
) -> dict[str, int]:
    counts = {
        "nodes": sum(len(rows) for rows in nodes.values()),
        "edges": sum(len(rows) for rows in edges.values()),
    }
    counts.update({key: len(rows) for key, rows in nodes.items()})
    counts.update({key: len(rows) for key, rows in edges.items()})
    return counts


def validate(
    nodes: dict[str, list[Row]],
    edges: dict[str, list[Row]],
) -> dict[str, object]:
    errors: list[str] = []
    warnings: list[str] = []

    node_ids = {key: {row["id"] for row in rows} for key, rows in nodes.items()}
    for key, rows in nodes.items():
        ids = [row["id"] for row in rows]
        if len(ids) != len(set(ids)):
            errors.append(f"节点 ID 重复: {key}")

    for edge_type, rows in edges.items():
        seen: set[tuple] = set()
        for row in rows:
            key = _edge_key(edge_type, row)
            if key in seen:
                errors.append(f"边唯一键重复: {edge_type} {key}")
            seen.add(key)

    for edge_type, (from_key, to_key) in EDGE_ENDPOINTS.items():
        for row in edges[edge_type]:
            if row["from_id"] not in node_ids[from_key]:
                errors.append(f"{edge_type} 起点不存在: {row['from_id']}")
            if row["to_id"] not in node_ids[to_key]:
                errors.append(f"{edge_type} 终点不存在: {row['to_id']}")

    has_symptom_from = {row["from_id"] for row in edges["has_symptom"]}
    recommends_from = {row["from_id"] for row in edges["recommends"]}
    for syndrome in nodes["syndrome"]:
        if syndrome["source_type"] != "sofda":
            continue
        if syndrome["id"] not in has_symptom_from:
            errors.append(f"证型没有症状边: {syndrome['id']}")
        if syndrome["id"] not in recommends_from:
            errors.append(f"证型没有方剂边: {syndrome['id']}")

    projection_counts = Counter(row["from_id"] for row in edges["projects_to"])
    for atom_id, count in projection_counts.items():
        if count > 1:
            errors.append(f"B 原子有多个 A 投影: {atom_id}")

    for row in edges["has_symptom"]:
        if row["role"] not in ROLE_VALUES:
            errors.append(f"HAS_SYMPTOM 角色非法: {row['from_id']} {row['role']}")
        if not row["evidence_phrase"]:
            errors.append(f"HAS_SYMPTOM 证据为空: {row['from_id']}")
    for row in edges["has_manifestation"]:
        if not row["evidence_phrases"]:
            errors.append(f"HAS_MANIFESTATION 证据为空: {row['from_id']}")

    contains_from = {row["from_id"] for row in edges["contains"]}
    for formula in nodes["formula"]:
        if formula["id"] in contains_from:
            continue
        if formula["composition_status"] == "missing":
            continue
        errors.append(f"方剂没有组成: {formula['id']}")
    missing_composition = {
        row["id"] for row in nodes["formula"] if row["composition_status"] == "missing"
    }
    for row in edges["contains"]:
        if row["from_id"] in missing_composition:
            errors.append(f"缺组成方剂不应有组成边: {row['from_id']}")

    for rule in nodes["contraindication_rule"]:
        if rule["type"] not in PAIR_RULE_TYPES:
            errors.append(f"药对规则类型非法: {rule['id']} {rule['type']}")
        if not rule["herb_b"]:
            errors.append(f"药对规则缺少 herb_b: {rule['id']}")

    rule_sides: dict[str, set[str]] = defaultdict(set)
    for row in edges["has_herb"]:
        if row["side"] not in {"A", "B"}:
            errors.append(f"HAS_HERB side 非法: {row['from_id']} {row['side']}")
        rule_sides[row["from_id"]].add(row["side"])
    for rule in nodes["contraindication_rule"]:
        if rule_sides.get(rule["id"]) != {"A", "B"}:
            errors.append(f"药对规则没有连到两侧 Herb: {rule['id']}")

    for herb in nodes["herb"]:
        if herb["pregnancy_use"] not in {"", "禁用", "慎用"}:
            errors.append(f"Herb pregnancy_use 非法: {herb['id']} {herb['pregnancy_use']}")
        if herb["toxicity"] not in {"", "有毒", "小毒"}:
            errors.append(f"Herb toxicity 非法: {herb['id']} {herb['toxicity']}")

    sofda_syndrome_ids = {
        row["id"] for row in nodes["syndrome"] if row["source_type"] == "sofda"
    }
    for syndrome in nodes["syndrome"]:
        if syndrome["source_type"] == "sofda":
            if syndrome["source_ids"] != "SoFDA":
                errors.append(f"SoFDA 证型来源字段非法: {syndrome['id']}")
        elif not syndrome["source_type"] or not syndrome["source_ids"]:
            errors.append(f"指南证型缺少来源字段: {syndrome['id']}")

    for row in edges["approx_of"]:
        if not row["from_id"].startswith("SyndromeG:"):
            errors.append(f"APPROX_OF 起点不是指南证型: {row['from_id']}")
        if row["to_id"] not in sofda_syndrome_ids:
            errors.append(f"APPROX_OF 终点不是 SoFDA 证型: {row['to_id']}")
        if row["relation"] not in {"同义", "高度近义"}:
            errors.append(f"APPROX_OF 关系等级非法: {row['from_id']} {row['relation']}")
    for row in edges["has_syndrome"]:
        if not row["to_id"].startswith("SyndromeG:"):
            errors.append(f"HAS_SYNDROME 终点不是指南证型: {row['to_id']}")

    for row in edges["has_symptom"]:
        if row["from_id"].startswith("SyndromeG:") and not row["guideline_id"]:
            errors.append(f"指南症状边缺少 guideline_id: {row['from_id']}")
    for row in edges["recommends"]:
        if row["from_id"].startswith("SyndromeG:") and not row["guideline_id"]:
            errors.append(f"指南方剂边缺少 guideline_id: {row['from_id']}")

    if len(nodes["asymptom"]) != 14:
        errors.append("A 层主症数量不是 14")
    if len(sofda_syndrome_ids) != 99:
        errors.append("SoFDA 证型数量不是 99")
    if len(nodes["disease"]) != 19:
        errors.append("病名数量不是 19")

    actual = _counts(nodes, edges)
    for key, expected in BASELINE.items():
        if actual.get(key) != expected:
            warnings.append(f"{key}: 实际 {actual.get(key)}，基线 {expected}")

    if errors:
        raise BuildError("；".join(errors))

    return {
        "ok": True,
        "errors": errors,
        "warnings": warnings,
        "counts": actual,
        "baseline": dict(BASELINE),
        "delta": {key: actual.get(key, 0) - expected for key, expected in BASELINE.items()},
    }


def write_build(
    out_dir: Path,
    nodes: dict[str, list[Row]],
    edges: dict[str, list[Row]],
    validation: dict[str, object],
) -> dict[str, object]:
    out_dir = Path(out_dir)
    tmp_dir = out_dir.parent / (out_dir.name + ".tmp")
    if tmp_dir.exists():
        shutil.rmtree(tmp_dir)
    tmp_dir.mkdir(parents=True)

    files: list[dict[str, object]] = []
    for key, (filename, fieldnames) in NODE_FILES.items():
        path = tmp_dir / filename
        write_csv(path, nodes[key], fieldnames)
        files.append({"path": filename, "rows": len(nodes[key]), "sha256": sha256_file(path)})
    for key, (filename, fieldnames) in EDGE_FILES.items():
        path = tmp_dir / filename
        write_csv(path, edges[key], fieldnames)
        files.append({"path": filename, "rows": len(edges[key]), "sha256": sha256_file(path)})
    files.sort(key=lambda item: item["path"])

    manifest = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source_commit": git_commit(),
        "git_dirty": git_dirty(),
        "python_version": platform.python_version(),
        "counts": validation["counts"],
        "baseline": validation["baseline"],
        "delta": validation["delta"],
        "files": files,
    }
    (tmp_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (tmp_dir / "validation.json").write_text(
        json.dumps(validation, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    replace_dir(tmp_dir, out_dir)
    return manifest


def build(out_dir: Path = BUILD_DIR) -> dict[str, object]:
    src = load_sources()
    nodes = build_nodes(src)
    edges = build_edges(src, nodes)

    pseudo_ids = {f"B:{atom}" for atom in _unparsed_atoms(src["draft"])}
    graph_b_ids = {row["id"] for row in nodes["bsymptom"]}
    if pseudo_ids & graph_b_ids:
        raise BuildError(f"伪原子进入图谱: {sorted(pseudo_ids & graph_b_ids)}")

    validation = validate(nodes, edges)
    manifest = write_build(Path(out_dir), nodes, edges, validation)
    print(f"nodes: {validation['counts']['nodes']} edges: {validation['counts']['edges']}")
    return manifest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="构建脾胃知识图谱最小数据包")
    parser.add_argument("--out", default=str(BUILD_DIR))
    args = parser.parse_args(argv)
    try:
        build(Path(args.out))
    except BuildError as exc:
        print(f"build failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
