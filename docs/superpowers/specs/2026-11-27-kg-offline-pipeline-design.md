# 中医脾胃知识图谱离线构建与导入设计

- 日期：2026-11-27
- 状态：brainstorming 已确认
- 范围：知识图谱 schema、最小化数据文件、离线构建与 Neo4j 导入；不涉及线上推理算法、权重与打分细节。

## 1. 目标

把现有分散在 `data/generated`、`data/official`、`data/curated` 中的脾胃专病数据，构建成一份可直接加载的最小知识图谱：

- 输入只读，构建可重复；
- 输出为 17 个类型化 CSV、`manifest.json`、`validation.json`；
- 一份脚本导入 Neo4j，先清库，再建约束、导入、回读校验；
- 图谱不记录复核状态；复核状态留在 `data/curated/`，复检后改数据重建。

## 2. 范围与数据边界

### 2.1 入图

| 内容 | 规模 | 说明 |
|---|---|---|
| A 层核心主症 | 14 | 辨病层的汇总症状 |
| B 层症状原子 | 781 | 711 个已解析原子 + 70 个标注新增原子 |
| 病名 | 19 | 8 个西医病 + 11 个中医病名 |
| 指南证名 | 75 | 67 个 approved + 8 个 deferred |
| 证型 | 99 | 脾胃 99 子图 |
| 方剂 | 338 | 被 99 证型推荐的方剂 |
| 药味 | 579 | 338 首方剂实际组成的中药药味（只收 `ingredient_type=herb`） |
| 药对规则节点 | 13 | 只保留两侧都有 Herb 的药对；单药规则写入 Herb 属性 |

### 2.2 不入图

- 8 条 dropped 映射：CAG 胃络瘀阻、GERD 气滞血瘀、UC 热毒炽盛、便秘 血虚津亏、CNAG 胃络瘀阻、PU 胃络瘀阻、胃痛 瘀血停胃、腹痛 瘀血内停。
- 26 个未解析伪原子；对应 25 条长短语已由 `symptom_unparsed_annotations.csv` 人工标注替代。
- 319 全量证型；只保留 99 子图。
- 旧 TCM-SD 链路、`data/raw/`、`data/archive/`。
- 复核队列文件（`symptom_review_queue*.csv`、`symptom_golden_50_draft.csv`）：工作区记录，不是图数据。
- 患者、会话、推理权重、打分参数。

### 2.3 复核状态

图谱不存 `review_status`。approved / pending / deferred 只存在于源表和 `data/curated/`。复核结论变化时修改 curated 文件并重跑构建，图整体覆盖。

8 条 deferred 指南证名仍入图：有 `HAS_SYNDROME` 边，但没有 `SAME_AS / APPROX_OF` 出边，结构上表现为“已知但未映射”。

## 3. 架构与目录

```
data/{generated,official,curated}   只读源表
        │
        ▼
scripts/kg_build.py                 只读、无数据库依赖
        │
        ▼
build/kg/                           最小数据文件 + manifest + validation
        │
        ▼
scripts/kg_import_neo4j.py          清库 → 建约束 → 批量导入 → 回读校验
        │
        ▼
Neo4j localhost:7687（NEO4J_PASSWORD）
```

### 3.1 产出目录

```
build/kg/
  nodes_asymptom.csv
  nodes_bsymptom.csv
  nodes_disease.csv
  nodes_guideline_syndrome.csv
  nodes_syndrome.csv
  nodes_formula.csv
  nodes_herb.csv
  nodes_contraindication_rule.csv
  edges_projects_to.csv
  edges_has_symptom.csv
  edges_has_manifestation.csv
  edges_has_syndrome.csv
  edges_same_as.csv
  edges_approx_of.csv
  edges_tcm_name_of.csv
  edges_recommends.csv
  edges_contains.csv
  manifest.json
  validation.json
```

### 3.2 脚本与依赖

| 文件 | 职责 |
|---|---|
| `scripts/kg_common.py` | 路径、CSV 读写、ID 规则、排序与哈希 |
| `scripts/kg_build.py` | 读源表、建节点/边、校验、原子落盘 |
| `scripts/kg_import_neo4j.py` | 清库、约束、批量导入、回读校验 |

- 构建只依赖 Python 标准库。
- 导入依赖 `neo4j` 驱动：`uv add "neo4j>=4.4,<5"`。本机 Neo4j 4.2.1 与 6.x 驱动的 bookmark 格式不兼容，因此固定在 4.4.x。
- 测试依赖 `pytest`：`uv add --dev pytest`。
- `.gitignore` 由忽略整个 `build/` 改为忽略 `build/*` 并保留 `build/kg/**`，让三项产物可提交。

## 4. 数据源清单

| 源表 | 用途 |
|---|---|
| `generated/sofda/spleen_stomach_subgraph_v2.csv` | 99 个证型节点 |
| `generated/symptom/a_layer_categories.csv` | 14 个 A 主症 |
| `generated/symptom/symptom_atomic_index.csv` | A 投影与 source_layer 参考（79 条，排除 1 个伪原子后 78 条） |
| `generated/symptom/b_to_a_projection.csv` | 投影依据 |
| `generated/symptom/symptom_phrases.csv` | 证型-原子边 |
| `generated/symptom/symptom_atomic_draft.csv` | B 原子全集（737 个）与 26 个伪原子识别 |
| `curated/pending_review/symptom_unparsed_annotations.csv` | 119 条标注边 + 3 条新 A 投影 |
| `official/guideline/guideline_disease_nodes.csv` | 19 个病名 |
| `official/guideline/guideline_disease_map.csv` | 19 条西医→中医病名边 |
| `official/guideline/guideline_disease_syndrome.csv` | 74 条病名→指南证名，其中 17 条 exact、57 条 near/composite |
| `curated/pending_review/guideline_disease_symptom.csv` | 57 行病名→A，去重 43 条边 |
| `curated/pending_review/guideline_mapping_deferred.csv` | 8 条 deferred 指南证名 |
| `curated/rejected/guideline_mapping_dropped.csv` | 只做排除断言 |
| `generated/formula/nodes_formula.csv` | 方剂节点，筛到 338 |
| `generated/formula/nodes_herb.csv` | 药味节点，筛到 579 |
| `generated/formula/edges_syndrome_formula.csv` | 369 条推荐边 |
| `generated/formula/edges_formula_herb.csv` | 3262 条中药药味组成边（过滤 `ingredient_type=herb`） |
| `generated/contraindication/herb_contraindication.csv` | 141 条规则源表；构建时保留 13 条药对、58 条单药属性 |
| `generated/contraindication/herb_alias.csv` | 药味别名 |
| `official/guideline/guideline_sources.csv` | 只做指南 ID 与来源校验 |
| `generated/contraindication/formula_warnings.csv`、`generated/guideline/audit/*` | 只做交叉校验，不入图 |

不使用 `disease_syndrome_runtime.csv`、`symptom_atomic_inventory.csv`：前者是事实来源的派生视图，后者是 draft 的派生汇总，避免双重事实来源。

## 5. Schema

### 5.1 节点（8 类，1918 个）

| 标签 | 文件 | 主键 | 字段 | 数量 | 示例 |
|---|---|---|---|---|---|
| `ASymptom` | `nodes_asymptom.csv` | `id` | `id, name, category` | 14 | `A:胃脘疼痛` |
| `BSymptom` | `nodes_bsymptom.csv` | `id` | `id, name, category, source_layer` | 781 | `B:胃脘胀痛` |
| `Disease` | `nodes_disease.csv` | `id` | `id, name, type` | 19 | `DIS-W-FD` |
| `GuidelineSyndrome` | `nodes_guideline_syndrome.csv` | `id` | `id, name, guideline_id, source_url` | 75 | `GS:GL-FD-2025#FD-S1` |
| `Syndrome` | `nodes_syndrome.csv` | `id` | `id, name, aliases, location_pattern, nature_pattern, scope_class, is_core` | 99 | `Syndrome213` |
| `Formula` | `nodes_formula.csv` | `id` | `id, name, dosage_form, formula_type` | 338 | `Formula388` |
| `Herb` | `nodes_herb.csv` | `id` | `id, name, ingredient_type, aliases, pregnancy_use, toxicity, contraindication_source, contraindication_note` | 579 | `H:桂枝` |
| `ContraindicationRule` | `nodes_contraindication_rule.csv` | `id` | `id, type, herb_a, herb_b, severity, source, note` | 13 | `CR001` |

说明：

- `BSymptom` 不存 `a_symptom_id`，A 投影只由 `PROJECTS_TO` 边表达，避免两处事实来源。
- `BSymptom.source_layer` 由该原子所在证型的 `layer` 汇总：有 main 则 main，否则有 classical 则 classical，否则 excluded。
- `GuidelineSyndrome.source_url`：approved 取事实来源的 `source_url`，deferred 取 deferred 表的 `source_url`。
- `ContraindicationRule` 只保留药对规则；通过 `HAS_HERB` 连到两侧已有 Herb，边属性 `side`（A/B）和 `category` 区分两侧。单药规则写入 Herb 的 `pregnancy_use/toxicity` 属性；没有对应 Herb 的规则丢弃。
- 派生冗余字段 `in_99_subgraph`、`in_main_37`、`sofda_scope` 不入图。

### 5.2 关系（10 类，5303 条）

| 类型 | 方向 | 文件 | 唯一键 | 字段 | 数量 |
|---|---|---|---|---|---|
| `PROJECTS_TO` | B→A | `edges_projects_to.csv` | `from_id` | `from_id, to_id, basis, origin` | 81 |
| `HAS_SYMPTOM` | Syndrome→B | `edges_has_symptom.csv` | `from_id, to_id` | `from_id, to_id, role, evidence_phrase` | 1327 |
| `HAS_MANIFESTATION` | Disease→A | `edges_has_manifestation.csv` | `from_id, to_id` | `from_id, to_id, guideline_id, evidence_phrases` | 43 |
| `HAS_SYNDROME` | Disease→GuidelineSyndrome | `edges_has_syndrome.csv` | `from_id, to_id` | `from_id, to_id` | 75 |
| `SAME_AS` | GuidelineSyndrome→Syndrome | `edges_same_as.csv` | `from_id, to_id` | `from_id, to_id, basis` | 17 |
| `APPROX_OF` | GuidelineSyndrome→Syndrome | `edges_approx_of.csv` | `from_id, to_id` | `from_id, to_id, mapping_layer, component_role, note` | 57 |
| `TCM_NAME_OF` | Disease→Disease | `edges_tcm_name_of.csv` | `from_id, to_id, subtype` | `from_id, to_id, subtype` | 19 |
| `RECOMMENDS` | Syndrome→Formula | `edges_recommends.csv` | `from_id, to_id` | `from_id, to_id, source, ambiguous_name` | 369 |
| `CONTAINS` | Formula→Herb | `edges_contains.csv` | `from_id, to_id, position` | `from_id, to_id, position, ingredient_type` | 3262 |
| `HAS_HERB` | ContraindicationRule→Herb | `edges_has_herb.csv` | `from_id, to_id` | `from_id, to_id, side, category` | 53 |

### 5.3 ID 与 CSV 约定

- A：`A:<名称>`；B：`B:<名称>`；Herb：`H:<名称>`。
- 病名、证型、方剂沿用源表 ID。
- 指南证名：`GS:<guideline_id>#<syndrome_id>`。
- 规则：`CR001` 起，按 `(type, herb_a, herb_b)` 排序生成。
- CSV 统一 UTF-8 BOM、逗号分隔、空值为空字符串、列表用 `；` 分隔。
- 所有 CSV 按主键排序；重跑字节一致。
- 边文件不设独立 ID；唯一键用于校验，Neo4j 关系不需要 ID。
- `PROJECTS_TO.origin ∈ {index, annotation}`；`HAS_MANIFESTATION.evidence_phrases` 用 `；` 拼接。
- 8 条 deferred 指南证名可用 `NOT (gs)-[:SAME_AS|APPROX_OF]->()` 识别为未映射。

## 6. 构建流程

`scripts/kg_build.py` 按顺序执行：

1. 读取源表；任一文件缺失或解析失败即退出。
2. 构建节点：
   - A 14；
   - B 取 `symptom_atomic_draft` 拆出的 737 个原子，排除 26 个伪原子得 711，再合并 70 个标注新增原子，得到 781；
   - 病名 19；
   - 指南证名：approved 67 + deferred 8；
   - 证型 99；
   - 方剂：只保留与 99 证型有推荐边的 338 首；
   - 药味：只保留这 338 首实际组成的中药药味 579 味（`ingredient_type=herb`）；5 个化学辅料和 7 条组成边不入图，原表保留；
   - 规则：保留 13 条两侧都有 Herb 的药对规则；58 条单药规则写入 44 味 Herb 属性；11 条药对、59 条单药因无对应 Herb 丢弃。
3. 构建关系：
   - `PROJECTS_TO`：78 条索引投影 + 3 条标注新增；
   - `HAS_SYMPTOM`：1208 条已解析边 + 119 条标注边；
   - `HAS_MANIFESTATION`：57 行折叠为 43 条病名-A 边；
   - `HAS_SYNDROME`：67 条 approved + 8 条 deferred；
   - `SAME_AS` 17、`APPROX_OF` 57；
   - `TCM_NAME_OF` 19、`RECOMMENDS` 369、`CONTAINS` 3262、`HAS_HERB` 53。
4. 应用排除集：26 个伪原子、8 条 dropped、319 全量证型、旧 TCM-SD 数据。
5. 校验。
6. 写入 `build/kg.tmp/`，全部通过后再替换 `build/kg/`；替换前保留旧目录，失败时回退，半成品不进入 `build/kg/`。

### 6.1 可重复性

- 输入相同、ID 规则固定、行排序固定，则 CSV 字节一致。
- `manifest.json` 含时间戳与 commit，允许不同。
- 构建不读环境变量、不联网、不依赖 Neo4j。

### 6.2 产物

- 17 个 CSV。
- `validation.json`：每条检查的通过/失败、实际计数、基线 delta。
- `manifest.json`：`generated_at`、`source_commit`、`git_dirty`、`python_version`、每个 CSV 的行数与 SHA256、节点/边分类计数、基线 delta。

## 7. 校验规则

### 7.1 硬失败

| 检查 | 规则 |
|---|---|
| 引用完整性 | 每条边两端必须在对应节点文件中存在 |
| 节点唯一 | 每个节点文件 `id` 不重复 |
| 边唯一 | 每条边唯一键不重复 |
| 证型覆盖 | 99 个证型每个至少 1 条 `HAS_SYMPTOM`、至少 1 条 `RECOMMENDS` |
| A 投影 | 每个 B 原子最多 1 条 `PROJECTS_TO`，目标 A 存在 |
| 角色合法 | `HAS_SYMPTOM.role ∈ {主症, 次症, 舌脉}` |
| 证据非空 | `HAS_SYMPTOM.evidence_phrase`、`HAS_MANIFESTATION.evidence_phrases` 非空 |
| 方剂组成 | 338 首方剂每首至少 1 味药，组成药味都存在 |
| 规则合法 | `type` 在 6 类内；单药规则 `herb_b` 为空 |
| 指南映射 | 17 条 `SAME_AS` + 57 条 `APPROX_OF` 目标都在 99 证型内 |
| 排除断言 | 8 条 dropped 的 `syndrome_id` 不在图中；26 个伪原子不在 `BSymptom` |
| 核心集合 | 99 证型、14 个 A、19 个病名与源表完全一致 |

### 7.2 警告不失败

- 当前基线：1918 节点、5303 边、781 B、75 指南证名、338 方剂、579 药味、13 药对规则。
- 复检后计数变化时，`validation.json` 记录 delta 并打印警告，构建继续。

## 8. Neo4j 导入

`scripts/kg_import_neo4j.py`：

### 8.1 连接

- `NEO4J_URI` 默认 `bolt://localhost:7687`
- `NEO4J_USER` 默认 `neo4j`
- `NEO4J_PASSWORD` 必填，缺失直接退出
- `NEO4J_DATABASE` 可选；未设置时不指定 database，兼容 Neo4j 4.2 / Bolt 3.0（该版本不支持 database 选择）。
- 密码不打印、不写日志

### 8.2 执行顺序

1. 读取 `manifest.json` 与 17 个 CSV，检查文件齐全、行数与 manifest 一致。
2. 连接并认证；失败则退出，不清库。
3. `--wipe` 时执行 `MATCH (n) DETACH DELETE n`；不带 `--wipe` 且库非空则退出。
4. 建 8 个唯一约束：8 类节点的 `id` 唯一。
5. 按 500 行一批 `UNWIND` 导入节点。
6. 按 500 条一批 `UNWIND` 导入关系，端点用 `MATCH (a:Label {id:...})`。
7. 回读计数，与 manifest 对比；不一致则退出非零。

### 8.3 参数与类型

- `--wipe`：清空当前数据库，测试时使用。
- `--dry-run`：只读输入并打印计划导入数，不连库、不写库。
- `--batch-size`：默认 500。
- `is_core`、`position`、`ambiguous_name` 转整数；空字符串转 `null`。
- 导入不是原子事务；中途失败重跑 `--wipe`。

## 9. 测试与验收

### 9.1 测试

- `tests/test_kg_build.py`：构建到临时目录，断言核心集合与 manifest 计数一致、排除集不出现、引用完整性通过、两次构建 CSV 字节一致。当前基线 1918 节点、5303 边作为回归值，复检导致计数变化时同步更新。
- `tests/test_kg_import.py`：未设置 `NEO4J_PASSWORD` 时跳过；设置后清库导入，回读计数与 manifest 一致。
- 运行：`uv run pytest tests/test_kg_build.py`、`uv run pytest tests/test_kg_import.py`。

### 9.2 验收查询

| 查询 | 期望 |
|---|---|
| `MATCH (n) RETURN count(n)` | 1918 |
| `MATCH ()-[r]->() RETURN count(r)` | 5303 |
| 脾胃阳虚证 `HAS_SYMPTOM` 数 | 10 |
| 脾胃阳虚证 `RECOMMENDS` 数 | 37 |
| 功能性消化不良 `HAS_SYNDROME→SAME_AS/APPROX_OF` 路径数 | 6 |
| 安中片 `CONTAINS` 药味数 | 7 |

### 9.3 验收标准

1. `uv run python scripts/kg_build.py` 成功，生成 17 个 CSV、`manifest.json`、`validation.json`。
2. 硬性校验全过；计数与基线一致。
3. `uv run python scripts/kg_import_neo4j.py --wipe` 成功，回读计数一致。
4. 6 条验收查询结果符合预期。
5. 重跑构建，CSV SHA256 不变；重跑导入，计数不变。

## 10. 复检与补丁流程

- 复核只在 `data/curated/` 进行；图谱不存复核状态。
- 复核结论变化时：
  1. 修改对应 curated 文件；
  2. 重跑 `scripts/kg_build.py`；
  3. 需要时重跑 `scripts/kg_import_neo4j.py --wipe`；
  4. 检查 `validation.json` 的计数 delta。
- 不做图内增量迁移，图谱整体覆盖。

## 11. 非目标

- 线上推理流程、打分算法、权重取值。
- 方剂剂量、加减、煎服法。
- 患者、会话、随访数据。
- 319 全量证型与多科室扩展。
- 图数据库之外的存储选型。

## 12. 交付物

- `scripts/kg_common.py`
- `scripts/kg_build.py`
- `scripts/kg_import_neo4j.py`
- `build/kg/` 下的 17 个 CSV、`manifest.json`、`validation.json`
- `tests/test_kg_build.py`
- `tests/test_kg_import.py`
- `pyproject.toml` 增加 `neo4j` 与 `pytest`
- `.gitignore` 调整，保留 `build/kg/**`
- 本设计文档
