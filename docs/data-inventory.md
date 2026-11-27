# 稳定数据表清单

本文只登记**稳定表**：`official/`（线上事实来源）与 `curated/`（人工记录，永不删除）。

不在本文范围：

- `generated/`：固定脚本产出，可重跑整表覆盖，随规则调整变化。
- `archive/`：历史快照，不参与构建与推理。
- `schema/`、`eval/`：目录已建，内容待定义。

目录分类规则见 [data-layout.md](data-layout.md)。行数为 2026-11-27 实测值，会随复核推进增长。

## 1. official/guideline

线上推理的事实来源，只读；修改须经 `curated/approved/` 晋升或重新生成。

| 文件 | 行数 | 用途 |
|---|---|---|
| `guideline_sources.csv` | 16 | 指南/共识来源登记，含版本、发布机构、URL、检索日期 |
| `guideline_disease_nodes.csv` | 19 | 病名节点，区分西医病与中医病名 |
| `guideline_disease_map.csv` | 19 | 西医病 → 中医病名的归属关系 |
| `guideline_syndrome_nodes.csv` | 55 | 指南证型规范节点，含来源类型、来源 ID、所属病名 |
| `guideline_syndrome_sources.csv` | 98 | 每个（指南，证型）的原文主症/次症/舌脉 |
| `guideline_disease_syndrome.csv` | 97 | 病名 → 指南证型边 |

### 事实来源：guideline_syndrome_nodes.csv / sources.csv

- `guideline_syndrome_nodes.csv`：一行一个规范证型，`syndrome_id` 形如 `SyndromeG:肝胃不和证`；`source_types`、`source_ids` 用 `|` 分隔，支持同名证型跨指南多来源。
- `guideline_syndrome_sources.csv`：一行一个（指南，证型），保存原文三段症状，供症状归一标注与复核回溯。
- `guideline_disease_syndrome.csv`：一行一个（病名，指南证型）；同名证型跨指南合并，`guideline_id` 多值 `|` 分隔。
- `disease_syndrome_runtime.csv` 为 v1 遗留，v2 构建不再读取。

## 2. curated

人工标注、权威原文转述与复核记录，不可重跑，任何情况下不删除。

### pending_review

| 文件 | 行数 | 用途 |
|---|---|---|
| `guideline_disease_symptom.csv` | 57 | 指南病名 → A 层主症映射，`needs_review=1` |
| `guideline_syndrome_alias.csv` | 3 | 指南证型括号变体归并 |
| `guideline_syndrome_similarity.csv` | 30 | 指南证型 → SoFDA 证型同义/高度近义标注，仅前两档建 `APPROX_OF` |
| `guideline_syndrome_symptoms.csv` | 855 | 指南证型 → B 层原子归一，含主症/次症/舌脉角色 |
| `guideline_symptom_atom_additions.csv` | 121 | 指南原文归一后新增的 B 层原子，待复检 |
| `guideline_syndrome_formulas.csv` | 110 | 指南证型 → 方剂推荐，含匹配方式与证据/推荐等级 |
| `guideline_formula_herbs.csv` | 572 | 指南方剂的药味组成，供 `CONTAINS` 构建 |
| `guideline_formula_info_web.csv` | 62 | 指南推荐方剂的功能主治、组成、用法、文献来源及证据链接，待复核 |
| `symptom_review_queue.csv` | 259 | 症状短语全量复核队列 |
| `symptom_review_queue_core.csv` | 137 | 核心症状复核队列（旧版） |
| `symptom_review_queue_core_v2.csv` | 137 | 核心症状复核队列修订版，当前以此为准 |
| `symptom_golden_50_draft.csv` | 50 | 症状归一化黄金集草稿 |
| `symptom_unparsed_annotations.csv` | 119 | 25 条未解析长短语的拆原子标注，待人工复检 |

### rejected

v2 起 `guideline_mapping_dropped.csv` 已删除；原 8 条记录可从 `v1` 标签回溯。当前目录为空。

## 3. 使用约定

- 推理读 `official/guideline/` 与 `build/kg/`；`curated/` 是复核工作区。
- 晋升路径：`curated/pending_review/` → 人工复核 → `curated/approved/` → `official/`。
- `curated/approved/` 仍为空；当前正式数据由 `official/guideline/` 承载。
- v2 起指南证型直接作为 `Syndrome` 节点入图，不再有 `GuidelineSyndrome` 节点与 `SAME_AS` 边。
- 未解析短语的拆原子标注在 `curated/pending_review/symptom_unparsed_annotations.csv`，复核通过后作为 `symptom_atomic_draft.csv` 的覆盖层使用，不直接改 generated 表。
- 删除限制：`generated/` 可删可覆盖；`official/`、`curated/`、`raw/` 不删除。
