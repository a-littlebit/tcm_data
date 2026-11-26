# 稳定数据表清单

本文只登记**稳定表**：`official/`（线上事实来源）与 `curated/`（人工记录，永不删除）。

不在本文范围：

- `generated/`：固定脚本产出，可重跑整表覆盖，随规则调整变化。
- `archive/`：历史快照，不参与构建与推理。
- `schema/`、`eval/`：目录已建，内容待定义。

目录分类规则见 [data-layout.md](data-layout.md)。行数为 2026-11-26 实测值，会随复核推进增长。

## 1. official/guideline

线上推理的事实来源，只读；修改须经 `curated/approved/` 晋升或重新生成。

| 文件 | 行数 | 用途 |
|---|---|---|
| `guideline_sources.csv` | 16 | 指南/共识来源登记，含版本、发布机构、URL、检索日期 |
| `guideline_disease_nodes.csv` | 19 | 病名节点，区分西医病与中医病名 |
| `guideline_disease_map.csv` | 19 | 西医病 → 中医病名的归属关系 |
| `guideline_disease_syndrome.csv` | 74 | **唯一事实来源**：指南病名 → SoFDA 证型边 |
| `disease_syndrome_runtime.csv` | 74 | 运行时视图，从事实来源筛选 `review_status=approved` 派生 |

### 事实来源：guideline_disease_syndrome.csv

一行是一条「指南病名 → SoFDA 证型」边。

- `mapping_layer`：`L1_exact` / `L1_near` / `L2_composite`，表示证据强度，属主观标注。
- `review_status`：`approved` 为启用；`deferred`、`dropped` 不在本表（分别见 `curated/`）。
- `in_main_37`：目标证型是否属于脾胃主流程 37 证型。
- `source_url`：可回溯到指南原文。
- 当前分布：`L1_exact 17`、`L1_near 43`、`L2_composite 7`，覆盖 19/37 主流程证型。

### 派生视图：disease_syndrome_runtime.csv

- **不手工编辑**，由 `scripts/build_guideline_chain.py` 从事实来源生成。
- 只含 `approved` 边；字段裁掉了原文备注与来源 URL，供推理直接读取。
- 与事实来源同步更新；两者行数一致是预期状态。

## 2. curated

人工标注、权威原文转述与复核记录，不可重跑，任何情况下不删除。

### pending_review

| 文件 | 行数 | 用途 |
|---|---|---|
| `guideline_disease_symptom.csv` | 57 | 指南病名 → A 层主症映射，`needs_review=1` |
| `guideline_mapping_deferred.csv` | 8 | 证据不足、暂不启用的病名→证型边 |
| `symptom_review_queue.csv` | 259 | 症状短语全量复核队列 |
| `symptom_review_queue_core.csv` | 137 | 核心症状复核队列（旧版） |
| `symptom_review_queue_core_v2.csv` | 137 | 核心症状复核队列修订版，当前以此为准 |
| `symptom_golden_50_draft.csv` | 50 | 症状归一化黄金集草稿 |
| `symptom_unparsed_annotations.csv` | 119 | 25 条未解析长短语的拆原子标注，待人工复检 |

### rejected

| 文件 | 行数 | 用途 |
|---|---|---|
| `guideline_mapping_dropped.csv` | 8 | 复核不通过的病名→证型边，保留原因备查 |

## 3. 使用约定

- 推理只读 `official/guideline/`；`curated/` 是复核工作区，不直接进入推理。
- 晋升路径：`curated/pending_review/` → 人工复核 → `curated/approved/` → `official/`。
- `curated/approved/` 暂为空；当前正式映射已由 `official/guideline/guideline_disease_syndrome.csv` 承载。
- 未解析短语的拆原子标注在 `curated/pending_review/symptom_unparsed_annotations.csv`，复核通过后作为 `symptom_atomic_draft.csv` 的覆盖层使用，不直接改 generated 表。
- 删除限制：`generated/` 可删可覆盖；`official/`、`curated/`、`raw/` 不删除。
