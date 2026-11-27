from __future__ import annotations

import ast
import csv
from collections import defaultdict
from pathlib import Path

ALIASES = {
    "脾胃虚寒（弱）证": "脾胃虚寒证",
    "脾胃虚弱（寒）证": "脾胃虚弱证",
    "脾胃虚弱证（脾胃虚寒证）": "脾胃虚弱证",
}

SOURCE_TYPE_MAP = {
    "国际组织标准": "standard",
    "国家标准": "standard",
    "专家共识": "consensus",
    "诊疗指南": "guideline",
    "指南释义": "guideline",
}

DISEASE_NAME_ALIASES = {
    "痞满": "DIS-T-WP",
    "胃痛": "DIS-T-WT",
    "泄泻": "DIS-T-XE",
    "腹痛": "DIS-T-FT",
    "呕吐": "DIS-T-OT",
    "胃下垂": "DIS-T-WX",
    "便血": "DIS-T-BX",
}

TABLE_FIELDS: dict[str, list[str]] = {
    "nodes": [
        "syndrome_id",
        "name",
        "aliases",
        "source_types",
        "source_ids",
        "scope_classes",
    ],
    "sources": [
        "syndrome_id",
        "guideline_id",
        "original_name",
        "primary_text",
        "secondary_text",
        "tongue_text",
        "note",
    ],
    "disease_syndrome": [
        "disease_id",
        "western_disease",
        "tcm_disease",
        "syndrome_id",
        "guideline_id",
        "source_text",
        "note",
    ],
    "alias": [
        "guideline_id",
        "original_name",
        "canonical_name",
        "note",
        "复核状态",
        "复核意见",
    ],
    "similarity": [
        "syndrome_id",
        "sofda_syndrome_id",
        "sofda_syndrome_name",
        "relation",
        "confidence",
        "basis",
        "note",
        "复核状态",
        "复核意见",
    ],
    "symptoms": [
        "syndrome_id",
        "guideline_id",
        "original_phrase",
        "split_segment",
        "b_atom",
        "a_layer",
        "role",
        "basis",
        "confidence",
        "note",
        "复核状态",
        "复核意见",
    ],
    "formulas": [
        "syndrome_id",
        "guideline_id",
        "formula_name",
        "formula_id",
        "match_type",
        "composition_text",
        "composition_status",
        "evidence_level",
        "recommendation_level",
        "note",
        "复核状态",
        "复核意见",
    ],
    "formula_herbs": [
        "formula_id",
        "formula_name",
        "herb_name",
        "position",
        "source_ids",
    ],
}

PATHS: dict[str, str] = {
    "nodes": "data/official/guideline/guideline_syndrome_nodes.csv",
    "sources": "data/official/guideline/guideline_syndrome_sources.csv",
    "disease_syndrome": "data/official/guideline/guideline_disease_syndrome.csv",
    "alias": "data/curated/pending_review/guideline_syndrome_alias.csv",
    "similarity": "data/curated/pending_review/guideline_syndrome_similarity.csv",
    "symptoms": "data/curated/pending_review/guideline_syndrome_symptoms.csv",
    "formulas": "data/curated/pending_review/guideline_syndrome_formulas.csv",
    "formula_herbs": "data/curated/pending_review/guideline_formula_herbs.csv",
}

# 只在首次迁移时生成；已存在则拒绝覆盖，避免冲掉人工维护数据。
MIGRATE_ONCE_KEYS = (
    "nodes",
    "sources",
    "alias",
    "similarity",
    "symptoms",
    "formulas",
    "formula_herbs",
)


def _chain_constants(repo_root: Path) -> dict[str, object]:
    source = (repo_root / "scripts" / "build_guideline_chain.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    wanted = {"SOURCES", "SYNDROMES", "NEW_DISEASES", "DEFERRED", "DISEASES", "DISEASE_MAP"}
    values: dict[str, object] = {}
    for node in tree.body:
        if (
            isinstance(node, ast.Assign)
            and len(node.targets) == 1
            and isinstance(node.targets[0], ast.Name)
        ):
            name = node.targets[0].id
            if name in wanted:
                values[name] = ast.literal_eval(node.value)
        elif (
            isinstance(node, ast.AugAssign)
            and isinstance(node.target, ast.Name)
            and isinstance(node.op, ast.Add)
        ):
            name = node.target.id
            if name in wanted:
                values[name] = list(values.get(name, [])) + list(ast.literal_eval(node.value))
    return values


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def _canonical(name: str) -> str:
    return ALIASES.get(name, name)


def _syndrome_id(name: str) -> str:
    return f"SyndromeG:{_canonical(name)}"


def _join(values) -> str:
    return "|".join(sorted({v for v in values if v}))


def _entries(consts: dict[str, object]) -> list[dict[str, object]]:
    entries: list[dict[str, object]] = []
    for item in consts["SYNDROMES"]:
        entries.append(
            {
                "guideline_id": item["gid"],
                "original_name": item["name"],
                "tcm": item["tcm"],
                "primary": item["primary"],
                "secondary": item["secondary"],
                "tongue": item["tongue"],
                "note": item.get("note", ""),
            }
        )
    for disease in consts["NEW_DISEASES"]:
        for name, _layer, _targets, note in disease["syndromes"]:
            entries.append(
                {
                    "guideline_id": disease["gid"],
                    "original_name": name,
                    "tcm": disease["tcm"],
                    "primary": [],
                    "secondary": [],
                    "tongue": [],
                    "note": note or "证型覆盖评估，症状未抽取",
                }
            )
    for row in consts["DEFERRED"]:
        entries.append(
            {
                "guideline_id": row["guideline_id"],
                "original_name": row["syndrome_guideline"],
                "tcm": row["tcm_disease"],
                "primary": [],
                "secondary": [],
                "tongue": [],
                "note": row.get("note", ""),
            }
        )
    return entries


def _build_nodes(entries: list[dict[str, object]], meta: dict[str, dict[str, str]]) -> list[dict[str, str]]:
    grouped: dict[str, list[dict[str, object]]] = defaultdict(list)
    for entry in entries:
        grouped[_canonical(entry["original_name"])].append(entry)

    nodes: list[dict[str, str]] = []
    for canonical, items in sorted(grouped.items()):
        aliases = sorted(
            {item["original_name"] for item in items if item["original_name"] != canonical}
        )
        source_ids = sorted({item["guideline_id"] for item in items})
        source_types = sorted(
            {
                SOURCE_TYPE_MAP.get(meta[gid]["source_type"], "guideline")
                for gid in source_ids
            }
        )
        scopes = sorted(
            {part.strip() for item in items for part in item["tcm"].split("/") if part.strip()}
        )
        nodes.append(
            {
                "syndrome_id": f"SyndromeG:{canonical}",
                "name": canonical,
                "aliases": "；".join(aliases),
                "source_types": "|".join(source_types),
                "source_ids": "|".join(source_ids),
                "scope_classes": "|".join(scopes),
            }
        )
    return nodes


def _build_sources(entries: list[dict[str, object]]) -> list[dict[str, str]]:
    rows = [
        {
            "syndrome_id": _syndrome_id(entry["original_name"]),
            "guideline_id": entry["guideline_id"],
            "original_name": entry["original_name"],
            "primary_text": "；".join(entry["primary"]),
            "secondary_text": "；".join(entry["secondary"]),
            "tongue_text": "；".join(entry["tongue"]),
            "note": entry["note"],
        }
        for entry in entries
    ]
    return sorted(rows, key=lambda row: (row["syndrome_id"], row["guideline_id"], row["original_name"]))


def _build_disease_syndrome(
    repo_root: Path,
    consts: dict[str, object],
) -> list[dict[str, str]]:
    path = repo_root / "data/official/guideline/guideline_disease_syndrome.csv"
    existing = _read_csv(path)
    if existing and "sofda_syndrome_id" not in existing[0]:
        return [
            {field: row.get(field, "") for field in TABLE_FIELDS["disease_syndrome"]}
            for row in existing
        ]

    disease_nodes = _read_csv(repo_root / "data/official/guideline/guideline_disease_nodes.csv")
    name_to_id = {row["name"]: row["disease_id"] for row in disease_nodes}
    name_to_id.update(DISEASE_NAME_ALIASES)

    raw: list[dict[str, str]] = []
    for row in existing:
        raw.append(
            {
                "disease_id": name_to_id[row["western_disease"]],
                "western_disease": row["western_disease"],
                "tcm_disease": row["tcm_disease"],
                "syndrome_id": _syndrome_id(row["syndrome_guideline"]),
                "guideline_id": row["guideline_id"],
                "source_text": "",
                "note": row.get("note", ""),
            }
        )
    for item in consts["SYNDROMES"]:
        if item["layer"] != "DROP":
            continue
        raw.append(
            {
                "disease_id": name_to_id[item["western"]],
                "western_disease": item["western"],
                "tcm_disease": item["tcm"],
                "syndrome_id": _syndrome_id(item["name"]),
                "guideline_id": item["gid"],
                "source_text": "",
                "note": item.get("note", ""),
            }
        )
    for row in consts["DEFERRED"]:
        raw.append(
            {
                "disease_id": name_to_id[row["western_disease"]],
                "western_disease": row["western_disease"],
                "tcm_disease": row["tcm_disease"],
                "syndrome_id": _syndrome_id(row["syndrome_guideline"]),
                "guideline_id": row["guideline_id"],
                "source_text": "",
                "note": row.get("note", ""),
            }
        )

    merged: dict[tuple[str, str], dict[str, str]] = {}
    for row in raw:
        key = (row["disease_id"], row["syndrome_id"])
        if key not in merged:
            merged[key] = dict(row)
            continue
        current = merged[key]
        current["guideline_id"] = _join(
            current["guideline_id"].split("|") + [row["guideline_id"]]
        )
        if row["note"] and row["note"] not in current["note"]:
            current["note"] = "；".join(filter(None, [current["note"], row["note"]]))
    return sorted(merged.values(), key=lambda row: (row["disease_id"], row["syndrome_id"]))


def _build_alias(entries: list[dict[str, object]]) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for original, canonical in ALIASES.items():
        guideline_ids = sorted(
            {entry["guideline_id"] for entry in entries if entry["original_name"] == original}
        )
        for guideline_id in guideline_ids:
            rows.append(
                {
                    "guideline_id": guideline_id,
                    "original_name": original,
                    "canonical_name": canonical,
                    "note": "括号变体归并",
                    "复核状态": "pending_review",
                    "复核意见": "",
                }
            )
    return rows


def build_tables(repo_root: Path) -> dict[str, list[dict[str, str]]]:
    repo_root = Path(repo_root)
    consts = _chain_constants(repo_root)
    meta = {row["guideline_id"]: row for row in consts["SOURCES"]}
    entries = _entries(consts)

    tables: dict[str, list[dict[str, str]]] = {
        "nodes": _build_nodes(entries, meta),
        "sources": _build_sources(entries),
        "disease_syndrome": _build_disease_syndrome(repo_root, consts),
        "alias": _build_alias(entries),
        "similarity": [],
        "symptoms": [],
        "formulas": [],
        "formula_herbs": [],
    }
    return tables


def _disease_syndrome_is_v1(path: Path) -> bool:
    if not path.exists():
        return False
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        header = f.readline()
    return "sofda_syndrome_id" in header


def write_tables(
    repo_root: Path,
    tables: dict[str, list[dict[str, str]]],
    force: bool = False,
) -> None:
    repo_root = Path(repo_root)
    for key in MIGRATE_ONCE_KEYS:
        path = repo_root / PATHS[key]
        if path.exists() and path.stat().st_size > 0 and not force:
            raise SystemExit(f"{PATHS[key]} 已存在，避免覆盖人工维护数据")
    if not _disease_syndrome_is_v1(repo_root / PATHS["disease_syndrome"]) and not force:
        raise SystemExit(f"{PATHS['disease_syndrome']} 已是 v2 格式，避免重复迁移")

    for key, fields in TABLE_FIELDS.items():
        path = repo_root / PATHS[key]
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
            writer.writeheader()
            for row in tables[key]:
                writer.writerow({field: row.get(field, "") for field in fields})


def main() -> int:
    repo_root = Path(__file__).resolve().parents[1]
    tables = build_tables(repo_root)
    write_tables(repo_root, tables)
    print(f"nodes: {len(tables['nodes'])} sources: {len(tables['sources'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
