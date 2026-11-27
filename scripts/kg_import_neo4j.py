from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from pathlib import Path

from kg_build import EDGE_ENDPOINTS, EDGE_FILES, NODE_FILES
from kg_common import BUILD_DIR, BuildError

NODE_LABELS = {
    "asymptom": "ASymptom",
    "bsymptom": "BSymptom",
    "disease": "Disease",
    "guideline_syndrome": "GuidelineSyndrome",
    "syndrome": "Syndrome",
    "formula": "Formula",
    "herb": "Herb",
    "contraindication_rule": "ContraindicationRule",
}

EDGE_TYPES = {
    "projects_to": "PROJECTS_TO",
    "has_symptom": "HAS_SYMPTOM",
    "has_manifestation": "HAS_MANIFESTATION",
    "has_syndrome": "HAS_SYNDROME",
    "same_as": "SAME_AS",
    "approx_of": "APPROX_OF",
    "tcm_name_of": "TCM_NAME_OF",
    "recommends": "RECOMMENDS",
    "contains": "CONTAINS",
    "has_herb": "HAS_HERB",
}

INT_FIELDS = {
    "syndrome": {"is_core"},
    "recommends": {"ambiguous_name"},
    "contains": {"position"},
}


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def load_build(
    build_dir: Path,
) -> tuple[dict[str, object], dict[str, list[dict[str, str]]], dict[str, list[dict[str, str]]]]:
    build_dir = Path(build_dir)
    manifest = json.loads((build_dir / "manifest.json").read_text(encoding="utf-8"))

    nodes: dict[str, list[dict[str, str]]] = {}
    for key, (filename, _) in NODE_FILES.items():
        rows = _read_csv(build_dir / filename)
        expected = manifest["counts"].get(key)
        if expected is None or len(rows) != expected:
            raise BuildError(f"节点行数与 manifest 不一致: {filename}")
        nodes[key] = rows

    edges: dict[str, list[dict[str, str]]] = {}
    for key, (filename, _) in EDGE_FILES.items():
        rows = _read_csv(build_dir / filename)
        expected = manifest["counts"].get(key)
        if expected is None or len(rows) != expected:
            raise BuildError(f"边行数与 manifest 不一致: {filename}")
        edges[key] = rows

    return manifest, nodes, edges


def cast_rows(
    rows: list[dict[str, str]],
    int_fields: set[str],
) -> list[dict[str, object]]:
    result: list[dict[str, object]] = []
    for row in rows:
        item: dict[str, object] = {}
        for key, value in row.items():
            if value == "":
                item[key] = None
            elif key in int_fields:
                item[key] = int(value)
            else:
                item[key] = value
        result.append(item)
    return result


def _chunks(rows: list[dict[str, object]], size: int):
    for index in range(0, len(rows), size):
        yield rows[index : index + size]


def connect():
    password = os.environ.get("NEO4J_PASSWORD")
    if not password:
        raise BuildError("NEO4J_PASSWORD 未设置")
    uri = os.environ.get("NEO4J_URI", "bolt://localhost:7687")
    user = os.environ.get("NEO4J_USER", "neo4j")
    database = os.environ.get("NEO4J_DATABASE") or None

    from neo4j import GraphDatabase

    driver = GraphDatabase.driver(uri, auth=(user, password))
    driver.verify_connectivity()
    return driver, database


def create_constraints(session) -> None:
    try:
        existing = {row["name"] for row in session.run("CALL db.constraints() YIELD name").data()}
    except Exception:
        existing = {row["name"] for row in session.run("SHOW CONSTRAINTS YIELD name").data()}

    for key, label in NODE_LABELS.items():
        name = f"kg_{key}_id"
        if name in existing:
            continue
        try:
            session.run(
                f"CREATE CONSTRAINT {name} ON (n:{label}) ASSERT n.id IS UNIQUE"
            ).consume()
        except Exception:
            session.run(
                f"CREATE CONSTRAINT {name} IF NOT EXISTS "
                f"FOR (n:{label}) REQUIRE n.id IS UNIQUE"
            ).consume()


def import_nodes(session, nodes: dict[str, list[dict[str, str]]], batch_size: int) -> None:
    for key, rows in nodes.items():
        label = NODE_LABELS[key]
        props = cast_rows(rows, INT_FIELDS.get(key, set()))
        for chunk in _chunks(props, batch_size):
            session.run(
                f"UNWIND $rows AS row CREATE (n:{label}) SET n = row",
                rows=chunk,
            ).consume()


def import_edges(session, edges: dict[str, list[dict[str, str]]], batch_size: int) -> None:
    for key, rows in edges.items():
        from_key, to_key = EDGE_ENDPOINTS[key]
        from_label = NODE_LABELS[from_key]
        to_label = NODE_LABELS[to_key]
        rel_type = EDGE_TYPES[key]
        props = cast_rows(rows, INT_FIELDS.get(key, set()))

        payload: list[dict[str, object]] = []
        for row in props:
            item = dict(row)
            from_id = item.pop("from_id")
            to_id = item.pop("to_id")
            payload.append({"from_id": from_id, "to_id": to_id, "props": item})

        for chunk in _chunks(payload, batch_size):
            session.run(
                f"UNWIND $rows AS row "
                f"MATCH (a:{from_label} {{id: row.from_id}}) "
                f"MATCH (b:{to_label} {{id: row.to_id}}) "
                f"CREATE (a)-[r:{rel_type}]->(b) SET r = row.props",
                rows=chunk,
            ).consume()


def verify(session, manifest: dict[str, object]) -> list[str]:
    errors: list[str] = []
    for key, label in NODE_LABELS.items():
        record = session.run(f"MATCH (n:{label}) RETURN count(n) AS c").single()
        actual = record["c"] if record else 0
        expected = manifest["counts"][key]
        if actual != expected:
            errors.append(f"{label}: 实际 {actual}，期望 {expected}")
    for key, rel_type in EDGE_TYPES.items():
        record = session.run(f"MATCH ()-[r:{rel_type}]->() RETURN count(r) AS c").single()
        actual = record["c"] if record else 0
        expected = manifest["counts"][key]
        if actual != expected:
            errors.append(f"{rel_type}: 实际 {actual}，期望 {expected}")
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="把 build/kg 导入 Neo4j")
    parser.add_argument("--build", default=str(BUILD_DIR))
    parser.add_argument("--wipe", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--batch-size", type=int, default=500)
    args = parser.parse_args(argv)

    try:
        manifest, nodes, edges = load_build(Path(args.build))
    except Exception as exc:
        print(f"load failed: {exc}", file=sys.stderr)
        return 1

    if args.dry_run:
        print(f"nodes: {manifest['counts']['nodes']} edges: {manifest['counts']['edges']}")
        return 0

    if not os.environ.get("NEO4J_PASSWORD"):
        print("NEO4J_PASSWORD 未设置", file=sys.stderr)
        return 2

    try:
        driver, database = connect()
    except Exception as exc:
        print(f"connect failed: {exc}", file=sys.stderr)
        return 1

    try:
        session_kwargs = {"database": database} if database else {}
        with driver.session(**session_kwargs) as session:
            record = session.run("MATCH (n) RETURN count(n) AS c").single()
            existing = record["c"] if record else 0
            if existing and not args.wipe:
                print(f"数据库非空({existing})，未指定 --wipe", file=sys.stderr)
                return 1
            if args.wipe:
                session.run("MATCH (n) DETACH DELETE n").consume()

            create_constraints(session)
            import_nodes(session, nodes, args.batch_size)
            import_edges(session, edges, args.batch_size)

            errors = verify(session, manifest)
            if errors:
                print("；".join(errors), file=sys.stderr)
                return 1
    except Exception as exc:
        print(f"import failed: {exc}", file=sys.stderr)
        return 1
    finally:
        driver.close()

    print(f"imported nodes: {manifest['counts']['nodes']} edges: {manifest['counts']['edges']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
