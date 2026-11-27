from __future__ import annotations

import csv
from pathlib import Path

from migrate_guideline_v2 import PATHS, TABLE_FIELDS

RELATIONS = {"同义", "高度近义", "部分近似", "不同"}
ROLES = {"主症", "次症", "舌脉"}
MATCH_TYPES = {"exact", "alias", "new"}
COMPOSITION_STATUS = {"complete", "partial", "missing"}


def _read(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        return list(reader.fieldnames or []), list(reader)


def check_tables(tables: dict[str, list[dict[str, str]]]) -> list[str]:
    errors: list[str] = []

    for key, fields in TABLE_FIELDS.items():
        rows = tables.get(key)
        if rows is None:
            errors.append(f"缺少表: {key}")
            continue
        for row in rows:
            missing = [field for field in fields if field not in row]
            if missing:
                errors.append(f"{key} 缺少字段: {missing}")
                break

    nodes = tables.get("nodes", [])
    node_ids = {row["syndrome_id"] for row in nodes}
    node_names = {row["name"] for row in nodes}
    if len(node_ids) != len(nodes):
        errors.append("nodes 的 syndrome_id 重复")
    if len(node_names) != len(nodes):
        errors.append("nodes 的 name 重复")
    for row in nodes:
        if not row["syndrome_id"].startswith("SyndromeG:"):
            errors.append(f"nodes ID 前缀错误: {row['syndrome_id']}")

    for row in tables.get("sources", []):
        if row["syndrome_id"] not in node_ids:
            errors.append(f"sources 引用不存在的证型: {row['syndrome_id']}")
    for row in tables.get("disease_syndrome", []):
        if row["syndrome_id"] not in node_ids:
            errors.append(f"disease_syndrome 引用不存在的证型: {row['syndrome_id']}")
    for row in tables.get("alias", []):
        if row["canonical_name"] not in node_names:
            errors.append(f"alias 规范名不存在: {row['canonical_name']}")

    for row in tables.get("similarity", []):
        if row["relation"] not in RELATIONS:
            errors.append(f"similarity 关系非法: {row['relation']}")
        if not row["sofda_syndrome_id"]:
            errors.append("similarity 缺少 SoFDA 证型 ID")

    for row in tables.get("symptoms", []):
        if row["role"] not in ROLES:
            errors.append(f"symptoms 角色非法: {row['role']}")
        if not row["b_atom"]:
            errors.append("symptoms 缺少 B 原子")

    formulas = tables.get("formulas", [])
    formula_ids = {row["formula_id"] for row in formulas if row["formula_id"]}
    formula_names = {row["formula_name"] for row in formulas}
    for row in formulas:
        if row["match_type"] not in MATCH_TYPES:
            errors.append(f"formulas 匹配类型非法: {row['match_type']}")
        if row["composition_status"] not in COMPOSITION_STATUS:
            errors.append(f"formulas 组成状态非法: {row['composition_status']}")

    for row in tables.get("formula_herbs", []):
        if row["formula_id"] not in formula_ids and row["formula_name"] not in formula_names:
            errors.append(
                f"formula_herbs 引用不存在的方剂: {row['formula_id'] or row['formula_name']}"
            )

    return errors


def check(repo_root: Path) -> list[str]:
    repo_root = Path(repo_root)
    tables: dict[str, list[dict[str, str]]] = {}
    errors: list[str] = []
    for key, fields in TABLE_FIELDS.items():
        path = repo_root / PATHS[key]
        if not path.exists():
            errors.append(f"缺少文件: {PATHS[key]}")
            continue
        header, rows = _read(path)
        if header != fields:
            errors.append(f"{PATHS[key]} 表头不一致: {header}")
        tables[key] = rows
    if errors:
        return errors

    errors.extend(check_tables(tables))

    subgraph = repo_root / "data/generated/sofda/spleen_stomach_subgraph_v2.csv"
    if subgraph.exists():
        _, syndromes = _read(subgraph)
        sofda_ids = {row["Syndrome_ID"] for row in syndromes}
        for row in tables.get("similarity", []):
            if row["sofda_syndrome_id"] not in sofda_ids:
                errors.append(
                    f"similarity 引用不存在的 SoFDA 证型: {row['sofda_syndrome_id']}"
                )

    additions_path = repo_root / "data/curated/pending_review/guideline_symptom_atom_additions.csv"
    if not additions_path.exists():
        errors.append("缺少文件: guideline_symptom_atom_additions.csv")
    else:
        header, additions = _read(additions_path)
        expected = ["atom", "normalized_from", "category", "a_layer", "source_ids",
                    "basis", "复核状态", "复核意见"]
        if header != expected:
            errors.append(f"guideline_symptom_atom_additions.csv 表头不一致: {header}")
        atoms = [row["atom"] for row in additions]
        if len(atoms) != len(set(atoms)):
            errors.append("新增原子 atom 重复")
        for row in additions:
            if row["category"] not in {"症状", "舌象", "脉象"}:
                errors.append(f"新增原子类别非法: {row['atom']} {row['category']}")
            if not row["source_ids"]:
                errors.append(f"新增原子缺少来源: {row['atom']}")
        used = {row["b_atom"] for row in tables.get("symptoms", [])}
        for row in additions:
            if row["atom"] not in used:
                errors.append(f"新增原子没有症状边: {row['atom']}")
    return errors


def main() -> int:
    errors = check(Path(__file__).resolve().parents[1])
    if errors:
        print("\n".join(errors))
        return 1
    print("ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
