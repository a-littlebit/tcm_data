# 中医脾胃专病知识图谱（数据与离线构建）

面向中医脾胃专病辅助诊疗的知识图谱数据仓库，负责把 SoFDA 脾胃证候子图、15 个病种的指南/共识链路、症状归一结果、方剂与中药禁忌规则整合为可复现的最小数据包，并导入 Neo4j 供线上辨证推理使用。

> 本项目用于比赛与科研演示，不用于临床诊断。图谱中的证型、方剂与禁忌信息均需由执业中医师复核后使用。

当前图谱规模：**2107 个节点、6620 条边**，对应版本标签 `v2`。

---

## 1. 范围与边界

**入图**

- SoFDA 脾胃相关证候子图中的 99 个证型。
- 15 个脾胃病种对应的 19 个病名节点（8 个西医病名 + 11 个中医病名）。
- 55 个指南/共识证型，统一建为 `Syndrome` 节点，通过 `source_type` 与 SoFDA 证型区分。
- 14 个 A 层核心主症、901 个 B 层原子（症状 763、舌象 77、脉象 61）。
- 391 首方剂、615 味中药、13 条药对禁忌规则。

**不入图**

- 患者、会话、随访数据。
- 全量 319 个 SoFDA 证型与多科室扩展。
- 方剂随证加减。剂量与煎服法只作为 `Formula.ingredient` / `Formula.usage` 的原文文本保留，不做结构化拆解。
- 复核状态（只保留在 `data/curated/`）。
- 推理权重与打分参数（放在算法层，不写入图）。

---

## 2. 环境与依赖

| 项 | 版本/说明 |
|---|---|
| Python | 3.13（见 `.python-version`，`pyproject.toml` 要求 `>=3.13`） |
| 包管理 | [uv](https://docs.astral.sh/uv/) |
| Neo4j 驱动 | `neo4j>=4.4,<5` |
| 本地 Neo4j | 4.2.1（Bolt 3.0）。不要传 `database` 参数，否则连接失败 |
| 测试 | `pytest`（dev 依赖） |

构建脚本只依赖 Python 标准库，不联网、不依赖 Neo4j。Neo4j 驱动只在导入阶段使用。

```bash
uv sync
```

---

## 3. 快速开始

```bash
# 1. 生成最小构建数据包 build/kg
uv run python scripts/kg_build.py

# 2. 只检查输入与导入计划，不连库
uv run python scripts/kg_import_neo4j.py --dry-run

# 3. 导入 Neo4j（会清空当前数据库）
#    PowerShell
$env:NEO4J_PASSWORD = "your-password"
#    Bash
#    export NEO4J_PASSWORD=your-password
uv run python scripts/kg_import_neo4j.py --wipe

# 4. 运行测试
uv run pytest
```

当前测试结果：**36 passed**。设置 `NEO4J_PASSWORD` 后，导入测试会真实连库；未设置时自动跳过。

---

## 4. 目录结构

```text
.
├── build/
│   └── kg/                       最小构建数据包（已提交）
│       ├── nodes_*.csv           7 类节点
│       ├── edges_*.csv           9 类关系
│       ├── manifest.json         构建元信息 + 文件 SHA256 + 计数
│       └── validation.json       校验结果、基线与 delta
├── data/
│   ├── raw/                      原始下载，只读，未提交（.gitignore）
│   ├── generated/                固定脚本产出的派生表，可重跑
│   │   ├── sofda/                SoFDA 脾胃子图
│   │   ├── symptom/              A/B 层症状、原子、投影、舌象脉象清单
│   │   ├── formula/              方剂、药味、证型-方剂、方剂-药味
│   │   ├── contraindication/     禁忌规则、药味别名
│   │   └── guideline/audit/      指南链路审计表（不入图）
│   ├── curated/                  人工标注与复核记录，不可重跑
│   │   ├── pending_review/       待复检
│   │   ├── approved/             已复检（当前为空）
│   │   └── rejected/             复检不通过（当前为空）
│   ├── official/                 正式知识，线上推理事实来源
│   │   └── guideline/            指南/共识正式包
│   ├── eval/                     评测集（待填充）
│   ├── schema/                   节点/关系/字段定义（待填充）
│   └── archive/                  历史版本与废弃快照
├── docs/                         设计与数据说明
├── scripts/                      构建、导入、导出、校验脚本
├── tests/                        pytest 测试
├── pyproject.toml
└── README.md
```

数据分层规则详见 [docs/data-layout.md](docs/data-layout.md)，稳定表逐表清单见 [docs/data-inventory.md](docs/data-inventory.md)。

### 4.1 脚本

| 脚本 | 职责 |
|---|---|
| `scripts/kg_common.py` | 路径、CSV 读写、哈希、原子替换目录 |
| `scripts/kg_build.py` | 读源表、建节点与边、校验、写出 `build/kg/` |
| `scripts/kg_import_neo4j.py` | 清库、建约束、批量导入、回读校验 |
| `scripts/export_tongue_pulse_atoms.py` | 导出全部舌象/脉象原子清单 |
| `scripts/migrate_guideline_v2.py` | 生成/迁移指南 v2 输入表（`official/` + `curated/`） |
| `scripts/check_guideline_v2_tables.py` | 检查指南 v2 输入表字段、来源与引用完整性 |

---

## 5. 图谱 Schema

### 5.1 节点（7 类，2107 个）

| Label | 文件 | 主键 | 字段 | 数量 | 示例 |
|---|---|---|---|---|---|
| `ASymptom` | `nodes_asymptom.csv` | `id` | `id, name, category` | 14 | `A:胃脘疼痛` |
| `BSymptom` | `nodes_bsymptom.csv` | `id` | `id, name, category, source_layer` | 901 | `B:舌淡苔薄白`、`B:脉沉细弱` |
| `Disease` | `nodes_disease.csv` | `id` | `id, name, type` | 19 | `DIS-T-WT`、`DIS-W-FD` |
| `Syndrome` | `nodes_syndrome.csv` | `id` | `id, name, aliases, location_pattern, nature_pattern, scope_classes, is_core, source_type, source_ids` | 154 | `Syndrome213`、`SyndromeG:肝胃不和证` |
| `Formula` | `nodes_formula.csv` | `id` | `id, name, dosage_form, formula_type, composition_status, function, ingredient, usage, source, source_url` | 391 | `Formula388`、`FormulaG:...` |
| `Herb` | `nodes_herb.csv` | `id` | `id, name, ingredient_type, aliases, pregnancy_use, toxicity, contraindication_source, contraindication_note, source_type, source_ids` | 615 | `H:桂枝` |
| `ContraindicationRule` | `nodes_contraindication_rule.csv` | `id` | `id, type, herb_a, herb_b, severity, source, note` | 13 | `CR001` |

节点构成：

- `Syndrome`：99 个 SoFDA 证型 + 55 个指南/共识证型。
- `Formula`：341 首 SoFDA 方剂 + 50 首指南新建方剂；389 首组成完整，2 首原文缺组成（`composition_status=missing`）。
- `Herb`：591 味 SoFDA 药味 + 24 味指南新增药味。
- `BSymptom`：症状 763、舌象 77、脉象 61。
- `Disease`：中医病名 11、西医病名 8。
- `ContraindicationRule`：十八反 7 条、十九畏 6 条。

### 5.2 关系（9 类，6620 条）

| 类型 | 方向 | 文件 | 字段 | 数量 |
|---|---|---|---|---|
| `PROJECTS_TO` | B → A | `edges_projects_to.csv` | `from_id, to_id, basis, origin` | 81 |
| `HAS_SYMPTOM` | Syndrome → B | `edges_has_symptom.csv` | `from_id, to_id, role, evidence_phrase, guideline_id` | 2151 |
| `HAS_MANIFESTATION` | Disease → A | `edges_has_manifestation.csv` | `from_id, to_id, guideline_id, evidence_phrases` | 43 |
| `HAS_SYNDROME` | Disease → 指南 Syndrome | `edges_has_syndrome.csv` | `from_id, to_id` | 97 |
| `APPROX_OF` | 指南 Syndrome → SoFDA Syndrome | `edges_approx_of.csv` | `from_id, to_id, relation, confidence, basis, source_ids` | 30 |
| `TCM_NAME_OF` | Disease → Disease | `edges_tcm_name_of.csv` | `from_id, to_id, subtype` | 19 |
| `RECOMMENDS` | Syndrome → Formula | `edges_recommends.csv` | `from_id, to_id, source, ambiguous_name, guideline_id, evidence_level, recommendation_level, note` | 479 |
| `CONTAINS` | Formula → Herb | `edges_contains.csv` | `from_id, to_id, position, ingredient_type` | 3667 |
| `HAS_HERB` | ContraindicationRule → Herb | `edges_has_herb.csv` | `from_id, to_id, side, category` | 53 |

### 5.3 关键约定

**ID 规则**

- A 层：`A:<名称>`；B 层：`B:<名称>`；中药：`H:<药名>`。
- SoFDA 证型、方剂沿用源表 ID（如 `Syndrome213`、`Formula388`）。
- 指南证型：`SyndromeG:<规范名>`；指南新建方剂：`FormulaG:<方名>`。

**两类 Syndrome 的区分**

| 字段 | SoFDA 证型 | 指南/共识证型 |
|---|---|---|
| `source_type` | `sofda` | `guideline` / `consensus` / `standard`，多来源用 `|` 连接 |
| `source_ids` | `SoFDA` | 指南 ID，多值用 `|` 连接 |
| `location_pattern` / `nature_pattern` | 病位/病性证素 | 空，需通过 `APPROX_OF` 间接获取 |
| `is_core` | 0/1 | 空 |

`source_type` 是多值字段，查询时必须按 `|` 拆分后判断，不要直接做字符串相等比较。

**Formula 的 `source`**

- `source` 存文献来源（如《伤寒论》《温病条辨》），不再写 `SoFDA` 或指南 ID。
- `source_url` 存证据链接：来自 web_2025 的统一为 `https://www.zhongyiku.cn/recipes`，单独检索的保留实际来源页面。
- 当前 62 首被指南证型推荐的方剂已补齐 `function`、`ingredient`、`usage`、`source`、`source_url`；其余 SoFDA 方剂这些字段为空。
- 数据来源追踪仍可由 ID 前缀（`Formula` / `FormulaG:`）和 `RECOMMENDS.guideline_id` 还原。

**B 层原子的 `source_layer`**

- `main`：主干脾胃证候中出现。
- `classical`：伤寒等经典证候中出现。
- `guideline`：指南原文归一后新增。
- `excluded`：跨系统噪声标记。节点与边**保留在图里**，由推理算法层过滤，不在数据层裁剪。

**关系语义**

- `HAS_SYMPTOM.role` 取 `主症` / `次症` / `舌脉`；指南证型的边必须带 `guideline_id`。
- `HAS_SYNDROME` 只连指南证型，不连 SoFDA 证型。
- `APPROX_OF` 只保留 `同义` 与 `高度近义`；`部分近似` / `不同` 不建边，`APPROX_OF` 不代表等效。
- `RECOMMENDS` 唯一键是 `(from_id, to_id, guideline_id)`，指南边携带证据级别与推荐程度。
- `CONTAINS.position` 按方剂重排为从 1 开始的连续序号。
- 药对禁忌用 `ContraindicationRule` 节点，`HAS_HERB` 边用 `side`（A/B）区分两侧、`category` 保存原始类别名；单药禁忌直接写 `Herb.pregnancy_use`、`Herb.toxicity` 等属性，不建规则节点。

**CSV 约定**

- UTF-8 BOM、逗号分隔、LF 换行、空值为空字符串。
- 所有 CSV 按主键排序，同一输入重跑字节一致。
- 多值分隔符按表约定：`source_type`、`source_ids` 用 `|`；`Syndrome.aliases` 用 `、`；`Herb.aliases`、`evidence_phrases`、`contraindication_source/note` 用 `；`。
- 边文件没有独立 ID，唯一键用于构建校验；Neo4j 关系不需要 ID。
- 图中不存 `review_status`。

---

## 6. 离线构建：`scripts/kg_build.py`

### 6.1 输入源表

构建只读以下目录，任一文件缺失或解析失败即退出。

| 来源 | 文件 | 用途 |
|---|---|---|
| `generated/sofda/` | `spleen_stomach_subgraph_v2.csv` | 99 个 SoFDA 证型 |
| `generated/symptom/` | `a_layer_categories.csv` | 14 个 A 层主症 |
| | `symptom_atomic_index.csv` | A 投影与来源分层参考 |
| | `b_to_a_projection.csv` | B→A 投影依据 |
| | `symptom_phrases.csv` | 证型-症状原文短语 |
| | `symptom_atomic_draft.csv` | B 原子拆分结果与伪原子标记 |
| `curated/pending_review/` | `symptom_unparsed_annotations.csv` | 未解析短语的人工拆原子标注 |
| `official/guideline/` | `guideline_disease_nodes.csv` | 19 个病名 |
| | `guideline_disease_map.csv` | 西医病名 → 中医病名 |
| | `guideline_disease_syndrome.csv` | 病名 → 指南证型 |
| | `guideline_syndrome_nodes.csv` | 55 个规范指南证型 |
| `curated/pending_review/` | `guideline_disease_symptom.csv` | 病名 → A 层主症 |
| | `guideline_syndrome_similarity.csv` | 指南证型 → SoFDA 证型近似标注 |
| | `guideline_syndrome_symptoms.csv` | 指南证型 → B 原子 |
| | `guideline_symptom_atom_additions.csv` | 指南新增 B 原子 |
| | `guideline_syndrome_formulas.csv` | 指南证型 → 方剂 |
| | `guideline_formula_herbs.csv` | 指南方剂 → 药味 |
| | `guideline_formula_info_web.csv` | 62 首指南推荐方剂的功能主治、组成、用法、文献来源及证据链接 |
| `generated/formula/` | `nodes_formula.csv`、`nodes_herb.csv` | 方剂、药味节点 |
| | `edges_syndrome_formula.csv`、`edges_formula_herb.csv` | 证型-方剂、方剂-药味 |
| `generated/contraindication/` | `herb_contraindication.csv`、`herb_alias.csv` | 禁忌规则、药味别名 |

说明：

- `data/raw/` 不参与构建，也不需要提交；源表已经落在 `generated/`、`official/`、`curated/`。
- `official/guideline/disease_syndrome_runtime.csv` 是 v1 遗留视图，v2 构建不读取。
- `generated/symptom/symptom_atomic_inventory.csv` 是 draft 的派生汇总，不作为事实来源。

### 6.2 构建流程

1. 读取全部源表。
2. 构建节点：A/B、病名、证型、方剂、药味、禁忌规则。
3. 构建边：9 类关系，去重并合并 `guideline_id`。
4. 应用排除集：伪原子、已删除映射、全量证型、旧 TCM-SD 数据。
5. 校验（见 6.4）。
6. 写入 `build/kg.tmp/`，全部通过后再原子替换 `build/kg/`；失败不会留下半成品。

### 6.3 命令与产物

```bash
uv run python scripts/kg_build.py
# 指定输出目录
uv run python scripts/kg_build.py --out build/kg
```

产物：

```text
build/kg/
├── nodes_asymptom.csv
├── nodes_bsymptom.csv
├── nodes_disease.csv
├── nodes_syndrome.csv
├── nodes_formula.csv
├── nodes_herb.csv
├── nodes_contraindication_rule.csv
├── edges_projects_to.csv
├── edges_has_symptom.csv
├── edges_has_manifestation.csv
├── edges_has_syndrome.csv
├── edges_approx_of.csv
├── edges_tcm_name_of.csv
├── edges_recommends.csv
├── edges_contains.csv
├── edges_has_herb.csv
├── manifest.json
└── validation.json
```

- `manifest.json`：生成时间、源码 commit、`git_dirty`、Python 版本、分类计数、基线 delta、每个 CSV 的行数与 SHA256。
- `validation.json`：校验结果、实际计数、与基线的差值。

### 6.4 校验规则

硬失败（任意一条不通过即构建失败）：

- 节点 `id` 唯一、边唯一键不重复。
- 所有边两端节点必须存在。
- 99 个 SoFDA 证型每个至少 1 条 `HAS_SYMPTOM`、至少 1 条 `RECOMMENDS`。
- 每个 B 原子最多 1 条 `PROJECTS_TO`。
- `HAS_SYMPTOM.role` 合法，`evidence_phrase` 非空；指南证型的症状边必须带 `guideline_id`。
- 方剂必须有组成边；`composition_status=missing` 的方剂不得有 `CONTAINS`。
- 药对禁忌类型只能是十八反/十九畏，且 `HAS_HERB` 必须同时连到 A、B 两侧。
- `Herb.pregnancy_use`、`Herb.toxicity` 取值合法。
- `APPROX_OF` 起点必须是指南证型、终点必须是 SoFDA 证型，关系等级只能是同义/高度近义。
- A 层 14 个、SoFDA 证型 99 个、病名 19 个。

警告不失败：

- 实际计数与 `BASELINE` 不一致时，写入 `validation.json` 的 `delta` 并打印警告，构建继续。复检导致计数变化时，应同步更新 `BASELINE` 与测试断言。

### 6.5 可重复性

- 输入相同、ID 规则固定、排序固定时，16 个 CSV 字节一致。
- `manifest.json` 含时间戳，重新构建后自身会变化。
- `git_dirty()` 忽略 `build/` 路径，避免构建产物本身把工作区标记为脏。
- 完整复检后的标准动作：修改 `data/curated/` → 重跑 `kg_build.py` → 需要时重跑导入。图谱整体覆盖，不做图内增量补丁。

### 6.6 指南 v2 输入表的生成

指南/共识的 `official/` 与 `curated/` 输入表由迁移脚本生成：

```bash
uv run python scripts/migrate_guideline_v2.py
uv run python scripts/check_guideline_v2_tables.py
```

然后重新执行 `uv run python scripts/kg_build.py`。`migrate_guideline_v2.py` 只应在指南正式包需要重建时运行，日常图谱构建不需要它。

### 6.7 最小数据文件怎么生成

所谓“最小数据文件”就是 `build/kg/` 下的 16 个 CSV。生成方式：

```bash
uv sync
uv run python scripts/kg_build.py
```

这一步不依赖 `data/raw/`、不联网、不连数据库；只要仓库中的 `data/generated/`、`data/official/`、`data/curated/` 完整，就能从零重建。生成后可直接用于 Neo4j 导入，也可以单独分发这 16 个 CSV。

---

## 7. Neo4j 导入：`scripts/kg_import_neo4j.py`

### 7.1 环境变量

| 变量 | 默认值 | 说明 |
|---|---|---|
| `NEO4J_URI` | `bolt://localhost:7687` | 连接地址 |
| `NEO4J_USER` | `neo4j` | 用户名 |
| `NEO4J_PASSWORD` | 无 | **必填**，缺失直接退出（退出码 2） |
| `NEO4J_DATABASE` | 无 | 可选。Neo4j 4.2.1 不支持 database 选择，保持不设置 |

### 7.2 命令

```powershell
$env:NEO4J_URI = "bolt://localhost:7687"
$env:NEO4J_USER = "neo4j"
$env:NEO4J_PASSWORD = "your-password"

# 只读校验，不连库
uv run python scripts/kg_import_neo4j.py --dry-run

# 清空当前库后导入
uv run python scripts/kg_import_neo4j.py --wipe

# 指定构建目录与批大小
uv run python scripts/kg_import_neo4j.py --build build/kg --batch-size 500
```

Bash 下把环境变量改成 `export NEO4J_PASSWORD=...`。

### 7.3 执行顺序

1. 读取 `build/kg/manifest.json` 与 16 个 CSV，检查文件齐全、行数与 manifest 一致。
2. 连接并认证；失败退出，不清库。
3. `--wipe` 时执行 `MATCH (n) DETACH DELETE n`；不带 `--wipe` 且库非空则退出。
4. 为 7 类节点建立 `id` 唯一约束。
5. 按批 `UNWIND` 导入节点。
6. 按批 `UNWIND` 导入关系，端点用 `MATCH (a:Label {id: ...})`。
7. 回读各 Label 与关系类型的计数，与 manifest 对比；不一致则退出非零。

### 7.4 注意事项

- `--wipe` 会清空**当前数据库的所有节点**，不只是本图谱的标签；生产库慎用。
- 导入使用 `CREATE`，不是 `MERGE`，因此必须空库或 `--wipe`。
- 导入不是原子事务；中途失败请重跑 `--wipe`。
- `is_core`、`position`、`ambiguous_name` 会转整数，空字符串转 `null`。
- Neo4j 4.2.1 与高版本驱动的 bookmark 格式不兼容，驱动固定在 `neo4j>=4.4,<5`，且不要传 `database` 参数。

---

## 8. 舌象 / 脉象原子数据文件

文件：[`data/generated/symptom/tongue_pulse_atoms.csv`](data/generated/symptom/tongue_pulse_atoms.csv)

| 项 | 值 |
|---|---|
| 行数 | 138 |
| 构成 | 舌象 77、脉象 61 |
| 字段 | `原子ID`、`原子名称`、`类别`、`来源分层` |
| 排序 | 舌象在前、脉象在后，组内按 `原子ID` 排序 |
| 事实来源 | `build/kg/nodes_bsymptom.csv`，即图谱实际使用的 B 层原子 |

来源分层分布：

- 舌象：main 42、classical 17、excluded 10、guideline 8。
- 脉象：main 30、classical 19、excluded 10、guideline 2。

重新生成：

```bash
uv run python scripts/kg_build.py                  # 先确保 build/kg 是最新的
uv run python scripts/export_tongue_pulse_atoms.py
```

说明：

- 该文件是 `generated/` 下的可重跑派生清单，不是人工标注表。
- 使用 `build/kg/nodes_bsymptom.csv` 而不是 `symptom_atomic_index.csv`，因为后者只覆盖早期 410 个原子，图谱里还包含指南新增与人工标注原子。
- `excluded` 分层原子同样保留在清单里，与图谱“标记保留、算法过滤”的策略一致。
- 该文件可直接作为舌象/脉象识别模型输出与图谱原子映射的基准表：模型能覆盖的标签做映射，覆盖不了的标“模型不支持，请医生判断”。

---

## 9. 数据分层与修改规则

| 目录 | 定位 | 是否可重跑 | 修改方式 |
|---|---|---|---|
| `raw/` | 原始下载 | 否 | 只读，记录来源与日期 |
| `generated/` | 固定脚本派生表 | 是 | 重跑脚本覆盖，不手工改 |
| `curated/` | 人工标注、权威转述、复核记录 | 否 | 按 `pending_review → approved/rejected` 流转 |
| `official/` | 正式知识、线上事实来源 | 否 | 由 `curated/approved/` 或 `generated/` 晋升 |
| `eval/` | 评测集 | 否 | 不参与构建 |
| `schema/` | 节点/关系/字段定义 | 否 | 结构变更前先归档 |
| `archive/` | 历史快照 | 否 | 只追加 |

原则：

- `curated/` 任何情况下不删除；`generated/` 可重跑覆盖。
- 图谱不存复核状态，复核只在 `data/curated/` 进行。
- 复检导致计数变化时，重跑构建并检查 `validation.json` 的 `delta`。
- 每次只提交本任务相关文件，避免把无关改动一并提交。

---

## 10. 测试

```bash
uv run pytest
```

| 文件 | 覆盖内容 |
|---|---|
| `tests/test_kg_build.py` | 节点/边计数、核心集合、指南证型来源、禁忌规则、校验失败路径、构建可重复性 |
| `tests/test_kg_import.py` | manifest 与 CSV 一致性、dry-run、缺失密码、真实导入回读（需 `NEO4J_PASSWORD`） |
| `tests/test_kg_common.py` | CSV 编码、哈希、目录原子替换 |
| `tests/test_guideline_v2_tables.py` | 指南 v2 输入表字段、来源覆盖、ID 前缀 |

当前：36 passed。设置 `NEO4J_PASSWORD` 后导入测试会真实执行；未设置时自动跳过。

---

## 11. 文档索引

| 文档 | 内容 |
|---|---|
| [docs/data-layout.md](docs/data-layout.md) | 数据目录分层与删除/晋升规则 |
| [docs/data-inventory.md](docs/data-inventory.md) | `official/`、`curated/` 稳定表逐表清单 |
| [docs/superpowers/specs/2026-11-27-kg-offline-pipeline-design.md](docs/superpowers/specs/2026-11-27-kg-offline-pipeline-design.md) | 离线构建与导入的原始设计 |
| [docs/superpowers/specs/2026-11-27-kg-guideline-syndrome-v2-design.md](docs/superpowers/specs/2026-11-27-kg-guideline-syndrome-v2-design.md) | 指南证型入图 v2 设计 |
| [docs/superpowers/plans/2026-11-27-kg-offline-pipeline.md](docs/superpowers/plans/2026-11-27-kg-offline-pipeline.md) | 离线构建实施计划 |
| [docs/superpowers/plans/2026-11-27-kg-guideline-syndrome-v2.md](docs/superpowers/plans/2026-11-27-kg-guideline-syndrome-v2.md) | v2 改造实施计划 |
| [docs/guideline-v2-review-checklist.md](docs/guideline-v2-review-checklist.md) | 指南 v2 抽检清单 |
| [docs/guideline-v2-symptom-recheck.md](docs/guideline-v2-symptom-recheck.md) | 55 个指南证型原文与原子对照复检文件 |

---

## 12. 已知限制

- 55 个指南证型的症状归一、30 条证型相似度、110 条方剂推荐、121 个新增原子仍在 `pending_review/`，完整复检安排在初赛结束后。
- 2 首指南方剂原文未给组成（`composition_status=missing`），不建 `CONTAINS` 边。
- 62 首指南推荐方剂已补 `function`、`ingredient`、`usage`、`source`；其余 329 首 SoFDA 方剂为空。`正气天香散`、`润肠丸` 为低置信，需复核。
- `Herb.pregnancy_use`、`Herb.toxicity` 只覆盖经典高风险药材，空值表示“暂无规则收录”，不代表确认安全。
- `source_layer=excluded` 的 258 个原子保留在图内，需由推理算法层过滤。
- `location_pattern`、`nature_pattern` 当前只有 SoFDA 证型有值，指南证型需通过 `APPROX_OF` 间接获取。
- 版本标签：`v1` 为旧结构（含 `GuidelineSyndrome`、`SAME_AS`），`v2` 为当前结构。新代码请以 `v2` 为准。
