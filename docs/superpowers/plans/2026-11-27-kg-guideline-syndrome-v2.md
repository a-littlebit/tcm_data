# 指南证型 v2 入图重构实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 把指南证型从 `GuidelineSyndrome` 中间层改为带来源标记的一等 `Syndrome` 节点，重建同义关系、症状标注与方剂推荐，使辨病/辨证链路以指南为准。

**Architecture:** 先做数据结构与构建脚本，用现有 6 个指南的 39 个证型跑通；再回原文补摘后 9 个病种的症状与方剂；最后完成相似度、症状、方剂标注并全量重建导入。图谱仍由 `scripts/kg_build.py` 离线生成 CSV，`scripts/kg_import_neo4j.py` 导入 Neo4j，复核状态只留在 `data/curated/`。

**Tech Stack:** Python 3.13、pytest、uv、Neo4j 4.2（驱动 `neo4j>=4.4,<5`）、CSV 最小数据文件。

**Spec:** `docs/superpowers/specs/2026-11-27-kg-guideline-syndrome-v2-design.md`

## Global Constraints

- 指南证型 ID 统一为 `SyndromeG:<规范名>`；新建方剂 ID 统一为 `FormulaG:<方名>`；药味沿用 `H:<药名>`。
- 指南证型按规范名全局去重；只允许人工异名表合并明确同义的括号变体（`脾胃虚寒（弱）证`→`脾胃虚寒证`、`脾胃虚弱（寒）证`→`脾胃虚弱证`、`脾胃虚弱证（脾胃虚寒证）`→`脾胃虚弱证`）。
- `APPROX_OF` 只允许指南 Syndrome→SoFDA Syndrome，`relation` 只能是 `同义` 或 `高度近义`。
- `同义`/`高度近义` 之外的相似度标注只留档，不建边。
- 指南方剂组成中的新药味一律新增 Herb 节点，不丢弃；新增后按新 Herb 集合重算禁忌规则。
- 构建产物按主键排序，同一输入重跑字节一致。
- 图谱与产物中不得出现 `GuidelineSyndrome` 节点、`SAME_AS` 边、`review_status` 字段。
- Neo4j 4.2 使用 `neo4j>=4.4,<5` 驱动，`NEO4J_DATABASE` 未设置时不传 database 参数。
- 每个任务只提交本任务相关文件。

## Review Focus

- 同名证型跨多个指南合并后，`source_ids` 顺序必须稳定，否则每次构建产物字节不一致。
- 指南证型可能没有任何方剂（如 GERD 全部 5 个证型原方剂为空），校验不能强制指南证型必须有方剂边。
- 方名相同不等于同方（不同指南同名方剂组成可能不同），`match_type=exact` 只能接受方名精确相等，不能做模糊匹配。
- `composition_status=missing` 的方剂若出现 `CONTAINS` 边，必须构建失败。
- 新增药味会让此前丢弃的禁忌规则恢复，基线在人工确认规则数后才固化，不能自动跳过确认。
- 相似度标注引用不存在的 SoFDA 证型 ID 时，构建必须失败而不是静默丢边。
- 指南证型症状边指向未复检的新 B 原子时，必须能通过 `symptom_unparsed_annotations.csv` 的伪原子校验。

---

## 阶段一：结构与脚本

### Task 1: v2 输入表初始化与校验脚本

**Files:**
- Create: `scripts/migrate_guideline_v2.py`
- Create: `scripts/check_guideline_v2_tables.py`
- Create: `tests/test_guideline_v2_tables.py`
- Create: `data/official/guideline/guideline_syndrome_nodes.csv`
- Create: `data/official/guideline/guideline_syndrome_sources.csv`
- Create: `data/curated/pending_review/guideline_syndrome_alias.csv`
- Create: `data/curated/pending_review/guideline_syndrome_similarity.csv`
- Create: `data/curated/pending_review/guideline_syndrome_symptoms.csv`
- Create: `data/curated/pending_review/guideline_syndrome_formulas.csv`
- Create: `data/curated/pending_review/guideline_formula_herbs.csv`
- Modify: `data/official/guideline/guideline_disease_syndrome.csv`
- Delete: `data/curated/pending_review/guideline_mapping_deferred.csv`
- Delete: `data/curated/rejected/guideline_mapping_dropped.csv`

**Interfaces:**
- Produces:
  - `guideline_syndrome_nodes.csv` 字段：`syndrome_id, name, aliases, source_types, source_ids, scope_classes`
  - `guideline_syndrome_sources.csv` 字段：`syndrome_id, guideline_id, original_name, primary_text, secondary_text, tongue_text, note`
  - `guideline_disease_syndrome.csv` 字段：`disease_id, western_disease, tcm_disease, syndrome_id, guideline_id, source_text, note`
  - `guideline_syndrome_alias.csv` 字段：`guideline_id, original_name, canonical_name, note, 复核状态, 复核意见`
  - `guideline_syndrome_similarity.csv` 字段：`syndrome_id, sofda_syndrome_id, sofda_syndrome_name, relation, confidence, basis, note, 复核状态, 复核意见`
  - `guideline_syndrome_symptoms.csv` 字段：`syndrome_id, guideline_id, original_phrase, split_segment, b_atom, a_layer, role, basis, confidence, note, 复核状态, 复核意见`
  - `guideline_syndrome_formulas.csv` 字段：`syndrome_id, guideline_id, formula_name, formula_id, match_type, composition_text, composition_status, evidence_level, recommendation_level, note, 复核状态, 复核意见`
  - `guideline_formula_herbs.csv` 字段：`formula_id, formula_name, herb_name, position, source_ids`
  - `migrate_guideline_v2.py` 暴露 `build_tables(repo_root: Path) -> dict[str, list[dict[str, str]]]` 和 `write_tables(repo_root: Path, tables: dict[str, list[dict[str, str]]]) -> None`
  - `check_guideline_v2_tables.py` 暴露纯函数 `check_tables(tables: dict[str, list[dict[str, str]]]) -> list[str]` 和读盘入口 `check(repo_root: Path) -> list[str]`，返回错误信息列表，空列表表示通过。

- [ ] **Step 1: 写失败测试**

```python
# tests/test_guideline_v2_tables.py
from pathlib import Path

from check_guideline_v2_tables import check_tables
from migrate_guideline_v2 import build_tables

REPO = Path(__file__).resolve().parents[1]


def test_tables_have_expected_shapes():
    tables = build_tables(REPO)
    assert len(tables["nodes"]) == 48
    assert len(tables["sources"]) == 83
    assert len(tables["disease_syndrome"]) > 0
    assert {(r["original_name"], r["canonical_name"]) for r in tables["alias"]} == {
        ("脾胃虚寒（弱）证", "脾胃虚寒证"),
        ("脾胃虚弱（寒）证", "脾胃虚弱证"),
        ("脾胃虚弱证（脾胃虚寒证）", "脾胃虚弱证"),
    }


def test_node_ids_follow_prefix_and_names_unique():
    tables = build_tables(REPO)
    ids = [r["syndrome_id"] for r in tables["nodes"]]
    names = [r["name"] for r in tables["nodes"]]
    assert all(i.startswith("SyndromeG:") for i in ids)
    assert len(ids) == len(set(ids))
    assert len(names) == len(set(names))


def test_check_reports_no_errors_on_fresh_tables():
    assert check_tables(build_tables(REPO)) == []
```

- [ ] **Step 2: 运行测试确认失败**

Run: `uv run pytest tests/test_guideline_v2_tables.py -v`
Expected: FAIL，`ModuleNotFoundError: No module named 'migrate_guideline_v2'`

- [ ] **Step 3: 实现迁移脚本**

`scripts/migrate_guideline_v2.py` 用 `ast.parse` 读取 `scripts/build_guideline_chain.py` 的 `SOURCES`、`SYNDROMES`、`NEW_DISEASES`、`DEFERRED`、`DISEASE_SYNDROME` 常量，并读取现有 `official/guideline/guideline_disease_syndrome.csv` 补齐后 9 个病种的病名与证型编号对应关系。

固定规则：

1. `ALIASES` 为 Step 1 中的三条归并（写成模块常量）。
2. 每条（指南，证型）生成一行 `sources`；`original_name` 为原文证型名，`syndrome_id` 按 `ALIASES` 归并后的规范名生成 `SyndromeG:<规范名>`。
3. 正常证型名（不在 `ALIASES` 里）的规范名就是原文名。
4. `nodes` 按规范名去重，字段聚合：
   - `aliases`：同一规范名下所有不同的 `original_name`，排除规范名本身，`；` 连接并排序。
   - `source_ids`：所有来源指南 ID，`|` 连接并排序。
   - `source_types`：来源类型映射（`国际组织标准`/`国家标准`→`standard`，`专家共识`→`consensus`，`诊疗指南`/`指南释义`→`guideline`），`|` 连接并排序去重。
   - `scope_classes`：来源 `tcm` 字段按 `/` 拆成多个病名，去重排序后用 `|` 连接。
5. `disease_syndrome` 按 `(disease_id, syndrome_id)` 去重，`guideline_id` 多值 `|` 连接并排序。
6. `similarity`、`symptoms`、`formulas`、`formula_herbs` 只写表头，不写数据行。
7. 重跑时若目标文件已存在且非空，抛出 `SystemExit("v2 初始表已存在，避免覆盖人工维护数据")`。

- [ ] **Step 4: 实现校验脚本**

`scripts/check_guideline_v2_tables.py` 的 `check_tables()` 逐项验证（`check()` 读盘后调用它）：

- 五张表文件都存在且表头与 Interfaces 完全一致。
- `nodes` 的 `syndrome_id` 唯一、`name` 唯一、均为 `SyndromeG:` 前缀。
- `sources` 的 `syndrome_id` 都在 `nodes` 里。
- `disease_syndrome` 的 `syndrome_id` 都在 `nodes` 里。
- `alias` 的 `canonical_name` 都在 `nodes` 里。
- `similarity` 的 `sofda_syndrome_id` 都在 `data/generated/sofda/spleen_stomach_subgraph_v2.csv` 的 `Syndrome_ID` 集合里。
- `similarity` 的 `relation` ∈ {`同义`,`高度近义`,`部分近似`,`不同`}。
- `symptoms` 的 `role` ∈ {`主症`,`次症`,`舌脉`}。
- `formulas` 的 `match_type` ∈ {`exact`,`alias`,`new`}。
- `formulas` 的 `composition_status` ∈ {`complete`,`partial`,`missing`}。
- `formula_herbs` 的 `formula_id` 都在 `formulas` 的 `formula_id` 里。

- [ ] **Step 5: 生成并落地初始表**

Run: `uv run python scripts/migrate_guideline_v2.py`
Expected: 输出 `nodes: 48 sources: 83`，生成 8 张 CSV 并改造 `guideline_disease_syndrome.csv`。

Run: `uv run python scripts/check_guideline_v2_tables.py`
Expected: 输出 `ok`。

- [ ] **Step 6: 运行测试**

Run: `uv run pytest tests/test_guideline_v2_tables.py -v`
Expected: PASS。

- [ ] **Step 7: 提交**

```bash
git add scripts/migrate_guideline_v2.py scripts/check_guideline_v2_tables.py tests/test_guideline_v2_tables.py data/official/guideline data/curated
git commit -m "feat: add guideline syndrome v2 input tables"
```

---

### Task 2: 节点构建改造

**Files:**
- Modify: `scripts/kg_build.py`（`SOURCE_PATHS`、`NODE_FILES`、`build_nodes`、`BASELINE`）
- Modify: `tests/test_kg_build.py`

**Interfaces:**
- Consumes: Task 1 的 8 张表。
- Produces:
  - `nodes["syndrome"]` 每行字段：`id, name, aliases, location_pattern, nature_pattern, scope_classes, is_core, source_type, source_ids`
  - `nodes["formula"]` 每行字段：`id, name, dosage_form, formula_type, source_type, source_ids, composition_status`
  - `nodes["herb"]` 每行字段：`id, name, ingredient_type, aliases, pregnancy_use, toxicity, contraindication_source, contraindication_note, source_type, source_ids`
  - 不再产生 `nodes["guideline_syndrome"]`。

- [ ] **Step 1: 写失败测试**

```python
def test_syndrome_nodes_include_guideline_sources():
    nodes = build_nodes(load_sources())
    by_id = {n["id"]: n for n in nodes["syndrome"]}
    assert "SyndromeG:肝胃不和证" in by_id
    assert set(by_id["SyndromeG:肝胃不和证"]["source_type"].split("|")) == {
        "guideline",
        "consensus",
        "standard",
    }
    assert by_id["SyndromeG:肝胃不和证"]["source_ids"].startswith("GL-")
    assert by_id["Syndrome213"]["source_type"] == "sofda"
    assert by_id["Syndrome213"]["source_ids"] == "SoFDA"
    assert len([n for n in nodes["syndrome"] if n["source_type"] == "sofda"]) == 99


def test_guideline_syndrome_node_type_removed():
    nodes = build_nodes(load_sources())
    assert "guideline_syndrome" not in nodes


def test_formula_and_herb_source_fields():
    nodes = build_nodes(load_sources())
    assert all(
        f["source_type"] == "sofda"
        for f in nodes["formula"]
        if not f["id"].startswith("FormulaG:")
    )
    assert all(h["source_type"] in {"sofda", "guideline"} for h in nodes["herb"])
```

- [ ] **Step 2: 运行测试确认失败**

Run: `uv run pytest tests/test_kg_build.py::test_syndrome_nodes_include_guideline_sources -v`
Expected: FAIL，`KeyError` 或断言失败。

- [ ] **Step 3: 改 `SOURCE_PATHS`**

删除 `deferred`、`dropped`；新增：

```python
"guideline_syndrome_nodes": "official/guideline/guideline_syndrome_nodes.csv",
"guideline_syndrome_sources": "official/guideline/guideline_syndrome_sources.csv",
"guideline_syndrome_alias": "curated/pending_review/guideline_syndrome_alias.csv",
"guideline_syndrome_similarity": "curated/pending_review/guideline_syndrome_similarity.csv",
"guideline_syndrome_symptoms": "curated/pending_review/guideline_syndrome_symptoms.csv",
"guideline_syndrome_formulas": "curated/pending_review/guideline_syndrome_formulas.csv",
"guideline_formula_herbs": "curated/pending_review/guideline_formula_herbs.csv",
```

- [ ] **Step 4: 改 `NODE_FILES`**

- 删除 `"guideline_syndrome"` 项。
- `syndrome` 字段改为 `["id","name","aliases","location_pattern","nature_pattern","scope_classes","is_core","source_type","source_ids"]`。
- `formula` 字段改为 `["id","name","dosage_form","formula_type","source_type","source_ids","composition_status"]`。
- `herb` 字段末尾追加 `source_type`、`source_ids`。

- [ ] **Step 5: 改 `build_nodes`**

- SoFDA 证型：`scope_class` 写入 `scope_classes`，`source_type="sofda"`，`source_ids="SoFDA"`，`is_core` 保持 int。
- 指南证型：从 `src["guideline_syndrome_nodes"]` 逐行生成，`id=syndrome_id`，`is_core=0`，`location_pattern`/`nature_pattern` 留空。
- 合并后按 `id` 排序。
- 删除 `guideline_syndrome` 构建块。
- 方剂：SoFDA 338 行补 `source_type="sofda"`、`source_ids="SoFDA"`、`composition_status="complete"`；指南新建方剂从 `src["guideline_syndrome_formulas"]` 中 `match_type=="new"` 去重生成，`id=f"FormulaG:{formula_name}"`。
- 药味：`herb_names` 加入 `src["guideline_formula_herbs"]` 的 `herb_name`；指南新药味补 `source_type="guideline"`、`source_ids` 取该药味关联方剂的 `source_ids` 并集；SoFDA 原 579 味补 `source_type="sofda"`、`source_ids="SoFDA"`。
- 禁忌规则构建前用扩展后的 `herb_names`，逻辑不变。

- [ ] **Step 6: 运行节点测试**

Run: `uv run pytest tests/test_kg_build.py -k "syndrome_nodes or node_type_removed or formula_and_herb" -v`
Expected: PASS。

- [ ] **Step 7: 提交**

```bash
git add scripts/kg_build.py tests/test_kg_build.py
git commit -m "feat: build guideline syndromes as first-class syndrome nodes"
```

---

### Task 3: 关系构建改造

**Files:**
- Modify: `scripts/kg_build.py`（`EDGE_FILES`、`EDGE_ENDPOINTS`、`build_edges`）
- Modify: `tests/test_kg_build.py`

**Interfaces:**
- Consumes: Task 2 的节点集合。
- Produces:
  - `has_symptom` 字段：`from_id, to_id, role, evidence_phrase, guideline_id`
  - `has_syndrome` 端点：`disease → syndrome`
  - `approx_of` 字段：`from_id, to_id, relation, confidence, basis, source_ids`，端点 `syndrome → syndrome`
  - `recommends` 字段：`from_id, to_id, source, ambiguous_name, guideline_id, evidence_level, recommendation_level, note`
  - 不再产生 `same_as`。

- [ ] **Step 1: 写失败测试**

```python
def test_guideline_edges_and_no_same_as():
    _, edges = _all()
    assert "same_as" not in edges
    assert any(e["from_id"] == "SyndromeG:肝胃不和证" for e in edges["has_symptom"])
    assert any(e["from_id"] == "SyndromeG:肝胃不和证" for e in edges["has_syndrome"])
    assert all(
        e["relation"] in {"同义", "高度近义"} for e in edges["approx_of"]
    )
    assert all(e["from_id"].startswith("SyndromeG:") for e in edges["approx_of"])
    assert all(e["to_id"] in {n["id"] for n in build_nodes(load_sources())["syndrome"]} for e in edges["approx_of"])


def test_guideline_symptom_edges_carry_guideline_id():
    _, edges = _all()
    rows = [e for e in edges["has_symptom"] if e["from_id"].startswith("SyndromeG:")]
    assert all(e["guideline_id"] for e in rows)


def test_guideline_recommends_carry_guideline_id():
    _, edges = _all()
    rows = [e for e in edges["recommends"] if e["from_id"].startswith("SyndromeG:")]
    assert all(e["guideline_id"] for e in rows)
```

- [ ] **Step 2: 运行测试确认失败**

Run: `uv run pytest tests/test_kg_build.py -k "guideline_edges or carry_guideline" -v`
Expected: FAIL。

- [ ] **Step 3: 改 `EDGE_FILES` / `EDGE_ENDPOINTS`**

- 删除 `same_as`。
- `has_symptom` 字段追加 `guideline_id`。
- `approx_of` 字段改为 `["from_id","to_id","relation","confidence","basis","source_ids"]`。
- `recommends` 字段改为 `["from_id","to_id","source","ambiguous_name","guideline_id","evidence_level","recommendation_level","note"]`。
- `EDGE_ENDPOINTS`：删除 `same_as`；`has_syndrome` 改 `("disease","syndrome")`；`approx_of` 改 `("syndrome","syndrome")`。

- [ ] **Step 4: 改 `build_edges`**

- 删除 `same_as` 构建块。
- `has_syndrome`：直接读改造后的 `disease_syndrome` 表，`from_id=disease_id`、`to_id=syndrome_id`，按 `(from_id,to_id)` 去重。
- `approx_of`：只读 `guideline_syndrome_similarity` 中 `relation in {"同义","高度近义"}` 的行；`source_ids` 取该指南证型在 `nodes` 中的 `source_ids`。
- 指南 `has_symptom`：读 `guideline_syndrome_symptoms`，`from_id=syndrome_id`、`to_id=f"B:{b_atom}"`、`role`、`evidence_phrase=original_phrase`、`guideline_id`；同一 `(from_id,to_id)` 多指南合并 `guideline_id`（`|` 连接排序），role 冲突报 `BuildError`。
- 指南 `recommends`：读 `guideline_syndrome_formulas`，`formula_id` 空的按 `FormulaG:<formula_name>` 解析；带 `guideline_id`、`evidence_level`、`recommendation_level`、`note`；唯一键 `(from_id,to_id,guideline_id)`。
- 指南 `contains`：读 `guideline_formula_herbs`，`from_id=formula_id`、`to_id=f"H:{herb_name}"`、`position`；唯一键 `(from_id,to_id,position)`。
- SoFDA 的 `has_symptom` / `recommends` / `contains` 保持原逻辑，`guideline_id`、`evidence_level`、`recommendation_level`、`note` 填空字符串。

- [ ] **Step 5: 运行关系测试**

Run: `uv run pytest tests/test_kg_build.py -k "guideline_edges or carry_guideline" -v`
Expected: PASS。

- [ ] **Step 6: 提交**

```bash
git add scripts/kg_build.py tests/test_kg_build.py
git commit -m "feat: rebuild guideline syndrome edges without same_as"
```

---

### Task 4: 禁忌规则重算、校验与基线

**Files:**
- Modify: `scripts/kg_build.py`（`validate`、`BASELINE`、`build`）
- Modify: `tests/test_kg_build.py`

**Interfaces:**
- Consumes: Task 2/3 的节点与边。
- Produces: `validate(nodes, edges)` 返回的 `report["counts"]` 与新 `BASELINE` 一致，`delta` 全 0。

- [ ] **Step 1: 写失败测试**

```python
def test_validate_allows_guideline_without_formula():
    nodes, edges = _all()
    guideline_ids = {n["id"] for n in nodes["syndrome"] if n["source_type"] != "sofda"}
    assert guideline_ids
    no_formula = guideline_ids - {e["from_id"] for e in edges["recommends"]}
    assert no_formula  # GERD 等指南证型本来就没有方剂
    report = validate(nodes, edges)
    assert report["ok"] is True


def test_validate_rejects_bad_approx_of():
    nodes, edges = _all()
    broken = copy.deepcopy(edges)
    broken["approx_of"][0]["relation"] = "部分近似"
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
            "source_type": "guideline",
            "source_ids": "GL-TEST",
            "composition_status": "missing",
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
```

- [ ] **Step 2: 运行测试确认失败**

Run: `uv run pytest tests/test_kg_build.py -k "allows_guideline_without_formula or bad_approx_of or missing_composition" -v`
Expected: FAIL。

- [ ] **Step 3: 改 `validate`**

- 删除 `same_as` 相关检查。
- SoFDA 证型（`source_type=="sofda"`）仍强制有症状边与方剂边；指南证型不强制。
- 指南证型必须有 `source_type` 与 `source_ids`；SoFDA 必须是 `sofda`/`SoFDA`。
- `approx_of`：`from_id` 必须为 `SyndromeG:` 前缀，`to_id` 的 `source_type` 必须为 `sofda`，`relation` ∈ {`同义`,`高度近义`}。
- `has_syndrome` 终点必须是 `SyndromeG:` 前缀。
- 指南 `has_symptom` 与 `recommends` 的 `guideline_id` 不能为空。
- `composition_status=="missing"` 的方剂不得出现在 `contains.from_id`。
- 删除“证型数量不是 99”硬校验，改为“`source_type=="sofda"` 的证型数量必须是 99”。
- 删除 `build()` 中的 `dropped_ids` 检查。

- [ ] **Step 4: 重算基线**

Run: `uv run python -c "import sys; sys.path.insert(0,'scripts'); import kg_build, json; from pathlib import Path; m=kg_build.build(Path('build/kg')); print(json.dumps(m['counts'], indent=2))"`
Expected: 构建成功并打印 counts。

把打印值填入 `BASELINE`（删除 `guideline_syndrome`、`same_as`；新增 `guideline_syndrome_sources` 不计数，只计产物）。

- [ ] **Step 5: 运行全部构建测试**

Run: `uv run pytest tests/test_kg_build.py -q`
Expected: PASS。

- [ ] **Step 6: 提交**

```bash
git add scripts/kg_build.py tests/test_kg_build.py
git commit -m "feat: revalidate guideline v2 graph and reset baseline"
```

---

### Task 5: Neo4j 导入适配

**Files:**
- Modify: `scripts/kg_import_neo4j.py`
- Modify: `tests/test_kg_import.py`

**Interfaces:**
- Consumes: Task 4 的 `build/kg/`。
- Produces: `NODE_LABELS` 不含 `guideline_syndrome`，`EDGE_TYPES` 不含 `same_as`。

- [ ] **Step 1: 写失败测试**

```python
def test_import_plan_excludes_removed_types():
    from kg_import_neo4j import EDGE_TYPES, NODE_LABELS

    assert "guideline_syndrome" not in NODE_LABELS
    assert "same_as" not in EDGE_TYPES
```

- [ ] **Step 2: 运行测试确认失败**

Run: `uv run pytest tests/test_kg_import.py -k excludes_removed -v`
Expected: FAIL。

- [ ] **Step 3: 改导入脚本**

删除 `NODE_LABELS["guideline_syndrome"]` 与 `EDGE_TYPES["same_as"]`。

- [ ] **Step 4: 更新导入测试计数**

把 `tests/test_kg_import.py` 中硬编码的 `1918`、`5303` 改为 Task 4 确定的节点数与边数。

- [ ] **Step 5: 运行导入测试**

Run: `uv run pytest tests/test_kg_import.py -q`
Expected: PASS。

- [ ] **Step 6: 提交**

```bash
git add scripts/kg_import_neo4j.py tests/test_kg_import.py
git commit -m "feat: adapt neo4j import to guideline v2 graph"
```

---

### Task 6: 阶段一构建与导入验收

**Files:**
- Modify: `build/kg/`（全量产物）

- [ ] **Step 1: 全量测试**

Run: `uv run pytest tests -q`
Expected: 全部 PASS。

- [ ] **Step 2: 重新构建**

Run: `uv run python scripts/kg_build.py`
Expected: 输出 `nodes: <N> edges: <M>`，且 `delta` 全 0。

- [ ] **Step 3: 导入 Neo4j**

Run: `$env:NEO4J_PASSWORD=...; uv run python scripts/kg_import_neo4j.py`
Expected: 导入成功，回读计数与 manifest 一致。

- [ ] **Step 4: 提交产物**

```bash
git add build/kg
git commit -m "chore: rebuild kg for guideline syndrome v2 structure"
```

---

## 阶段二：原文补摘

### Task 7: 前 6 个指南方剂组成与推荐等级补录

**Files:**
- Modify: `data/curated/pending_review/guideline_syndrome_formulas.csv`
- Modify: `data/curated/pending_review/guideline_formula_herbs.csv`

**Interfaces:**
- Consumes: Task 1 的表头。
- Produces: 前 6 个指南全部 `formula_name` 行，`match_type` 已判定，`composition_text` 已填，`formula_herbs` 按药味展开。

- [ ] **Step 1: 回原文补录方剂行**

对 `build_guideline_chain.py` 中 `SYNDROMES` 出现的 17 个唯一方名逐条处理：

- `formula_id`：方名精确等于 `data/generated/formula/nodes_formula.csv` 的 `Formula_name` 时填对应 `Formula_ID`，`match_type=exact`。
- 人工确认的异名填 `formula_id`，`match_type=alias`。
- 其余 `formula_id` 留空，`match_type=new`，`composition_status` 按原文填 `complete`/`partial`/`missing`。
- `evidence_level`、`recommendation_level` 按原文填写，原文未给则留空。

- [ ] **Step 2: 拆解药味**

对新方剂与组成有差异的复用方剂，在 `guideline_formula_herbs.csv` 每味药一行，`position` 从 1 递增，`source_ids` 填指南 ID。

- [ ] **Step 3: 运行校验**

Run: `uv run python scripts/check_guideline_v2_tables.py`
Expected: 输出 `ok`。

- [ ] **Step 4: 提交**

```bash
git add data/curated/pending_review/guideline_syndrome_formulas.csv data/curated/pending_review/guideline_formula_herbs.csv
git commit -m "data: fill formula composition for first six guidelines"
```

---

### Task 8: 后 9 个病种原文补摘

**Files:**
- Modify: `data/official/guideline/guideline_syndrome_sources.csv`
- Modify: `data/curated/pending_review/guideline_syndrome_formulas.csv`
- Modify: `data/curated/pending_review/guideline_formula_herbs.csv`

**Interfaces:**
- Consumes: Task 1 的节点表与来源表。
- Produces: 36 个后 9 个病种证型的 `primary_text`、`secondary_text`、`tongue_text` 非空；对应方剂行与药味行已填。

- [ ] **Step 1: 逐份指南补症状原文**

对 CNAG、PU、PM、WT、XE、FT、OT、WX、BX 九份文献，在 `guideline_syndrome_sources.csv` 中补对应行的三段症状原文。原文确实没有分主/次/舌脉时，按原文段落放入对应字段，不自行编造。

- [ ] **Step 2: 补方剂与组成**

同 Task 7 的规则，把九份文献中的方剂推荐补入 `guideline_syndrome_formulas.csv` 与 `guideline_formula_herbs.csv`。

- [ ] **Step 3: 覆盖度自检**

```bash
uv run python -c "import sys; sys.path.insert(0,'scripts'); from check_guideline_v2_tables import check; from pathlib import Path; errs=check(Path('.')); print(errs or 'ok')"
```

Expected: `ok`。

- [ ] **Step 4: 人工抽查**

随机抽 5 个后 9 个病种证型，逐字对照原文，确认 `primary_text` 与原文一致、方名未改写、证型名未归并错误。

- [ ] **Step 5: 提交**

```bash
git add data/official/guideline/guideline_syndrome_sources.csv data/curated/pending_review/guideline_syndrome_formulas.csv data/curated/pending_review/guideline_formula_herbs.csv
git commit -m "data: transcribe symptoms and formulas for nine additional guidelines"
```

---

## 阶段三：标注

### Task 9: 异名归并与相似度标注

**Files:**
- Modify: `data/curated/pending_review/guideline_syndrome_alias.csv`
- Modify: `data/curated/pending_review/guideline_syndrome_similarity.csv`

**Interfaces:**
- Consumes: Task 1 的节点表、`data/generated/sofda/spleen_stomach_subgraph_v2.csv`。
- Produces: `similarity` 覆盖所有指南证型，`relation` 已判定，`复核状态` 全部为 `pending_review`。

- [ ] **Step 1: 确认异名表**

复核三条括号归并，并检查是否有其他明确同义的写法。不允许合并病性不同的近义名（见 spec 2.1 的不合并清单）。

- [ ] **Step 2: 生成候选并人工判定**

对每个指南证型，先按证型名关键词筛出候选 SoFDA 证型（如“肝胃不和证”只对比含“肝胃”的 SoFDA 证型），逐条填：

- `relation=同义`：名称相同或仅异名差异。
- `relation=高度近义`：病位病性一致、仅表述差异，且不丢关键病性成分。
- `relation=部分近似`：丢成分或复合拆解（只在表里留档）。
- `relation=不同`：不应合并。

`confidence` 填 `高`/`中`/`低`，`basis` 写判定依据。

- [ ] **Step 3: 校验相似度引用**

Run: `uv run python -m pytest tests/test_guideline_v2_tables.py -q`
Expected: PASS（`check()` 会拦截不存在的 SoFDA 证型 ID 与非法枚举）。

- [ ] **Step 4: 提交**

```bash
git add data/curated/pending_review/guideline_syndrome_alias.csv data/curated/pending_review/guideline_syndrome_similarity.csv
git commit -m "data: annotate guideline syndrome similarity for review"
```

---

### Task 10: 症状归一与方剂匹配标注

**Files:**
- Modify: `data/curated/pending_review/guideline_syndrome_symptoms.csv`
- Modify: `data/curated/pending_review/guideline_syndrome_formulas.csv`

**Interfaces:**
- Consumes: Task 8 的原文症状、Task 9 的相似度表、`data/curated/pending_review/symptom_review_queue*.csv` 的归一结果。
- Produces: 每个指南证型至少一条 `主症` 症状边；`formulas` 的 `match_type` 全部确定。

- [ ] **Step 1: 拆分原文短语**

对 `primary_text`、`secondary_text`、`tongue_text` 按现有 `symptom_review_queue` 的拆分口径切分，`original_phrase` 保留原文，`split_segment` 写切分片段。

- [ ] **Step 2: 归一为 B 原子**

`b_atom` 必须落在 `data/generated/symptom/symptom_atomic_index.csv` 的原子集合，或落在 `symptom_unparsed_annotations.csv` 的 `拟原子词` 里。无法归一的进待复检，不凭空造原子。`role` 按原文段落确定。

- [ ] **Step 3: 补 A 层挂接**

`a_layer` 从 `b_to_a_projection.csv` 推导；无投影的填 `symptom_unparsed_annotations.csv` 的 `A层核心主症`；仍为空则留空并在 `note` 标记。

- [ ] **Step 4: 加覆盖测试并运行**

在 `tests/test_kg_build.py` 增加：

```python
def test_all_guideline_syndromes_have_symptom_edges():
    nodes, edges = _all()
    guideline_ids = {n["id"] for n in nodes["syndrome"] if n["source_type"] != "sofda"}
    assert guideline_ids <= {e["from_id"] for e in edges["has_symptom"]}
```

Run: `uv run pytest tests/test_kg_build.py -q`
Expected: PASS；指南证型的 `HAS_SYMPTOM` 端点都存在。

- [ ] **Step 5: 提交**

```bash
git add data/curated/pending_review/guideline_syndrome_symptoms.csv data/curated/pending_review/guideline_syndrome_formulas.csv
git commit -m "data: annotate guideline syndrome symptoms for review"
```

---

## 阶段四：全量重建与验收

### Task 11: 全量重建、导入、验收与打标

**Files:**
- Modify: `build/kg/`（全量产物）
- Modify: `docs/data-inventory.md`（表清单与行数）
- Modify: `docs/superpowers/specs/2026-11-27-kg-guideline-syndrome-v2-design.md`（如需补充实际数量）

- [ ] **Step 1: 全量检查**

Run: `uv run python scripts/check_guideline_v2_tables.py`
Expected: `ok`。

- [ ] **Step 2: 全量测试**

Run: `uv run pytest tests -q`
Expected: 全部 PASS。

- [ ] **Step 3: 重建并核对基线**

Run: `uv run python scripts/kg_build.py`
Expected: `delta` 全 0；`build/kg/manifest.json` 的 `git_dirty=false`。

- [ ] **Step 4: 导入 Neo4j 并回读**

Run: `$env:NEO4J_PASSWORD=...; uv run python scripts/kg_import_neo4j.py`
Expected: 节点/边计数与 manifest 一致；抽查 `MATCH (s:Syndrome {id:'SyndromeG:肝胃不和证'}) RETURN s` 返回来源字段。

- [ ] **Step 5: 抽查可追溯性**

随机 5 个指南证型，确认：
- `source_type`/`source_ids` 可回溯到 `guideline_syndrome_nodes.csv`。
- `HAS_SYMPTOM` 可回溯到 `guideline_syndrome_symptoms.csv`。
- `RECOMMENDS` 可回溯到 `guideline_syndrome_formulas.csv`。
- `APPROX_OF` 可回溯到 `guideline_syndrome_similarity.csv`。

- [ ] **Step 6: 更新数据清单**

在 `docs/data-inventory.md` 中替换 v1 的指南证型描述，补充 8 张新表与行数。

- [ ] **Step 7: 提交并打标**

```bash
git add build/kg docs/data-inventory.md docs/superpowers/specs/2026-11-27-kg-guideline-syndrome-v2-design.md
git commit -m "chore: rebuild kg with guideline-first syndrome layer"
git tag -a v2 -m "v2: guideline-first syndrome graph"
```

---

## 自检结果

- **Spec 覆盖**：节点（Task 2）、关系（Task 3）、文件（Task 1）、标注与复检（Task 9/10）、构建与校验（Task 4）、验收（Task 6/11）、执行顺序（四个阶段）均有对应任务。
- **接口一致性**：`SyndromeG:`、`FormulaG:`、`H:` 前缀在 Task 1/2/3 中一致；`source_type`、`source_ids`、`composition_status`、`relation` 字段名全程一致。
- **补充**：spec 5.1 未列结构化药味表，本计划新增 `guideline_formula_herbs.csv` 承载 `CONTAINS` 构建；spec 5.1 已同步补该行。
