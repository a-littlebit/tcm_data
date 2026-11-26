# 中医脾胃知识图谱离线构建与导入 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 从现有 `data/` 源表生成一份可重复的最小知识图谱包（`build/kg/`），并提供清库导入 Neo4j 的脚本与验收测试。

**Architecture:** `scripts/kg_common.py` 提供路径、CSV、哈希和目录替换；`scripts/kg_build.py` 负责节点/边构建、校验、manifest 与落盘；`scripts/kg_import_neo4j.py` 只负责读取构建产物并导入 Neo4j。构建阶段不依赖数据库。

**Tech Stack:** Python 3.13、uv、标准库 `csv/json/pathlib/subprocess`、`neo4j` 驱动、pytest。

**Spec:** `docs/superpowers/specs/2026-11-27-kg-offline-pipeline-design.md`

## Global Constraints

- Python `>=3.13`，统一用 `uv run` 执行。
- 构建只读 `data/`，不写 `data/`；产物只写 `build/kg/`。
- 图谱不存 `review_status`；任何 CSV 表头不得出现该字段。
- 当前基线：2046 节点、5250 边。
- 节点基线：A 14、B 781、Disease 19、GuidelineSyndrome 75、Syndrome 99、Formula 338、Herb 579、ContraindicationRule 141。
- 边基线：`PROJECTS_TO` 81、`HAS_SYMPTOM` 1327、`HAS_MANIFESTATION` 43、`HAS_SYNDROME` 75、`SAME_AS` 17、`APPROX_OF` 57、`TCM_NAME_OF` 19、`RECOMMENDS` 369、`CONTAINS` 3262。
- 方剂组成只收 `ingredient_type=herb`；5 个化学辅料和 7 条组成边不入图。
- CSV 统一 UTF-8 BOM、逗号分隔、空字符串表示空值、列表用 `；` 分隔、行按主键排序。
- Neo4j 连接：`localhost:7687`，`NEO4J_PASSWORD` 必填；只有显式 `--wipe` 才清库；密码不打印。
- 仓库里已有未提交的数据迁移与标注改动。每个任务只提交本任务文件，禁止 `git add -A`，用 `git commit -- <paths>`。
- 不改 `data/curated/` 内容；本计划只读取。

## Review Focus

1. **Windows 目录替换**：`build/kg` 已存在时，重命名失败会留下半成品；`replace_dir` 必须先备份旧目录、失败可回退。测试在 Task 1。
2. **CSV 编码与分隔符**：UTF-8 BOM、`；` 列表、空字符串会在 Excel 与 Neo4j 之间造成脏值。测试在 Task 1 和 Task 3。
3. **复检后的计数漂移**：核心集合（99/14/19）必须硬失败，普通计数变化只告警。测试在 Task 4。
4. **Neo4j 认证失败**：连接或密码失败时绝不能清库。测试在 Task 5。
5. **化学辅料与引用完整性**：过滤 `ingredient_type=herb` 后，`CONTAINS` 不能指向不存在的 `Herb`。测试在 Task 3。

---

## File Structure

| 文件 | 职责 |
|---|---|
| `scripts/kg_common.py` | 常量、CSV 读写、`；` 拆分、SHA256、git 信息、目录替换 |
| `scripts/kg_build.py` | `load_sources`、`build_nodes`、`build_edges`、`validate`、`write_build`、`build`、`main` |
| `scripts/kg_import_neo4j.py` | 读构建产物、清库、约束、批量导入、回读校验、CLI |
| `tests/conftest.py` | 把 `scripts/` 加入 `sys.path` |
| `tests/test_kg_common.py` | 公共工具单元测试 |
| `tests/test_kg_build.py` | 节点/边/校验/落盘/确定性测试 |
| `tests/test_kg_import.py` | 导入单元测试 + 可选 Neo4j 集成测试 |
| `pyproject.toml`、`uv.lock` | 增加 `neo4j`、`pytest` |
| `.gitignore` | 保留 `build/kg/**` |
| `build/kg/**` | 构建产物，Task 6 提交 |

---

### Task 1: 公共工具与依赖

**Files:**
- Create: `scripts/kg_common.py`
- Create: `tests/conftest.py`
- Create: `tests/test_kg_common.py`
- Modify: `pyproject.toml`、`uv.lock`、`.gitignore`

**Interfaces:**
- Produces:
  ```python
  ROOT: Path
  DATA_DIR: Path
  BUILD_DIR: Path

  class BuildError(Exception): ...

  def read_csv(relative_path: str) -> list[dict[str, str]]: ...
  def write_csv(path: Path, rows: list[dict[str, object]], fieldnames: list[str]) -> None: ...
  def sha256_file(path: Path) -> str: ...
  def split_list(value: str) -> list[str]: ...
  def git_commit() -> str: ...
  def git_dirty() -> bool: ...
  def replace_dir(tmp_dir: Path, target_dir: Path) -> None: ...
  ```

- [ ] **Step 1: 写失败测试**

```python
# tests/test_kg_common.py
import csv
from pathlib import Path

from kg_common import replace_dir, sha256_file, split_list, write_csv


def test_split_list_handles_both_semicolons():
    assert split_list("a；b; c；") == ["a", "b", "c"]


def test_write_csv_uses_utf8_bom_and_empty_string(tmp_path):
    path = tmp_path / "x.csv"
    write_csv(path, [{"id": "1", "name": "胃脘胀痛", "note": ""}], ["id", "name", "note"])
    assert path.read_bytes().startswith(b"\xef\xbb\xbf")
    rows = list(csv.DictReader(path.open(encoding="utf-8-sig", newline="")))
    assert rows == [{"id": "1", "name": "胃脘胀痛", "note": ""}]


def test_sha256_file_returns_64_hex(tmp_path):
    path = tmp_path / "x.txt"
    path.write_text("abc", encoding="utf-8")
    assert len(sha256_file(path)) == 64


def test_replace_dir_swaps_contents_and_removes_backup(tmp_path):
    tmp = tmp_path / "kg.tmp"
    tmp.mkdir()
    (tmp / "new.txt").write_text("new", encoding="utf-8")
    target = tmp_path / "kg"
    target.mkdir()
    (target / "old.txt").write_text("old", encoding="utf-8")

    replace_dir(tmp, target)

    assert (target / "new.txt").read_text(encoding="utf-8") == "new"
    assert not (target / "old.txt").exists()
    assert not (tmp_path / "kg.bak").exists()
```

`tests/conftest.py`：

```python
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
```

- [ ] **Step 2: 运行测试确认失败**

Run: `uv run pytest tests/test_kg_common.py -v`
Expected: FAIL，`ModuleNotFoundError: No module named 'kg_common'`

- [ ] **Step 3: 实现 `scripts/kg_common.py`**

按 Interfaces 实现。约束：

- `ROOT = Path(__file__).resolve().parents[1]`；`DATA_DIR = ROOT / "data"`；`BUILD_DIR = ROOT / "build" / "kg"`。
- `read_csv` 用 `encoding="utf-8-sig"`、`newline=""`。
- `write_csv` 用 `encoding="utf-8-sig"`、`newline=""`、`lineterminator="\n"`。
- `split_list` 同时接受 `；` 和 `;`，去空白、丢空项。
- `git_commit` 执行 `git rev-parse HEAD`，失败返回 `"unknown"`；`git_dirty` 用 `git status --porcelain`。
- `replace_dir`：删除残留 `target.bak` → 把 `target` 改名为 `target.bak` → 把 `tmp` 改名为 `target` → 删除 `target.bak`；任一步异常时把备份改回 `target` 并重新抛出。

- [ ] **Step 4: 运行测试确认通过**

Run: `uv run pytest tests/test_kg_common.py -v`
Expected: PASS，4 passed

- [ ] **Step 5: 增加依赖并调整 `.gitignore`**

```powershell
uv add "neo4j>=4.4,<5"
uv add --dev pytest
```

`.gitignore` 把 `build/` 改为：

```gitignore
build/*
!build/kg/
!build/kg/**
```

验证：

```powershell
uv run python -c "import neo4j; import pytest; print('ok')"
```

Expected: `ok`

- [ ] **Step 6: 提交**

```powershell
git add scripts/kg_common.py tests/conftest.py tests/test_kg_common.py pyproject.toml uv.lock .gitignore
git commit -m "feat: add KG common utilities and dependencies" -- scripts/kg_common.py tests/conftest.py tests/test_kg_common.py pyproject.toml uv.lock .gitignore
```

---

### Task 2: 构建节点

**Files:**
- Create: `scripts/kg_build.py`
- Create: `tests/test_kg_build.py`

**Interfaces:**
- Consumes: `kg_common.read_csv`、`split_list`、`BuildError`
- Produces:
  ```python
  Row = dict[str, object]

  def load_sources() -> dict[str, list[dict[str, str]]]: ...
  def build_nodes(src: dict[str, list[dict[str, str]]]) -> dict[str, list[Row]]: ...
  ```

`load_sources()` 的键与路径：

| 键 | 路径 |
|---|---|
| `subgraph` | `generated/sofda/spleen_stomach_subgraph_v2.csv` |
| `a_layer` | `generated/symptom/a_layer_categories.csv` |
| `atom_index` | `generated/symptom/symptom_atomic_index.csv` |
| `b_to_a` | `generated/symptom/b_to_a_projection.csv` |
| `phrases` | `generated/symptom/symptom_phrases.csv` |
| `draft` | `generated/symptom/symptom_atomic_draft.csv` |
| `annotations` | `curated/pending_review/symptom_unparsed_annotations.csv` |
| `disease_nodes` | `official/guideline/guideline_disease_nodes.csv` |
| `disease_map` | `official/guideline/guideline_disease_map.csv` |
| `disease_syndrome` | `official/guideline/guideline_disease_syndrome.csv` |
| `disease_symptom` | `curated/pending_review/guideline_disease_symptom.csv` |
| `deferred` | `curated/pending_review/guideline_mapping_deferred.csv` |
| `dropped` | `curated/rejected/guideline_mapping_dropped.csv` |
| `formula_nodes` | `generated/formula/nodes_formula.csv` |
| `herb_nodes` | `generated/formula/nodes_herb.csv` |
| `syndrome_formula` | `generated/formula/edges_syndrome_formula.csv` |
| `formula_herb` | `generated/formula/edges_formula_herb.csv` |
| `rules` | `generated/contraindication/herb_contraindication.csv` |
| `herb_alias` | `generated/contraindication/herb_alias.csv` |

`build_nodes` 返回 8 个键：`asymptom`、`bsymptom`、`disease`、`guideline_syndrome`、`syndrome`、`formula`、`herb`、`contraindication_rule`。

- [ ] **Step 1: 写失败测试**

```python
# tests/test_kg_build.py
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
```

- [ ] **Step 2: 运行测试确认失败**

Run: `uv run pytest tests/test_kg_build.py -v`
Expected: FAIL，`ModuleNotFoundError: No module named 'kg_build'`

- [ ] **Step 3: 实现 `load_sources` 与 `build_nodes`**

构建规则：

- A 节点：`id=f"A:{A层核心主症}"`，`category="症状"`。
- B 节点：`draft` 拆出的全部原子，剔除 26 个伪原子，再并入 `annotations` 的全部拟原子；`category` 按名称推导（`脉`→脉象，`舌/苔/镜面`→舌象，否则症状）；`source_layer` 按原子所在证型的 `layer` 汇总，优先级 `main > classical > excluded > unknown`。
- Disease：`guideline_disease_nodes.csv` 的 `disease_id/name/type`。
- GuidelineSyndrome：approved 取 `disease_syndrome` 的 distinct `(guideline_id, syndrome_id)`；deferred 取 `deferred`；ID 为 `GS:{guideline_id}#{syndrome_id}`。
- Syndrome：`subgraph` 的 `Syndrome_ID/证候名称/证候异名/病位证素/病性证素/scope_class/is_core`，`is_core` 转 int。
- Formula：`syndrome_formula` 中 99 证型涉及的 `Formula_ID`，从 `formula_nodes` 过滤。
- Herb：上述方剂的 `formula_herb` 中 `ingredient_type=="herb"` 的药名，从 `herb_nodes` 过滤；`aliases` 取 `herb_alias` 中 `规范名==药名` 的 `原始名`，用 `；` 拼接。
- ContraindicationRule：`rules` 按 `(type, herb_a, herb_b)` 排序，ID `CR001` 起。
- 所有节点列表按 `id` 排序。

- [ ] **Step 4: 运行测试确认通过**

Run: `uv run pytest tests/test_kg_build.py -v`
Expected: PASS，3 passed

- [ ] **Step 5: 提交**

```powershell
git add scripts/kg_build.py tests/test_kg_build.py
git commit -m "feat: build KG nodes" -- scripts/kg_build.py tests/test_kg_build.py
```

---

### Task 3: 构建关系

**Files:**
- Modify: `scripts/kg_build.py`
- Modify: `tests/test_kg_build.py`

**Interfaces:**
- Consumes: `build_nodes` 的 8 类节点
- Produces:
  ```python
  def build_edges(
      src: dict[str, list[dict[str, str]]],
      nodes: dict[str, list[Row]],
  ) -> dict[str, list[Row]]: ...
  ```

返回 9 个键：`projects_to`、`has_symptom`、`has_manifestation`、`has_syndrome`、`same_as`、`approx_of`、`tcm_name_of`、`recommends`、`contains`。

- [ ] **Step 1: 写失败测试**

```python
from kg_build import build_edges, build_nodes, load_sources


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
```

- [ ] **Step 2: 运行测试确认失败**

Run: `uv run pytest tests/test_kg_build.py -v`
Expected: FAIL，`AttributeError: module 'kg_build' has no attribute 'build_edges'`

- [ ] **Step 3: 实现 `build_edges`**

规则：

- `projects_to`：`atom_index` 中 A 非空且非伪原子的 78 条；`annotations` 中 A 非空的 3 个新增原子；唯一键 `from_id`。
- `has_symptom`：`phrases` JOIN `draft` 的已解析短语，排除未解析短语；再加 `annotations` 全部 119 条；唯一键 `(from_id, to_id)`，冲突即 `BuildError`。
- `has_manifestation`：`disease_symptom` 按 `(disease_id, a_layer)` 折叠；`evidence_phrases` 用 `；` 拼接。
- `has_syndrome`：approved 按 `(disease_id, gs_id)` 去重 + deferred 8 条；`western_disease` 经 `guideline_disease_nodes.name` 映射到 `disease_id`。
- `same_as`：`syndrome_guideline == sofda_syndrome` 的 17 条。
- `approx_of`：名称不等的 57 条，带 `mapping_layer/component_role/note`。
- `tcm_name_of`：`disease_map` 19 条。
- `recommends`：99 证型的 369 条。
- `contains`：上述方剂的 `ingredient_type=="herb"` 3262 条。
- 所有边按唯一键排序。

- [ ] **Step 4: 运行测试确认通过**

Run: `uv run pytest tests/test_kg_build.py -v`
Expected: PASS，7 passed

- [ ] **Step 5: 提交**

```powershell
git add scripts/kg_build.py tests/test_kg_build.py
git commit -m "feat: build KG edges" -- scripts/kg_build.py tests/test_kg_build.py
```

---

### Task 4: 校验、manifest 与落盘

**Files:**
- Modify: `scripts/kg_build.py`
- Modify: `tests/test_kg_build.py`

**Interfaces:**
- Produces:
  ```python
  BASELINE: dict[str, int]
  NODE_FILES: dict[str, tuple[str, list[str]]]
  EDGE_FILES: dict[str, tuple[str, list[str]]]

  def validate(
      nodes: dict[str, list[Row]],
      edges: dict[str, list[Row]],
  ) -> dict[str, object]: ...

  def write_build(
      out_dir: Path,
      nodes: dict[str, list[Row]],
      edges: dict[str, list[Row]],
      validation: dict[str, object],
  ) -> dict[str, object]: ...

  def build(out_dir: Path = BUILD_DIR) -> dict[str, object]: ...
  def main(argv: list[str] | None = None) -> int: ...
  ```

`NODE_FILES` 与 `EDGE_FILES` 的文件名、字段顺序必须与 spec 第 5 节一致。`manifest.json` 至少包含：

```json
{
  "generated_at": "ISO8601",
  "source_commit": "sha",
  "git_dirty": true,
  "python_version": "3.13.x",
  "counts": {"nodes": 2046, "edges": 5250, "by_label": {}, "by_type": {}},
  "baseline": {},
  "delta": {},
  "files": [{"path": "nodes_asymptom.csv", "rows": 14, "sha256": "..."}]
}
```

`validation.json` 至少包含 `ok`、`errors`、`warnings`、`counts`、`baseline`、`delta`。

- [ ] **Step 1: 写失败测试**

```python
import copy
import pytest

import kg_build
from kg_build import BUILD_DIR, build, build_edges, build_nodes, load_sources, validate


def _all():
    src = load_sources()
    nodes = build_nodes(src)
    return nodes, build_edges(src, nodes)


def test_validate_passes_and_reports_counts():
    nodes, edges = _all()
    report = validate(nodes, edges)
    assert report["ok"] is True
    assert report["errors"] == []
    assert report["counts"]["nodes"] == 2046
    assert report["counts"]["edges"] == 5250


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
    assert len(names) == 17
    for name in names:
        assert (tmp_path / "a" / name).read_bytes() == (tmp_path / "b" / name).read_bytes()
    assert (tmp_path / "a" / "manifest.json").exists()
    assert (tmp_path / "a" / "validation.json").exists()
    assert first["counts"]["nodes"] == 2046
    assert first["counts"]["edges"] == 5250


def test_no_review_status_in_headers(tmp_path):
    build(tmp_path)
    for path in (tmp_path).glob("*.csv"):
        assert "review_status" not in path.open(encoding="utf-8-sig").readline()
```

- [ ] **Step 2: 运行测试确认失败**

Run: `uv run pytest tests/test_kg_build.py -v`
Expected: FAIL，`ImportError: cannot import name 'validate'`

- [ ] **Step 3: 实现校验与落盘**

- `validate` 跑 spec 第 7.1 的全部硬检查；错误汇总为 `list[str]`，非空抛 `BuildError("；".join(errors))`。
- 计数与 `BASELINE` 不一致只写入 `warnings`。
- `write_build` 先写 `out_dir.parent / (out_dir.name + ".tmp")`，全部文件写完并计算 SHA256 后调用 `replace_dir`。
- `build` 串起 `load_sources → build_nodes → build_edges → validate → write_build`。
- `main` 用 `argparse` 支持 `--out`，默认 `BUILD_DIR`；捕获 `BuildError` 返回 1。
- CSV 字段顺序使用 `NODE_FILES`/`EDGE_FILES`；`is_core`、`position`、`ambiguous_name` 在写入前已是 int。

- [ ] **Step 4: 运行测试确认通过**

Run: `uv run pytest tests/test_kg_build.py -v`
Expected: PASS，12 passed

- [ ] **Step 5: 提交**

```powershell
git add scripts/kg_build.py tests/test_kg_build.py
git commit -m "feat: validate and emit KG package" -- scripts/kg_build.py tests/test_kg_build.py
```

---

### Task 5: Neo4j 导入

**Files:**
- Create: `scripts/kg_import_neo4j.py`
- Create: `tests/test_kg_import.py`

**Interfaces:**
- Produces:
  ```python
  NODE_LABELS: dict[str, str]
  EDGE_ENDPOINTS: dict[str, tuple[str, str]]
  INT_FIELDS: dict[str, set[str]]

  def load_build(build_dir: Path) -> tuple[dict[str, object], dict[str, list[dict[str, str]]], dict[str, list[dict[str, str]]]]: ...
  def cast_rows(rows: list[dict[str, str]], int_fields: set[str]) -> list[dict[str, object]]: ...
  def main(argv: list[str] | None = None) -> int: ...
  ```

`main` 参数：`--build`（默认 `BUILD_DIR`）、`--wipe`、`--dry-run`、`--batch-size`（默认 500）。

- [ ] **Step 1: 写失败测试**

```python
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
    assert manifest["counts"]["nodes"] == 2046
    assert sum(len(v) for v in nodes.values()) == 2046
    assert sum(len(v) for v in edges.values()) == 5250


def test_main_dry_run_needs_no_password(tmp_path, monkeypatch, capsys):
    build(tmp_path)
    monkeypatch.delenv("NEO4J_PASSWORD", raising=False)
    assert main(["--build", str(tmp_path), "--dry-run"]) == 0
    assert "2046" in capsys.readouterr().out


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
```

- [ ] **Step 2: 运行测试确认失败**

Run: `uv run pytest tests/test_kg_import.py -v`
Expected: FAIL，`ModuleNotFoundError: No module named 'kg_import_neo4j'`

- [ ] **Step 3: 实现 `scripts/kg_import_neo4j.py`**

规则：

- `load_build` 先读 `manifest.json`，再按 `NODE_FILES`/`EDGE_FILES` 读 CSV；行数不一致抛 `BuildError`。
- `cast_rows` 把 `INT_FIELDS` 里的字段转 int，空字符串转 `None`。
- 连接前检查 `NEO4J_PASSWORD`；缺失返回 2，不连接。
- 连接失败返回 1，不清库。
- 不带 `--wipe` 且库非空返回 1。
- 清库：`MATCH (n) DETACH DELETE n`。
- 约束：8 类节点各一条 `id` 唯一约束。
- 导入节点：`UNWIND $rows AS row CREATE (n:Label) SET n = row`。
- 导入边：`UNWIND $props AS p MATCH (a:From {id:p.from_id}) MATCH (b:To {id:p.to_id}) CREATE (a)-[r:TYPE]->(b) SET r = p.props`；`props` 不含 `from_id/to_id`。
- 回读每个 label/relationship type 的计数，与 manifest 对比；不一致返回 1。
- 导入过程中不打印密码。

- [ ] **Step 4: 运行单元测试**

Run: `uv run pytest tests/test_kg_import.py -v`
Expected: 4 passed，1 skipped（未设置 `NEO4J_PASSWORD`）

- [ ] **Step 5: 设置密码后跑集成测试**

```powershell
$env:NEO4J_PASSWORD="<本机密码>"
uv run pytest tests/test_kg_import.py -v
```

Expected: 5 passed（会清空 `localhost:7687` 当前数据库）

- [ ] **Step 6: 提交**

```powershell
git add scripts/kg_import_neo4j.py tests/test_kg_import.py
git commit -m "feat: import KG into Neo4j" -- scripts/kg_import_neo4j.py tests/test_kg_import.py
```

---

### Task 6: 生成并提交 `build/kg/`，跑验收查询

**Files:**
- Create: `build/kg/**`（由脚本生成）
- Modify: `.gitignore`（Task 1 已完成则跳过）

**Interfaces:**
- Consumes: `scripts/kg_build.py`、`scripts/kg_import_neo4j.py`

- [ ] **Step 1: 生成构建产物**

Run: `uv run python scripts/kg_build.py`
Expected: 输出 `nodes: 2046 edges: 5250`，`build/kg/` 下 17 个 CSV、`manifest.json`、`validation.json`

- [ ] **Step 2: 检查 `validation.json` 与 `manifest.json`**

Run:

```powershell
uv run python -c "import json; v=json.load(open('build/kg/validation.json',encoding='utf-8')); m=json.load(open('build/kg/manifest.json',encoding='utf-8')); print(v['ok'], len(v['errors']), len(v['warnings']), m['counts']['nodes'], m['counts']['edges'])"
```

Expected: `True 0 0 2046 5250`（warning 数允许大于 0，但当前基线应为 0）

- [ ] **Step 3: 导入 Neo4j**

```powershell
$env:NEO4J_PASSWORD="<本机密码>"
uv run python scripts/kg_import_neo4j.py --wipe
```

Expected: 退出码 0，回读计数 2046 节点、5250 边

- [ ] **Step 4: 跑验收查询**

用 Neo4j Browser 或 `uv run python` 执行：

```cypher
MATCH (n) RETURN count(n);
MATCH ()-[r]->() RETURN count(r);
MATCH (s:Syndrome {name:'脾胃阳虚证'})-[:HAS_SYMPTOM]->(b:BSymptom) RETURN count(b);
MATCH (s:Syndrome {name:'脾胃阳虚证'})-[:RECOMMENDS]->(f:Formula) RETURN count(f);
MATCH (d:Disease {id:'DIS-W-FD'})-[:HAS_SYNDROME]->(g:GuidelineSyndrome)-[:SAME_AS|APPROX_OF]->(s:Syndrome) RETURN count(*);
MATCH (f:Formula {name:'安中片'})-[:CONTAINS]->(h:Herb) RETURN count(h);
```

Expected: `2046, 5250, 10, 37, 6, 7`

- [ ] **Step 5: 提交构建产物**

```powershell
git add build/kg
git commit -m "chore: add generated KG package" -- build/kg
```

- [ ] **Step 6: 最终回归**

```powershell
uv run pytest tests -v
```

Expected: 全部通过；Neo4j 集成测试在未设置密码时跳过

---

## Self-Review

- **Spec coverage:** 数据边界（Task 2/3）、schema（Task 2/3/4）、构建与校验（Task 4）、Neo4j 导入（Task 5）、验收（Task 6）、复检补丁（Task 4 的 warning 机制）均有对应任务。
- **Step scan:** 每个任务都有失败测试、实现、通过测试、提交四段；没有 TBD 或“适当处理”。
- **Type consistency:** `Row`、`Nodes/Edges` 的键名、`NODE_FILES/EDGE_FILES`、`BASELINE` 在 Task 2–5 中保持一致；边字段名与 spec 第 5.2 节一致。
- **Review Focus:** 5 条风险分别落在 Task 1（Windows 替换、BOM）、Task 3（化学辅料引用）、Task 4（计数漂移）、Task 5（认证失败不清库）。
- **Proportion:** 计划只给签名、规则和测试断言，不写实现函数体。

## Execution Handoff

计划已保存。请复核；确认后选择执行方式：

- **Subagent-driven**：每个任务由新的子代理实现，再由独立审查者检查，最后整分支审查。最稳，但每个任务消耗独立上下文。
- **Native**：我在当前会话按任务顺序实现，最后做一次整分支审查。最快，成本最低。

针对这份计划，我推荐 **Native**：任务之间接口依赖较强（`kg_common → kg_build → kg_import_neo4j`），任务数不多，而且构建结果有精确计数和 Neo4j 回读校验，出错会立即暴露。
