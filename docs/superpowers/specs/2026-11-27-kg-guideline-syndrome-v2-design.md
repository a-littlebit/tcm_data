# 指南证型入图重构（v2）设计

- 日期：2026-11-27
- 状态：brainstorming 已确认
- 范围：知识图谱节点/关系与数据文件结构调整，以及配套人工标注；不涉及辨病/辨证打分算法、权重与阈值。
- 版本：v2。v1 以 git 标签 `v1` 保留，可完整回溯。

## 1. 背景与目标

v1 中指南证型以独立的 `GuidelineSyndrome` 节点入图，再通过 `SAME_AS` / `APPROX_OF` 映射到 SoFDA 证型。问题有三点：

1. 指南证型→SoFDA 证型的映射是当前可信度最弱的一环，且分了 L1_exact / L1_near / L2_composite / DROP 多档，标准不统一。
2. `GuidelineSyndrome` 是中间层，指南原文的症状、方剂信息没有结构化的落点。
3. 辨证链路实际以 SoFDA 为主干，指南只是挂靠，与“以指南为准”的目标不符。

v2 的目标：

- 指南证型直接作为一等 `Syndrome` 节点入图，用字段区分来源（SoFDA / 指南 / 共识 / 标准）。
- 指南证型自带症状标注与方剂推荐，可独立支撑辨证，不依赖 SoFDA 主干。
- 与 SoFDA 证型只保留“同义 / 高度近义”的 `APPROX_OF`，弱近似只在标注表留档、不建边。
- 删除 `GuidelineSyndrome` 节点类型与 `SAME_AS` 关系。

## 2. 范围与边界

### 2.1 入图

| 内容 | v1 | v2 |
|---|---|---|
| A 层核心主症 | 14 | 14 |
| B 层症状原子 | 781 | 781（指南标注新增原子走待复检） |
| 病名 | 19 | 19 |
| 指南证型 | 75 个 GuidelineSyndrome | 约 48 个规范 Syndrome 节点（由 83 个（指南，证型）归并） |
| SoFDA 证型 | 99 | 99（新增来源字段） |
| 方剂 | 338 | 338 + 指南专有方剂 |
| 药味 | 579 | 579 + 指南方剂组成中的新药味 |
| 药对规则节点 | 13 | 随新药味恢复此前丢弃的规则 |

83 个（指南，证型）去重过程：

1. 按原文证型名去重：83 → 51 个唯一名。
2. 人工异名归并，只处理明确同义的括号变体：
   - `脾胃虚寒（弱）证` → `脾胃虚寒证`
   - `脾胃虚弱（寒）证` → `脾胃虚弱证`
   - `脾胃虚弱证（脾胃虚寒证）` → `脾胃虚弱证`
3. 归并后约 48 个规范证型。最终数量以 `guideline_syndrome_alias.csv` 复核结果为准。

不合并的近义名（病性不同或把握不足）：`脾虚湿盛证` / `脾虚湿蕴证`、`肝气犯胃证` / `肝胃不和证`、`瘀血停胃证` / `瘀血内停证`、`痰湿内阻证` / `痰饮内阻证`、`饮食停滞证` / `饮食积滞证` / `食滞肠胃证`、`大肠热结证` / `大肠燥热证`。这些各自建节点，需要时用 `APPROX_OF` 连 SoFDA。

### 2.2 不入图

- 旧 `GuidelineSyndrome` 节点及其 `HAS_SYNDROME`、`SAME_AS`、旧 `APPROX_OF`。
- `guideline_mapping_deferred.csv`、`guideline_mapping_dropped.csv`（v1 概念消失，靠 `v1` 标签回溯）。
- 相似度标注中 `部分近似` / `不同` 的记录：只留档，不建边。
- 复核状态、患者、会话、推理权重。

### 2.3 复核状态

图谱仍不存复核状态，状态只存在于 `data/curated/`。`curated/approved/` 仍为空；复检结论变化时改 curated 文件并重跑构建。

## 3. 节点设计

### 3.1 Syndrome

| 字段 | SoFDA 证型 | 指南证型 |
|---|---|---|
| `id` | `Syndrome101`（不变） | `SyndromeG:<规范名>` |
| `name` | 原证候名称 | 规范证型名 |
| `aliases` | 证候异名 | 原文异名，`\|` 分隔 |
| `source_type` | `sofda` | `guideline` / `consensus` / `standard`，多来源用 `\|` 分隔 |
| `source_ids` | `SoFDA` | 指南 ID，多来源用 `\|` 分隔 |
| `scope_classes` | 原 `scope_class` | 所属中医病名，多值 `\|` 分隔 |
| `location_pattern` | 病位证素 | 空 |
| `nature_pattern` | 病性证素 | 空 |
| `is_core` | 0/1 | 空 |

来源类型映射：

| 指南 `source_type` 原文 | 节点枚举 |
|---|---|
| 国际组织标准 | `standard` |
| 国家标准 | `standard` |
| 专家共识 | `consensus` |
| 诊疗指南 | `guideline` |
| 指南释义 | `guideline` |

### 3.2 Formula

| 字段 | SoFDA 方剂 | 指南新建方剂 |
|---|---|---|
| `id` | `Formula01`（不变） | `FormulaG:<方名>` |
| `name` | 原方名 | 指南方名 |
| `dosage_form` | 原剂型 | 原文可提供则填，否则空 |
| `formula_type` | 原类型 | 原文可提供则填，否则空 |
| `source_type` | `sofda` | `guideline` |
| `source_ids` | `SoFDA` | 指南 ID，多值 `\|` |
| `composition_status` | `complete` | `complete` / `partial` / `missing` |

`composition_status` 含义：

- `complete`：组成已补全，且全部药味已建 `CONTAINS` 边。
- `partial`：组成部分缺失，已有药味建边。
- `missing`：原文未列组成，不建任何 `CONTAINS` 边。

### 3.3 Herb

沿用 `H:<药名>`。新增字段：

- `source_type`：`sofda`（原 579 味）或 `guideline`（指南方剂引入的新药味）。
- `source_ids`：`SoFDA` 或指南 ID。

指南方剂组成中的新药味一律新增节点，不丢弃。新增后重建禁忌规则：此前因无对应 Herb 而丢弃的药对规则节点与 `HAS_HERB` 边、单药规则属性，按新 Herb 集合重新展开。

### 3.4 其他节点

`A_Symptom`、`B_Symptom`、`Disease`、`ContraindicationRule` 字段不变。`ContraindicationRule` 数量随新增 Herb 变化，基线在首次构建后固化。

## 4. 关系设计

| 关系 | 方向 | 属性 | 说明 |
|---|---|---|---|
| `PROJECTS_TO` | B→A | `basis`, `origin` | 不变 |
| `HAS_SYMPTOM` | Syndrome→B | `role`, `evidence_phrase`, `guideline_id` | 指南证型的边必须带 `guideline_id`；SoFDA 的边该字段为空 |
| `HAS_MANIFESTATION` | Disease→A | `guideline_id`, `evidence_phrases` | 不变 |
| `HAS_SYNDROME` | Disease→指南 Syndrome | 无 | 按（病名，规范证型）去重；只连指南证型，不连 SoFDA 证型 |
| `APPROX_OF` | 指南 Syndrome→SoFDA Syndrome | `relation`, `confidence`, `basis`, `source_ids` | `relation` ∈ {`同义`, `高度近义`}；其他程度不建边 |
| `TCM_NAME_OF` | Disease→Disease | 不变 | 不变 |
| `RECOMMENDS` | Syndrome→Formula | `guideline_id`, `evidence_level`, `recommendation_level`, `note` | 指南证型的边必须带 `guideline_id`；SoFDA 的边该字段为空 |
| `CONTAINS` | Formula→Herb | `position`, `ingredient_type` | 指南新建方剂按补摘组成建边 |
| `HAS_HERB` | ContraindicationRule→Herb | `side`, `category` | 新增 Herb 后重新展开 |

删除的关系类型：`SAME_AS`。

关系唯一键：

- `HAS_SYMPTOM`：`(from_id, to_id)`。同一（证型，原子，role）来自多个指南时合并为一条，`guideline_id` 用 `|` 连接；role 冲突视为构建错误。
- `HAS_SYNDROME`：`(disease_id, syndrome_id)`。
- `APPROX_OF`：`(from_id, to_id)`。
- `RECOMMENDS`：`(from_id, to_id, guideline_id)`。

## 5. 数据文件

### 5.1 新增

| 文件 | 行粒度 | 字段 |
|---|---|---|
| `official/guideline/guideline_syndrome_nodes.csv` | 一行一个规范指南证型 | `syndrome_id, name, aliases, source_types, source_ids, scope_classes` |
| `official/guideline/guideline_syndrome_sources.csv` | 一行一个（规范证型，指南） | `syndrome_id, guideline_id, original_name, primary_text, secondary_text, tongue_text, note` |
| `curated/pending_review/guideline_syndrome_alias.csv` | 一行一个原文证型名 | `guideline_id, original_name, canonical_name, note, 复核状态, 复核意见` |
| `curated/pending_review/guideline_syndrome_similarity.csv` | 一行一个（指南证型，SoFDA 证型） | `syndrome_id, sofda_syndrome_id, sofda_syndrome_name, relation, confidence, basis, note, 复核状态, 复核意见` |
| `curated/pending_review/guideline_syndrome_symptoms.csv` | 一行一个（指南证型，原文片段，B 原子） | `syndrome_id, guideline_id, original_phrase, split_segment, b_atom, a_layer, role, basis, confidence, note, 复核状态, 复核意见` |
| `curated/pending_review/guideline_syndrome_formulas.csv` | 一行一个（指南证型，方名） | `syndrome_id, guideline_id, formula_name, formula_id, match_type, composition_text, composition_status, evidence_level, recommendation_level, note, 复核状态, 复核意见` |
| `curated/pending_review/guideline_formula_herbs.csv` | 一行一个（方剂，药味） | `formula_id, formula_name, herb_name, position, source_ids`；`composition_text` 存原文，本表存结构化药味，供 `CONTAINS` 构建使用 |

`relation` 枚举：`同义`、`高度近义`、`部分近似`、`不同`。只有前两种生成 `APPROX_OF`。

`match_type` 枚举：`exact`（方名精确匹配 SoFDA）、`alias`（人工确认异名）、`new`（新建 `FormulaG:` 节点）。

### 5.2 改造

`official/guideline/guideline_disease_syndrome.csv`：

- v1 字段：`guideline_id, western_disease, tcm_disease, syndrome_id, syndrome_guideline, sofda_syndrome, sofda_syndrome_id, mapping_layer, component_role, note, source_url`
- v2 字段：`disease_id, western_disease, tcm_disease, syndrome_id, guideline_id, source_text, note`
- 删除：`sofda_syndrome`、`sofda_syndrome_id`、`mapping_layer`、`component_role`
- `syndrome_id` 改为规范指南证型 ID；同一（病名，规范证型）只保留一行，多指南来源用 `guideline_id` 多值合并。

### 5.3 删除

- `curated/pending_review/guideline_mapping_deferred.csv`
- `curated/rejected/guideline_mapping_dropped.csv`

### 5.4 保留不动

- `curated/pending_review/guideline_disease_symptom.csv`（57 条，继续待复检）
- `curated/pending_review/symptom_unparsed_annotations.csv`（119 条，继续待复检）
- `symptom_review_queue*.csv`、`symptom_golden_50_draft.csv`（工作区记录，不入图）

## 6. 标注与复检

### 6.1 不再复检

- 旧 `sofda_syndrome_id` / `mapping_layer` / `component_role` 标注随字段删除，不再复检。
- `deferred` / `dropped` 两组记录随概念消失，不再复检。

### 6.2 新增待复检

| 表 | 复检内容 |
|---|---|
| `guideline_syndrome_alias.csv` | 括号变体归并是否正确；是否有该合未合、不该合却合的 |
| `guideline_syndrome_similarity.csv` | 每个指南证型与 SoFDA 证型的关系等级；重点复核标为 `同义` / `高度近义` 的条目，因为它们会直接生成 `APPROX_OF` |
| `guideline_syndrome_symptoms.csv` | 原文短语拆分粒度、B 原子命名、主症/次症/舌脉角色、A 层挂接 |
| `guideline_syndrome_formulas.csv` | 方名匹配类型（复用 / 别名 / 新建）、组成补摘、证据级别与推荐程度 |

### 6.3 复检后处理

- `同义` / `高度近义` 保留 → 生成 `APPROX_OF`；降级为 `部分近似` / `不同` → 删除边。
- 症状标注确认 → 生成 `HAS_SYMPTOM`。
- 方剂标注确认 → 生成 / 复用 `Formula` 节点与 `RECOMMENDS`、`CONTAINS` 边。
- 结论变化时直接改 curated 表并重跑构建，不做增量补丁。

## 7. 构建流程改造

`scripts/kg_build.py`：

1. 删除 `guideline_syndrome` 节点构建与 `NODE_FILES` / `NODE_ENDPOINTS` / `EDGE_FILES` 对应项。
2. `syndrome` 节点改为 SoFDA + 指南两组合并，新增 `source_type`、`source_ids`、`scope_classes` 字段。
3. 删除 `SAME_AS` 构建；`APPROX_OF` 改为只从相似度表读取 `同义` / `高度近义` 行。
4. `HAS_SYNDROME` 的目标改为指南 `Syndrome` 节点。
5. 新增指南 `HAS_SYMPTOM` 构建，带 `guideline_id`。
6. 新增指南 `RECOMMENDS` 构建，带 `guideline_id`、`evidence_level`、`recommendation_level`。
7. 新增指南方剂 `CONTAINS` 构建；方剂做 exact / alias / new 三路匹配。
8. `herb` 节点加入指南新药味，`source_type` / `source_ids` 区分；禁忌规则按新 Herb 集合重新展开。
9. `formula` 节点加入 `source_type`、`source_ids`、`composition_status`。
10. `BASELINE` 按新结构重算，首次构建后固化。

`scripts/kg_import_neo4j.py`：

- `EDGE_TYPES` 删除 `same_as`，其余不变。
- 约束覆盖新增字段（如有需要）。

## 8. 校验规则

- 指南 `Syndrome` 节点必须有 `source_type` 与 `source_ids`；SoFDA 节点 `source_type` 必须为 `sofda`。
- `APPROX_OF` 起点必须是指南证型、终点必须是 SoFDA 证型；`relation` 只能是 `同义` 或 `高度近义`。
- `HAS_SYNDROME` 终点必须是指南证型。
- 指南 `HAS_SYMPTOM` 的 `role` 只能是 `主症` / `次症` / `舌脉`，终点必须是已存在的 B 原子。
- 指南 `RECOMMENDS` 必须带 `guideline_id`。
- `composition_status=missing` 的方剂不得有 `CONTAINS` 边。
- 产物中不得出现 `GuidelineSyndrome` 节点与 `SAME_AS` 边。
- 所有构建产物按主键排序，重跑字节一致。

## 9. 验收标准

- `uv run pytest tests -q` 全部通过。
- `build/kg/` 重新生成，CSV 类型数、节点数、边数与 `BASELINE` 一致。
- `manifest.json` 的 `source_commit` 对应数据源提交，`git_dirty=false`。
- Neo4j 重新导入成功，回读节点/边计数与 manifest 一致。
- 抽查：随机 5 个指南证型节点，其来源字段、症状边、方剂边、`APPROX_OF` 边均可回溯到 curated 标注行。
- v1 标签保留；v2 完成后打 `v2` 标签。

## 10. 风险与不做的事

风险：

- 相似度标注量大（约 48 个指南证型 × 99 个 SoFDA 证型），需要先按语义候选筛选再标注，不能全量盲标。
- 后 9 个病种的症状、方剂、推荐等级都要回原文补摘，是主要人工成本。
- 指南同名方剂不等于同方（组成可能有差异），匹配必须人工确认，不能只靠方名。
- 新增 Herb 会改变禁忌规则基线，需要重新统计并更新测试与文档。
- 合方（如「痛泻要方合四逆散」）保留原方名整体建节点、组成合并，不强行拆分。

不做：

- 不改辨病/辨证打分算法、权重、阈值。
- 不补方剂功能主治、用法用量、来源等字段（此前研究已暂缓）。
- 不引入独立的 Guideline 来源节点，来源信息只放字段。
- 不引入弱近似边；弱近似只在标注表留档。

## 11. 执行顺序（结构先行）

1. **阶段一：结构与脚本**。新建两张 official 表骨架与四张 curated 标注表模板；改造 `kg_build.py` 与导入脚本；用现有 6 个指南的 39 个证型跑通节点、边、校验、导入。
2. **阶段二：原文补摘**。回 9 份指南/共识原文，补齐 36 个证型的症状与方剂组成；补齐前 6 个指南缺失的方剂组成。
3. **阶段三：全量标注**。异名归并、相似度、症状、方剂四类标注全部完成并进入待复检。
4. **阶段四：全量重建与验收**。重算基线、重建 `build/kg/`、导入 Neo4j、跑验收清单、打 `v2` 标签。
