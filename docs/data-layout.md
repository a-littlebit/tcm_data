# 数据目录分层

本文件只描述数据目录的**类别与规则**，不逐表描述。具体表的字段和用途由各自的构建脚本或算法文档负责。

## 1. 分类原则

数据按两个轴分类：

- **用途轴**：`official`（正式知识）、`eval`（评测）、`schema`（结构定义）
- **生命周期轴**：`raw` → `generated` → `curated` → `official` → `archive`

`kg_build` 不单独作为数据目录。它是 `official + generated` 的派生视图，随知识图谱 schema 和推理算法变化，放在算法层文档中描述。

稳定表的逐表清单见 [data-inventory.md](data-inventory.md)。

## 2. 目标目录

```
data/
├── raw/                 原始下载，只读
├── generated/           固定算法产出，可重跑
├── curated/             人工标注/权威转述，不可重跑
│   ├── pending_review/
│   ├── approved/
│   └── rejected/
├── official/            正式知识，线上推理的事实来源
├── eval/                评测集
├── schema/              节点、关系、字段定义
└── archive/             被取代版本与历史快照
```

## 3. 各类别规则

### raw

- 原始下载的 PDF、HTML、表格、压缩包等。
- **只读**，不手工修改。
- 需要记录来源、版本、下载日期。

### generated

- 由固定脚本从 `raw` 清洗、拆分、归一化得到。
- **可重跑、可重建**。
- 知识图谱最小化后，只允许删除本目录中已被最小副本取代的表。
- 删除前应在 `archive/` 留一份快照。

### curated

- 人工标注、权威原文转述、复核记录。
- **不可重跑**，删了就没了。
- 按复核状态分三态：
  - `pending_review/`：待复核
  - `approved/`：已复核，可晋升到 `official/`
  - `rejected/`：复核不通过，保留原因
- **任何情况下不删除**。

### official

- 线上推理和正式知识使用的数据。
- **只读**，由 `curated/approved/` 或 `generated/` 晋升而来。
- 每个正式包应带 `review_status` 和来源字段。
- 当前指南正式包位于 `data/official/guideline/`。

### eval

- 评测用数据集，例如 TCM-SD 留出集、TCWMSDT 医案。
- 不参与知识构建，不作为推理事实来源。

### schema

- 节点类型、关系类型、字段约束、ID 规则。
- 知识图谱最小化和建图脚本都依赖本目录。
- schema 未定之前，不做数据最小化。

### archive

- 被取代的版本、历史快照、废弃表。
- 不参与构建和推理。
- 最小化、重构、schema 升级前，先在此留快照。

## 4. 删除与晋升规则

| 操作 | 允许对象 | 禁止对象 |
|---|---|---|
| 删除 | `generated/` 中可重跑的表 | `curated/`、`official/`、`raw/` |
| 覆盖 | `generated/`、`official/`（重新生成/晋升） | `curated/approved/`（只追加版本） |
| 归档 | 旧 `official/`、旧 `generated/` | 无 |
| 晋升 | `curated/approved/` → `official/` | `pending_review/` 直接进 `official/` |

## 5. kg_build 的定位

`kg_build` 不作为数据目录保存，原因：

- 它的内容完全来自 `official/` 和 `generated/`；
- 它会随 schema、算法、最小化策略频繁变化；
- 保存一份静态副本容易与事实来源漂移。

建图时由脚本生成 `kg_build` 视图即可。它的节点、边、最小化规则放在算法层文档中描述，不进入本数据清单。

## 6. 当前迁移状态

已按本文件完成迁移，`data/processed/` 已删除：

- `data/raw/`：原始数据，只读。
- `data/generated/`：`sofda/`、`symptom/`、`formula/`、`contraindication/`、`guideline/audit/`，均由固定脚本产出。
- `data/curated/`：`pending_review/`（A 层病名症状、deferred 映射、症状复核队列）、`rejected/`（dropped 映射）。
- `data/official/guideline/`：指南正式包与 `disease_syndrome_runtime.csv` 运行时视图。
- `data/archive/`：历史版本与废弃派生表。
- `data/eval/`、`data/schema/`：已建空目录，待填充。

`data/curated/approved/` 暂未使用：当前正式映射由 `official/guideline/guideline_disease_syndrome.csv` 承载；后续人工复核通过的数据再按此目录晋升。

迁移未做表级最小化；schema 确定后再处理。
