import csv, os, collections
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(BASE,*a)

def load(base, fname):
    return list(csv.DictReader(open(P("data",base,fname), encoding="utf-8-sig")))

synd = {r["证候名称"]: r for r in load("generated/sofda","sofda_syndrome_detail_cn.csv")}
scope = {r["证候名称"]: r["scope_class"] for r in load("generated/sofda","subgraph_scope_v2.csv")}
formulas = {r["Formula_name"]: r["Formula_ID"] for r in load("generated/formula","nodes_formula.csv")}
atoms = {r["原子词"] for r in load("generated/symptom","symptom_atomic_index.csv")}
variants = {}
for r in load("generated/symptom","synonym_map.csv"):
    for v in r["同义/变体"].split("；"):
        if v.strip(): variants[v.strip()] = r["规范词"]
EXTRA = {"善叹息":"善太息","手足不温":"四肢不温","稀溏":"大便稀溏","食少":"食欲不振","纳呆":"食欲不振","疲乏":"倦怠乏力"}
variants.update(EXTRA)

SOURCES = [
 {"guideline_id":"GL-FD-2025","title":"国际中医临床实践指南 功能性消化不良","version":"SCM 92-2025","publisher":"世界中联（WFCMS）","source_type":"国际组织标准","scope":"功能性消化不良","url":"https://www.wfcms.org/public/filespath/files/f91840910aa41d03eae8d32224b7dfb9.pdf","accessed":"2026-11-26"},
 {"guideline_id":"GL-CAG-2025","title":"慢性萎缩性胃炎中西医结合诊疗专家共识（2025年）","version":"2025","publisher":"中国中西医结合学会消化系统疾病专业委员会","source_type":"专家共识","scope":"慢性萎缩性胃炎","url":"https://zxyxh.whuhzzs.com/article/doi/10.3969/j.issn.1671-038X.2025.03.04","accessed":"2026-11-26"},
 {"guideline_id":"STD-GBT15657-2021","title":"中医病证分类与代码","version":"GB/T 15657-2021","publisher":"国家市场监督管理总局/国家标准化管理委员会","source_type":"国家标准","scope":"病名/证候代码","url":"https://zynj.shutcm.edu.cn/_upload/article/files/66/b4/b34a95604d04b0bf686251b2d317/56a493cd-be7f-4b69-b21e-25ccd61a9ebd.pdf","accessed":"2026-11-26"},
 {"guideline_id":"GL-GERD-2025","title":"胃食管反流病中西医结合诊疗专家共识（2025年）","version":"2025","publisher":"中国中西医结合学会消化系统疾病专业委员会","source_type":"专家共识","scope":"胃食管反流病","url":"https://zxyxh.whuhzzs.com/article/doi/10.3969/j.issn.1671-038X.2025.03.03","accessed":"2026-11-26"},
 {"guideline_id":"GL-IBS-2025","title":"肠易激综合征中西医结合诊疗专家共识（2025年）","version":"2025","publisher":"中国中西医结合学会消化系统疾病专业委员会","source_type":"专家共识","scope":"肠易激综合征","url":"https://zxyxh.whuhzzs.com/article/doi/10.3969/j.issn.1671-038X.2025.03.01","accessed":"2026-11-26"},
 {"guideline_id":"GL-UC-2023","title":"溃疡性结肠炎中医诊疗专家共识（2023）","version":"2023","publisher":"中华中医药学会脾胃病分会","source_type":"专家共识","scope":"溃疡性结肠炎","url":"http://www.zhzyyzz.com/CN/PDF/1413","accessed":"2026-11-26"},
 {"guideline_id":"GL-CONST-2024","title":"便秘中医诊疗专家共识（2024）","version":"2024","publisher":"中华中医药学会脾胃病分会","source_type":"专家共识","scope":"便秘","url":"http://io.ctdm.org.cn/upload/ueditor/file/20260228/1772260939064014096.pdf","accessed":"2026-11-26"},
]

DISEASES = [
 {"disease_id":"DIS-W-FD","name":"功能性消化不良","type":"western","source_id":"GL-FD-2025","note":"PDS/EPS/混合型"},
 {"disease_id":"DIS-W-CAG","name":"慢性萎缩性胃炎","type":"western","source_id":"GL-CAG-2025","note":""},
 {"disease_id":"DIS-T-WP","name":"胃痞病","type":"tcm","source_id":"GB/T 15657-2021","note":"对应 FD-PDS；CAG 常见"},
 {"disease_id":"DIS-T-WT","name":"胃脘痛病","type":"tcm","source_id":"GB/T 15657-2021","note":"对应 FD-EPS；CAG 疼痛为主"},
 {"disease_id":"DIS-W-GERD","name":"胃食管反流病","type":"western","source_id":"GL-GERD-2025","note":""},
 {"disease_id":"DIS-W-IBS","name":"肠易激综合征","type":"western","source_id":"GL-IBS-2025","note":"IBS-D/IBS-C/IBS-M"},
 {"disease_id":"DIS-W-UC","name":"溃疡性结肠炎","type":"western","source_id":"GL-UC-2023","note":""},
 {"disease_id":"DIS-W-CONST","name":"便秘","type":"western","source_id":"GL-CONST-2024","note":"慢性便秘"},
 {"disease_id":"DIS-T-TS","name":"吐酸病","type":"tcm","source_id":"GB/T 15657-2021","note":"GERD 反酸为主"},
 {"disease_id":"DIS-T-XE","name":"泄泻病","type":"tcm","source_id":"GB/T 15657-2021","note":"IBS-D"},
 {"disease_id":"DIS-T-BM","name":"便秘病","type":"tcm","source_id":"GB/T 15657-2021","note":"IBS-C、便秘"},
 {"disease_id":"DIS-T-FT","name":"腹痛病","type":"tcm","source_id":"GB/T 15657-2021","note":"IBS/UC 腹痛"},
 {"disease_id":"DIS-T-LJ","name":"痢疾病","type":"tcm","source_id":"GB/T 15657-2021","note":"UC 里急后重/脓血便"},
 {"disease_id":"DIS-T-BX","name":"便血病","type":"tcm","source_id":"GB/T 15657-2021","note":"UC 便血"},
]
DISEASE_MAP = [
 {"western_id":"DIS-W-FD","western_name":"功能性消化不良","tcm_id":"DIS-T-WP","tcm_name":"胃痞病","subtype":"PDS","note":"餐后不适综合征 → 胃痞"},
 {"western_id":"DIS-W-FD","western_name":"功能性消化不良","tcm_id":"DIS-T-WT","tcm_name":"胃脘痛病","subtype":"EPS","note":"上腹痛综合征 → 胃痛"},
 {"western_id":"DIS-W-FD","western_name":"功能性消化不良","tcm_id":"DIS-T-WP","tcm_name":"胃痞病","subtype":"PDS-EPS重叠","note":"混合型以胃痞为主，兼胃痛"},
 {"western_id":"DIS-W-CAG","western_name":"慢性萎缩性胃炎","tcm_id":"DIS-T-WP","tcm_name":"胃痞病","subtype":"primary","note":"CAG 以上腹饱胀/痞满为主"},
 {"western_id":"DIS-W-CAG","western_name":"慢性萎缩性胃炎","tcm_id":"DIS-T-WT","tcm_name":"胃脘痛病","subtype":"pain-predominant","note":"CAG 以上腹痛为主"},
 {"western_id":"DIS-W-GERD","western_name":"胃食管反流病","tcm_id":"DIS-T-TS","tcm_name":"吐酸病","subtype":"all","note":"反酸/烧心为主"},
 {"western_id":"DIS-W-IBS","western_name":"肠易激综合征","tcm_id":"DIS-T-XE","tcm_name":"泄泻病","subtype":"IBS-D","note":"腹泻型"},
 {"western_id":"DIS-W-IBS","western_name":"肠易激综合征","tcm_id":"DIS-T-BM","tcm_name":"便秘病","subtype":"IBS-C","note":"便秘型"},
 {"western_id":"DIS-W-IBS","western_name":"肠易激综合征","tcm_id":"DIS-T-XE","tcm_name":"泄泻病","subtype":"IBS-M","note":"混合型，泄泻"},
 {"western_id":"DIS-W-IBS","western_name":"肠易激综合征","tcm_id":"DIS-T-BM","tcm_name":"便秘病","subtype":"IBS-M","note":"混合型，便秘"},
 {"western_id":"DIS-W-IBS","western_name":"肠易激综合征","tcm_id":"DIS-T-FT","tcm_name":"腹痛病","subtype":"all","note":"腹痛为主"},
 {"western_id":"DIS-W-UC","western_name":"溃疡性结肠炎","tcm_id":"DIS-T-LJ","tcm_name":"痢疾病","subtype":"all","note":"里急后重/脓血便"},
 {"western_id":"DIS-W-UC","western_name":"溃疡性结肠炎","tcm_id":"DIS-T-BX","tcm_name":"便血病","subtype":"all","note":"便血"},
 {"western_id":"DIS-W-UC","western_name":"溃疡性结肠炎","tcm_id":"DIS-T-FT","tcm_name":"腹痛病","subtype":"all","note":"腹痛"},
 {"western_id":"DIS-W-CONST","western_name":"便秘","tcm_id":"DIS-T-BM","tcm_name":"便秘病","subtype":"all","note":"排便困难"},
]

DISEASE_SYMPTOMS = [
 # FD 表1：亚型 → 中医病名 → 核心中医症状
 {"disease_id":"DIS-W-FD","western":"功能性消化不良","tcm":"胃痞病","subtype":"PDS","guideline_symptom":"胃脘痞满","a_layer":"胃脘痞满","source_id":"GL-FD-2025","source_text":"表1 核心中医症状","needs_review":1,"note":"PDS 以痞满为主"},
 {"disease_id":"DIS-W-FD","western":"功能性消化不良","tcm":"胃痞病","subtype":"PDS","guideline_symptom":"胃脘痞闷","a_layer":"胃脘痞满","source_id":"GL-FD-2025","source_text":"表1 核心中医症状","needs_review":1,"note":""},
 {"disease_id":"DIS-W-FD","western":"功能性消化不良","tcm":"胃痞病","subtype":"PDS","guideline_symptom":"胃脘胀满","a_layer":"胃脘痞满","source_id":"GL-FD-2025","source_text":"表1 核心中医症状","needs_review":1,"note":""},
 {"disease_id":"DIS-W-FD","western":"功能性消化不良","tcm":"胃痞病","subtype":"PDS","guideline_symptom":"脘腹痞满","a_layer":"胃脘痞满","source_id":"GL-FD-2025","source_text":"表1 核心中医症状","needs_review":1,"note":""},
 {"disease_id":"DIS-W-FD","western":"功能性消化不良","tcm":"胃脘痛病","subtype":"EPS","guideline_symptom":"胃脘疼痛","a_layer":"胃脘疼痛","source_id":"GL-FD-2025","source_text":"表1 核心中医症状","needs_review":1,"note":"EPS 以上腹痛为主"},
 {"disease_id":"DIS-W-FD","western":"功能性消化不良","tcm":"胃脘痛病","subtype":"EPS","guideline_symptom":"脘腹疼痛","a_layer":"胃脘疼痛","source_id":"GL-FD-2025","source_text":"表1 核心中医症状","needs_review":1,"note":""},
 {"disease_id":"DIS-W-FD","western":"功能性消化不良","tcm":"胃脘痛病","subtype":"EPS","guideline_symptom":"胃脘隐痛","a_layer":"胃脘疼痛","source_id":"GL-FD-2025","source_text":"表1 核心中医症状","needs_review":1,"note":""},
 {"disease_id":"DIS-W-FD","western":"功能性消化不良","tcm":"胃脘痛病","subtype":"EPS","guideline_symptom":"胃脘灼痛","a_layer":"胃脘疼痛","source_id":"GL-FD-2025","source_text":"表1 核心中医症状","needs_review":1,"note":""},
 {"disease_id":"DIS-W-FD","western":"功能性消化不良","tcm":"胃痞病","subtype":"PDS-EPS重叠","guideline_symptom":"胃脘胀痛","a_layer":"胃脘痞满","source_id":"GL-FD-2025","source_text":"表1 核心中医症状","needs_review":1,"note":"混合型，可触发胃痞"},
 {"disease_id":"DIS-W-FD","western":"功能性消化不良","tcm":"胃脘痛病","subtype":"PDS-EPS重叠","guideline_symptom":"胃脘胀痛","a_layer":"胃脘疼痛","source_id":"GL-FD-2025","source_text":"表1 核心中医症状","needs_review":1,"note":"混合型，可触发胃痛"},
 {"disease_id":"DIS-W-FD","western":"功能性消化不良","tcm":"胃痞病","subtype":"PDS-EPS重叠","guideline_symptom":"痞满伴隐痛","a_layer":"胃脘痞满","source_id":"GL-FD-2025","source_text":"表1 核心中医症状","needs_review":1,"note":""},
 {"disease_id":"DIS-W-FD","western":"功能性消化不良","tcm":"胃脘痛病","subtype":"PDS-EPS重叠","guideline_symptom":"痞满伴隐痛","a_layer":"胃脘疼痛","source_id":"GL-FD-2025","source_text":"表1 核心中医症状","needs_review":1,"note":""},
 # CAG 无明确病名，按主症归类
 {"disease_id":"DIS-W-CAG","western":"慢性萎缩性胃炎","tcm":"胃痞病","subtype":"痞满为主","guideline_symptom":"胃脘痞胀","a_layer":"胃脘痞满","source_id":"GL-CAG-2025","source_text":"5.1 临床表现：上腹饱胀/痞满","needs_review":1,"note":"指南未明确中医病名，按主症归类"},
 {"disease_id":"DIS-W-CAG","western":"慢性萎缩性胃炎","tcm":"胃痞病","subtype":"痞满为主","guideline_symptom":"胃脘胀满","a_layer":"胃脘痞满","source_id":"GL-CAG-2025","source_text":"5.1 临床表现：上腹饱胀/痞满","needs_review":1,"note":""},
 {"disease_id":"DIS-W-CAG","western":"慢性萎缩性胃炎","tcm":"胃脘痛病","subtype":"疼痛为主","guideline_symptom":"胃脘疼痛","a_layer":"胃脘疼痛","source_id":"GL-CAG-2025","source_text":"5.1 临床表现：上腹痛","needs_review":1,"note":""},
 {"disease_id":"DIS-W-CAG","western":"慢性萎缩性胃炎","tcm":"胃脘痛病","subtype":"疼痛为主","guideline_symptom":"胃脘灼痛","a_layer":"胃脘疼痛","source_id":"GL-CAG-2025","source_text":"5.1 临床表现：上腹痛/烧灼感","needs_review":1,"note":""},
 {"disease_id":"DIS-W-GERD","western":"胃食管反流病","tcm":"吐酸病","subtype":"all","guideline_symptom":"反酸","a_layer":"泛吐酸水","source_id":"GL-GERD-2025","source_text":"4.1 肝胃不和：主症反酸","needs_review":1,"note":"GERD 核心主症"},
 {"disease_id":"DIS-W-GERD","western":"胃食管反流病","tcm":"吐酸病","subtype":"all","guideline_symptom":"烧心","a_layer":"泛吐酸水","source_id":"GL-GERD-2025","source_text":"4.4 气郁痰阻：烧心反酸","needs_review":1,"note":"按反酸类主症处理，待复核"},
 {"disease_id":"DIS-W-IBS","western":"肠易激综合征","tcm":"泄泻病","subtype":"IBS-D","guideline_symptom":"大便溏泻","a_layer":"大便稀溏","source_id":"GL-IBS-2025","source_text":"4.2.1 脾虚湿盛：餐后大便溏泻","needs_review":1,"note":""},
 {"disease_id":"DIS-W-IBS","western":"肠易激综合征","tcm":"便秘病","subtype":"IBS-C","guideline_symptom":"排便困难","a_layer":"排便困难","source_id":"GL-IBS-2025","source_text":"4.2.2 肺脾气虚：排便困难","needs_review":1,"note":""},
 {"disease_id":"DIS-W-IBS","western":"肠易激综合征","tcm":"腹痛病","subtype":"all","guideline_symptom":"腹痛","a_layer":"腹痛","source_id":"GL-IBS-2025","source_text":"4.2.1 肝郁脾虚：腹痛即泻","needs_review":1,"note":""},
 {"disease_id":"DIS-W-UC","western":"溃疡性结肠炎","tcm":"痢疾病","subtype":"all","guideline_symptom":"里急后重","a_layer":"里急后重","source_id":"GL-UC-2023","source_text":"辨证分型 大肠湿热：里急后重","needs_review":1,"note":""},
 {"disease_id":"DIS-W-UC","western":"溃疡性结肠炎","tcm":"便血病","subtype":"all","guideline_symptom":"便下黏液脓血","a_layer":"便血","source_id":"GL-UC-2023","source_text":"辨证分型 大肠湿热：便下黏液脓血","needs_review":1,"note":""},
 {"disease_id":"DIS-W-UC","western":"溃疡性结肠炎","tcm":"腹痛病","subtype":"all","guideline_symptom":"腹痛","a_layer":"腹痛","source_id":"GL-UC-2023","source_text":"辨证分型 大肠湿热：腹痛","needs_review":1,"note":""},
 {"disease_id":"DIS-W-CONST","western":"便秘","tcm":"便秘病","subtype":"all","guideline_symptom":"排便困难","a_layer":"排便困难","source_id":"GL-CONST-2024","source_text":"3.4 肺脾气虚：排便困难","needs_review":1,"note":""},
 {"disease_id":"DIS-W-CONST","western":"便秘","tcm":"便秘病","subtype":"all","guideline_symptom":"大便干结","a_layer":"排便困难","source_id":"GL-CONST-2024","source_text":"3.1 大肠热结：大便干结","needs_review":1,"note":""},
]

SYNDROMES = [
 # FD
 {"sid":"FD-S1","gid":"GL-FD-2025","western":"功能性消化不良","tcm":"胃痞病/胃脘痛病","name":"寒热错杂证","layer":"L2_composite",
  "primary":["胃脘痞满或疼痛，遇冷加重","口干或口苦"],"secondary":["纳呆","嘈杂","恶心或呕吐","肠鸣","便溏"],"tongue":["舌淡红","苔黄","脉弦细滑"],
  "targets":[("胃热证","热"),("脾胃阳虚证","寒")],"formula":["半夏泻心汤"],"note":"按寒热两端拆分"},
 {"sid":"FD-S2","gid":"GL-FD-2025","western":"功能性消化不良","tcm":"胃痞病/胃脘痛病","name":"脾虚气滞证","layer":"L1_near",
  "primary":["胃脘痞闷或胀痛","纳呆"],"secondary":["嗳气","疲乏","便溏"],"tongue":["舌淡","苔薄白","脉细弦"],
  "targets":[("脾气虚证","single")],"formula":["香砂六君子汤","枳实消痞丸"],"note":"气滞为兼症，主干取脾气虚"},
 {"sid":"FD-S3","gid":"GL-FD-2025","western":"功能性消化不良","tcm":"胃痞病/胃脘痛病","name":"肝胃不和证","layer":"L1_exact",
  "primary":["胃脘胀满或疼痛","两胁胀满"],"secondary":["每因情志不畅而发作或加重","心烦","嗳气频作","善叹息"],"tongue":["舌淡红","苔薄白","脉弦"],
  "targets":[("肝胃不和证","single")],"formula":["柴胡疏肝散"],"note":""},
 {"sid":"FD-S4","gid":"GL-FD-2025","western":"功能性消化不良","tcm":"胃痞病/胃脘痛病","name":"脾胃湿热证","layer":"L1_exact",
  "primary":["脘腹痞满或疼痛","口干或口苦"],"secondary":["口干不欲饮","纳呆","恶心或呕吐","小便短黄"],"tongue":["舌红","苔黄厚腻","脉滑"],
  "targets":[("脾胃湿热证","single")],"formula":["连朴饮","柴胡达原饮","三仁汤"],"note":""},
 {"sid":"FD-S5","gid":"GL-FD-2025","western":"功能性消化不良","tcm":"胃痞病/胃脘痛病","name":"脾胃虚寒（弱）证","layer":"L1_near",
  "primary":["胃脘隐痛或痞满","喜温喜按"],"secondary":["泛吐清水","食少或纳呆","疲乏","手足不温","便溏"],"tongue":["舌淡","苔白","脉细弱"],
  "targets":[("脾胃阳虚证","single")],"formula":["附子理中汤"],"note":"脾胃虚寒→脾胃阳虚（近义）"},
 # CAG
 {"sid":"CAG-S1","gid":"GL-CAG-2025","western":"慢性萎缩性胃炎","tcm":"胃痞病/胃脘痛病","name":"肝胃气滞证","layer":"L1_near",
  "primary":["胃脘胀满或胀痛","胁肋胀痛"],"secondary":["症状因情绪因素诱发或加重","嗳气频作","胸闷不舒"],"tongue":["舌质淡红","边有齿痕","苔薄白或白","脉弦细"],
  "targets":[("肝胃不和证","single")],"formula":["柴胡疏肝散"],"note":"气滞为主，主干取肝胃不和"},
 {"sid":"CAG-S2","gid":"GL-CAG-2025","western":"慢性萎缩性胃炎","tcm":"胃痞病/胃脘痛病","name":"肝胃郁热证","layer":"L2_composite",
  "primary":["胃脘饥嘈不适或灼痛"],"secondary":["嘈杂反酸","口干口苦","心烦易怒","大便干燥"],"tongue":["舌质红","苔黄","脉弦或弦数"],
  "targets":[("胃热证","热"),("肝胃不和证","肝胃")],"formula":["化肝煎","左金丸"],"note":"按热+肝胃拆分"},
 {"sid":"CAG-S3","gid":"GL-CAG-2025","western":"慢性萎缩性胃炎","tcm":"胃痞病/胃脘痛病","name":"脾胃湿热证","layer":"L1_exact",
  "primary":["胃脘痞胀或疼痛"],"secondary":["口苦口臭","恶心或呕吐","胃脘灼热","大便黏滞或稀溏"],"tongue":["舌质红","苔黄厚或腻","脉滑数"],
  "targets":[("脾胃湿热证","single")],"formula":["连朴饮"],"note":""},
 {"sid":"CAG-S4","gid":"GL-CAG-2025","western":"慢性萎缩性胃炎","tcm":"胃痞病/胃脘痛病","name":"胃络瘀阻证","layer":"DROP",
  "primary":["胃脘刺痛","痛有定处"],"secondary":["胃痛拒按","黑便","面色暗滞"],"tongue":["舌质暗红或有瘀点、瘀斑","脉弦涩"],
  "targets":[],"formula":[],"note":"主干无对应证型；通用血瘀证不在 99 子图，按规则不建映射"},
 {"sid":"CAG-S5","gid":"GL-CAG-2025","western":"慢性萎缩性胃炎","tcm":"胃痞病/胃脘痛病","name":"脾胃虚弱证（脾胃虚寒证）","layer":"L2_composite",
  "primary":["胃脘胀满或隐痛","胃部喜按或喜暖"],"secondary":["食少纳呆","大便稀溏","倦怠乏力","气短懒言","食后脘闷"],"tongue":["舌质淡","苔薄白或白滑","脉细弱"],
  "targets":[("脾气虚证","气虚"),("脾胃阳虚证","虚寒")],"formula":["香砂六君子汤","黄芪建中汤"],"note":"指南为虚弱/虚寒复合表述，拆成气虚+虚寒"},
 {"sid":"CAG-S6","gid":"GL-CAG-2025","western":"慢性萎缩性胃炎","tcm":"胃痞病/胃脘痛病","name":"胃阴不足证","layer":"L1_near",
  "primary":["胃脘痞闷不适或灼痛"],"secondary":["饥不欲食或嘈杂","口干","大便干燥","形瘦食少"],"tongue":["舌红少津","苔少","脉细"],
  "targets":[("胃阴虚证","single")],"formula":["益胃汤","沙参麦冬汤"],"note":"胃阴不足→胃阴虚（近义）"},
 # GERD
 {"sid":"GERD-S1","gid":"GL-GERD-2025","western":"胃食管反流病","tcm":"吐酸病","name":"肝胃不和证","layer":"L1_exact",
  "primary":["反酸","胸胁胀满","嗳气","腹胀"],"secondary":["纳差","情绪不畅则加重","恶心欲吐","胸闷善太息"],"tongue":["舌质淡红","舌苔白或薄白","脉弦"],
  "targets":[("肝胃不和证","single")],"formula":[],"note":""},
 {"sid":"GERD-S2","gid":"GL-GERD-2025","western":"胃食管反流病","tcm":"吐酸病","name":"肝胃郁热证","layer":"L2_composite",
  "primary":["反酸","胸骨后灼痛","嘈杂"],"secondary":["心烦易怒","两胁胀满","口干口苦","大便秘结"],"tongue":["舌质红","舌苔黄","脉弦滑"],
  "targets":[("胃热证","热"),("肝胃不和证","肝胃")],"formula":[],"note":"按热+肝胃拆分"},
 {"sid":"GERD-S3","gid":"GL-GERD-2025","western":"胃食管反流病","tcm":"吐酸病","name":"中虚气逆证","layer":"L1_near",
  "primary":["反酸","泛吐清涎","嗳气","胃脘隐痛"],"secondary":["食少纳差","胃脘痞满","神疲乏力","大便稀溏"],"tongue":["舌质淡红","苔薄白或白腻","脉沉细或细弱"],
  "targets":[("胃气虚证","single")],"formula":[],"note":"中虚气逆→胃气虚（近义）"},
 {"sid":"GERD-S4","gid":"GL-GERD-2025","western":"胃食管反流病","tcm":"吐酸病","name":"气郁痰阻证","layer":"L1_near",
  "primary":["咽喉不适如有痰梗，情志不畅则加重","胸膺不适","烧心反酸"],"secondary":["嗳气或反流","声音嘶哑","胃脘胀满","精神抑郁"],"tongue":["舌质淡红","舌苔腻或白厚","脉弦滑"],
  "targets":[("湿痰证","single")],"formula":[],"note":"气郁为兼症，主干取湿痰"},
 {"sid":"GERD-S5","gid":"GL-GERD-2025","western":"胃食管反流病","tcm":"吐酸病","name":"气滞血瘀证","layer":"DROP",
  "primary":["反酸日久","胸骨后刺痛或疼痛部位固定","吞咽困难"],"secondary":["嗳气","胸胁胀满","呕血便血","情绪不畅则加重"],"tongue":["舌质暗或有瘀斑","舌苔白","脉弦细或弦涩"],
  "targets":[],"formula":[],"note":"主干无血瘀对应，按规则丢弃"},
 {"sid":"GERD-S6","gid":"GL-GERD-2025","western":"胃食管反流病","tcm":"吐酸病","name":"寒热错杂证","layer":"L2_composite",
  "primary":["胸骨后或胃脘部烧灼不适","反酸或泛吐清水","胃脘隐痛，喜温喜按"],"secondary":["食欲不振","神疲乏力","肠鸣便溏","手足不温","口干口苦"],"tongue":["舌质红","苔白","脉虚弱"],
  "targets":[("胃热证","热"),("脾胃阳虚证","寒")],"formula":[],"note":"按寒热两端拆分"},
 # IBS-D
 {"sid":"IBSD-S1","gid":"GL-IBS-2025","western":"肠易激综合征","tcm":"泄泻病/腹痛病","name":"肝郁脾虚证","layer":"L1_near",
  "primary":["腹痛即泻，泻后痛减","发作与情绪变化有关"],"secondary":["胸胁胀闷","嗳气食少","身倦乏力"],"tongue":["舌淡胖或伴有齿痕","苔薄白","脉弦"],
  "targets":[("肝脾不调证","single")],"formula":[],"note":"肝郁脾虚→肝脾不调"},
 {"sid":"IBSD-S2","gid":"GL-IBS-2025","western":"肠易激综合征","tcm":"泄泻病/腹痛病","name":"脾虚湿盛证","layer":"L1_near",
  "primary":["餐后大便溏泻","腹痛肠鸣"],"secondary":["劳累或受凉后发作或加重","神疲倦怠","纳差"],"tongue":["舌淡","边有齿痕","苔白腻","脉虚弱"],
  "targets":[("脾虚湿困证","single")],"formula":[],"note":"脾虚湿盛→脾虚湿困"},
 {"sid":"IBSD-S3","gid":"GL-IBS-2025","western":"肠易激综合征","tcm":"泄泻病/腹痛病","name":"脾肾阳虚证","layer":"L1_exact",
  "primary":["黎明前脐腹作痛，肠鸣即泻","腹部冷痛，得温痛减"],"secondary":["腰膝酸软","大便或有不消化食物","形寒肢冷"],"tongue":["舌淡胖","苔白滑","脉沉弱"],
  "targets":[("脾肾阳虚证","single")],"formula":[],"note":""},
 {"sid":"IBSD-S4","gid":"GL-IBS-2025","western":"肠易激综合征","tcm":"泄泻病/腹痛病","name":"大肠湿热证","layer":"L1_exact",
  "primary":["腹痛即泻，泻下急迫或泻而不爽","大便气味臭秽，肛门灼热"],"secondary":["脘腹不舒","烦热口渴或渴不欲饮","口干口黏"],"tongue":["舌红","苔黄腻","脉濡数或滑数"],
  "targets":[("大肠湿热证","single")],"formula":[],"note":""},
 # IBS-C
 {"sid":"IBSC-S1","gid":"GL-IBS-2025","western":"肠易激综合征","tcm":"便秘病/腹痛病","name":"肝郁气滞证","layer":"L1_near",
  "primary":["大便干结，或不甚干结，欲便而不得出","胸胁痞满胀痛"],"secondary":["肠鸣矢气","嗳气频作","情绪不畅时症状明显"],"tongue":["舌质淡","苔薄白","脉弦"],
  "targets":[("肝脾不调证","single")],"formula":[],"note":"气滞为主，主干取肝脾不调"},
 {"sid":"IBSC-S2","gid":"GL-IBS-2025","western":"肠易激综合征","tcm":"便秘病/腹痛病","name":"大肠燥热证","layer":"L1_near",
  "primary":["大便干结，数日一行","腹胀腹痛，按之明显"],"secondary":["口干口臭","面红心烦","小便短赤"],"tongue":["舌质红","苔黄少津","脉滑数"],
  "targets":[("大肠结热证","single")],"formula":[],"note":"大肠燥热→大肠结热"},
 {"sid":"IBSC-S3","gid":"GL-IBS-2025","western":"肠易激综合征","tcm":"便秘病/腹痛病","name":"阴虚肠燥证","layer":"L1_near",
  "primary":["大便硬结难下，如羊屎状","少腹疼痛或按之胀痛"],"secondary":["口干","形体消瘦","潮热盗汗"],"tongue":["舌红少苔","脉细数"],
  "targets":[("大肠津亏证","single")],"formula":[],"note":"阴虚肠燥→大肠津亏"},
 {"sid":"IBSC-S4","gid":"GL-IBS-2025","western":"肠易激综合征","tcm":"便秘病/腹痛病","name":"脾肾阳虚证","layer":"L1_exact",
  "primary":["大便干或不干，排出困难","腹中冷痛，得热则减"],"secondary":["小便清长或不利","四肢不温","面色白"],"tongue":["舌淡苔白","脉沉迟"],
  "targets":[("脾肾阳虚证","single")],"formula":[],"note":""},
 {"sid":"IBSC-S5","gid":"GL-IBS-2025","western":"肠易激综合征","tcm":"便秘病/腹痛病","name":"肺脾气虚证","layer":"L1_exact",
  "primary":["大便干或不干，虽有便意，但排便困难","用力努挣则汗出短气"],"secondary":["面白神疲","肢倦懒言","便后乏力"],"tongue":["舌淡苔白","脉弱"],
  "targets":[("肺脾气虚证","single")],"formula":[],"note":""},
 # UC
 {"sid":"UC-S1","gid":"GL-UC-2023","western":"溃疡性结肠炎","tcm":"痢疾病/便血病","name":"大肠湿热证","layer":"L1_exact",
  "primary":["腹泻，便下黏液脓血","腹痛","里急后重"],"secondary":["肛门灼热","腹胀","小便短赤","口干","口苦"],"tongue":["舌质红","苔黄腻","脉滑"],
  "targets":[("大肠湿热证","single")],"formula":["芍药汤"],"note":""},
 {"sid":"UC-S2","gid":"GL-UC-2023","western":"溃疡性结肠炎","tcm":"痢疾病/便血病","name":"热毒炽盛证","layer":"DROP",
  "primary":["便下脓血或血便，量多次频","腹痛明显","发热"],"secondary":["里急后重","腹胀","口渴","烦躁不安"],"tongue":["舌质红","苔黄燥","脉滑数"],
  "targets":[],"formula":["白头翁汤"],"note":"主干无热毒对应，按规则丢弃"},
 {"sid":"UC-S3","gid":"GL-UC-2023","western":"溃疡性结肠炎","tcm":"痢疾病/便血病","name":"脾虚湿蕴证","layer":"L1_near",
  "primary":["黏液脓血便，白多赤少，或为白冻","腹泻便溏，夹有不消化食物","脘腹胀满"],"secondary":["腹部隐痛","肢体困倦","食少纳差","神疲懒言"],"tongue":["舌质淡红","边有齿痕","苔薄白腻","脉细弱或细滑"],
  "targets":[("脾虚湿困证","single")],"formula":[],"note":"脾虚湿蕴→脾虚湿困"},
 {"sid":"UC-S4","gid":"GL-UC-2023","western":"溃疡性结肠炎","tcm":"痢疾病/便血病","name":"寒热错杂证","layer":"L2_composite",
  "primary":["下痢黏液脓血，反复发作","畏寒怕冷","腹痛绵绵"],"secondary":["肛门灼热","口渴不欲饮","饥不欲食"],"tongue":["舌质红或淡红","苔薄黄","脉弦或细弦"],
  "targets":[("胃热证","热"),("脾胃阳虚证","寒")],"formula":["乌梅丸"],"note":"按寒热两端拆分"},
 {"sid":"UC-S5","gid":"GL-UC-2023","western":"溃疡性结肠炎","tcm":"痢疾病/便血病","name":"肝郁脾虚证","layer":"L1_near",
  "primary":["情绪抑郁或焦虑不安，常因情志因素诱发大便次数增多","大便稀烂或黏液便","腹痛即泻，泻后痛减"],"secondary":["排便不爽","饮食减少","腹胀","肠鸣"],"tongue":["舌质淡红","苔薄白","脉弦或弦细"],
  "targets":[("肝脾不调证","single")],"formula":["痛泻要方合四逆散"],"note":"肝郁脾虚→肝脾不调"},
 # 便秘
 {"sid":"CONST-S1","gid":"GL-CONST-2024","western":"便秘","tcm":"便秘病","name":"大肠热结证","layer":"L1_near",
  "primary":["大便干结","腹胀或腹痛"],"secondary":["口干口臭","面红身热","心烦不安","小便短赤"],"tongue":["舌红","苔黄燥或焦黄起芒刺","脉滑数"],
  "targets":[("大肠结热证","single")],"formula":[],"note":"大肠热结→大肠结热"},
 {"sid":"CONST-S2","gid":"GL-CONST-2024","western":"便秘","tcm":"便秘病","name":"大肠寒结证","layer":"L1_near",
  "primary":["大便艰涩","腹中冷痛，胀满拒按"],"secondary":["手足不温","口淡不渴"],"tongue":["舌淡暗","苔白腻","脉弦紧"],
  "targets":[("大肠虚寒证","single")],"formula":[],"note":"实寒 vs 虚寒，主干取大肠虚寒"},
 {"sid":"CONST-S3","gid":"GL-CONST-2024","western":"便秘","tcm":"便秘病","name":"胃肠气滞证","layer":"L1_near",
  "primary":["大便干结，欲便不出","腹胀"],"secondary":["胸胁满闷","嗳气呃逆","食欲不振","肠鸣矢气"],"tongue":["舌苔薄白或薄黄或薄腻","脉弦"],
  "targets":[("肝脾不调证","single")],"formula":[],"note":"气滞为主，主干取肝脾不调"},
 {"sid":"CONST-S4","gid":"GL-CONST-2024","western":"便秘","tcm":"便秘病","name":"肺脾气虚证","layer":"L1_exact",
  "primary":["大便并不干硬，虽有便意但排出困难","汗出气短"],"secondary":["便后乏力","面白神疲","肢倦懒言"],"tongue":["舌淡胖或边有齿痕","苔薄白","脉弱"],
  "targets":[("肺脾气虚证","single")],"formula":[],"note":""},
 {"sid":"CONST-S5","gid":"GL-CONST-2024","western":"便秘","tcm":"便秘病","name":"血虚津亏证","layer":"DROP",
  "primary":["大便干结","面色无华"],"secondary":["皮肤干燥","头晕目眩","心悸气短","口唇色淡"],"tongue":["舌淡","苔白","脉细"],
  "targets":[],"formula":[],"note":"主干无血虚对应，按规则丢弃"},
 {"sid":"CONST-S6","gid":"GL-CONST-2024","western":"便秘","tcm":"便秘病","name":"肠热阴虚证","layer":"L1_near",
  "primary":["大便干结，便如羊粪","口干少津"],"secondary":["形体消瘦","头晕耳鸣","手足心热","两颧红赤","潮热盗汗","心烦少眠"],"tongue":["舌红","少苔","脉细数"],
  "targets":[("大肠津亏证","single")],"formula":[],"note":"肠热阴虚→大肠津亏"},
 {"sid":"CONST-S7","gid":"GL-CONST-2024","western":"便秘","tcm":"便秘病","name":"脾肾阳虚证","layer":"L1_exact",
  "primary":["大便干或不干，排出困难","四肢不温"],"secondary":["面色晄白","腹中冷痛或腰膝酸冷","小便清长"],"tongue":["舌淡","苔白","脉沉迟或沉弦"],
  "targets":[("脾肾阳虚证","single")],"formula":[],"note":""},
 {"sid":"CONST-S8","gid":"GL-CONST-2024","western":"便秘","tcm":"便秘病","name":"寒热错杂证","layer":"L2_composite",
  "primary":["大便干结，排出困难","胃脘/少腹恶寒不适或冷痛"],"secondary":["口干不欲饮","胸胁胀满","小便短赤"],"tongue":["舌边尖红","苔薄黄","脉弦细"],
  "targets":[("胃热证","热"),("脾胃阳虚证","寒")],"formula":[],"note":"按寒热两端拆分"},
]

# ---- 15 病种扩展：新增 9 个病种，仅做证型覆盖评估，症状不抽取 ----
SOURCES += [
 {"guideline_id":"GL-CNAG-2025","title":"慢性非萎缩性胃炎中西医结合诊疗专家共识（2025年）","version":"2025","publisher":"中国中西医结合学会消化系统疾病专业委员会","source_type":"专家共识","scope":"慢性非萎缩性胃炎","url":"https://zxyxh.whuhzzs.com/article/doi/10.3969/j.issn.1671-038X.2025.12.02","accessed":"2026-11-26"},
 {"guideline_id":"GL-PU-2025","title":"消化性溃疡中西医结合诊疗专家共识（2025年）","version":"2025","publisher":"中国中西医结合学会消化系统疾病专业委员会","source_type":"专家共识","scope":"消化性溃疡","url":"https://zxyxh.whuhzzs.com/data/article/zxyxh/preview/pdf/zgzxyjhxhzz-33-11-977.pdf","accessed":"2026-11-26"},
 {"guideline_id":"GL-PM-2023","title":"痞满中医诊疗专家共识（2023）","version":"2023","publisher":"中华中医药学会脾胃病分会","source_type":"专家共识","scope":"痞满/胃痞","url":"https://zxyxh.whuhzzs.com/article/id/663f0acb798df2658cca3d50","accessed":"2026-11-26"},
 {"guideline_id":"GL-WT-2024","title":"胃痛中医诊疗专家共识（2024）","version":"2024","publisher":"中华中医药学会脾胃病分会","source_type":"专家共识","scope":"胃脘痛","url":"https://zzyz.cbpt.cnki.net/portal/journal/portal/client/paper/b4fa91aed78c2b099a669361001110e3","accessed":"2026-11-26"},
 {"guideline_id":"GL-XE-2023","title":"泄泻中医诊疗专家共识（2023）","version":"2023","publisher":"中华中医药学会脾胃病分会","source_type":"专家共识","scope":"泄泻","url":"https://en.whuhzzs.com/data/article/zxyxh/preview/pdf/zgzxyjhxhzz-33-4-435.pdf","accessed":"2026-11-26"},
 {"guideline_id":"GL-FT-2023","title":"腹痛中医诊疗专家共识（2023）","version":"2023","publisher":"中华中医药学会脾胃病分会","source_type":"专家共识","scope":"腹痛","url":"https://zxyxh.whuhzzs.com/article/doi/10.3969/j.issn.1671-038X.2024.09.02","accessed":"2026-11-26"},
 {"guideline_id":"GL-OT-2008","title":"中医内科常见病诊疗指南·呕吐（ZYYXH/T25-2008）","version":"2008","publisher":"中华中医药学会","source_type":"诊疗指南","scope":"呕吐","url":"http://medi-guide.meditool.cn/guidepdf/F5FB9070-B063-AA0B-712A-D37A64CB5C9E.pdf","accessed":"2026-11-26"},
 {"guideline_id":"GL-WX-2015","title":"中医临床诊疗指南释义·脾胃病分册·胃下垂","version":"2015","publisher":"中华中医药学会/中国中医药出版社","source_type":"指南释义","scope":"胃下垂/胃缓","url":"http://io.ctdm.org.cn/upload/ueditor/file/20260228/1772260943279058900.pdf","accessed":"2026-11-26"},
 {"guideline_id":"GL-BX-2021","title":"中医血液病临床名词术语（GB/T 15657-2021）·便血","version":"2021","publisher":"国家标准化管理委员会","source_type":"国家标准","scope":"便血","url":"https://www.cacm.org.cn/wp-content/uploads/2026/07/1.%E4%B8%AD%E5%8C%BB%E8%A1%80%E6%B6%B2%E7%97%85%E4%B8%B4%E5%BA%8A%E5%90%8D%E8%AF%8D%E6%9C%AF%E8%AF%AD-%E5%85%AC%E7%A4%BA%E7%A8%BF.pdf","accessed":"2026-11-26"},
]
DISEASES += [
 {"disease_id":"DIS-W-CNAG","name":"慢性非萎缩性胃炎","type":"western","source_id":"GL-CNAG-2025","note":""},
 {"disease_id":"DIS-W-PU","name":"消化性溃疡","type":"western","source_id":"GL-PU-2025","note":""},
 {"disease_id":"DIS-T-OT","name":"呕吐病","type":"tcm","source_id":"GB/T 15657-2021","note":""},
 {"disease_id":"DIS-T-WX","name":"胃缓病","type":"tcm","source_id":"GB/T 15657-2021","note":"胃下垂"},
 {"disease_id":"DIS-T-WY","name":"胃疡病","type":"tcm","source_id":"GB/T 15657-2021","note":"消化性溃疡"},
]
DISEASE_MAP += [
 {"western_id":"DIS-W-CNAG","western_name":"慢性非萎缩性胃炎","tcm_id":"DIS-T-WP","tcm_name":"胃痞病","subtype":"all","note":"痞满为主"},
 {"western_id":"DIS-W-CNAG","western_name":"慢性非萎缩性胃炎","tcm_id":"DIS-T-WT","tcm_name":"胃脘痛病","subtype":"all","note":"疼痛为主"},
 {"western_id":"DIS-W-PU","western_name":"消化性溃疡","tcm_id":"DIS-T-WT","tcm_name":"胃脘痛病","subtype":"all","note":"胃痛为主"},
 {"western_id":"DIS-W-PU","western_name":"消化性溃疡","tcm_id":"DIS-T-WY","tcm_name":"胃疡病","subtype":"all","note":"溃疡"},
]
DISEASE_SYMPTOMS += [
 {"disease_id":"DIS-W-CNAG","western":"慢性非萎缩性胃炎","tcm":"胃痞病","subtype":"all","guideline_symptom":"胃脘痞满","a_layer":"胃脘痞满","source_id":"GL-CNAG-2025","source_text":"临床表现：上腹饱胀/痞满","needs_review":1,"note":"证型覆盖评估"},
 {"disease_id":"DIS-W-CNAG","western":"慢性非萎缩性胃炎","tcm":"胃脘痛病","subtype":"all","guideline_symptom":"胃脘疼痛","a_layer":"胃脘疼痛","source_id":"GL-CNAG-2025","source_text":"临床表现：上腹痛","needs_review":1,"note":"证型覆盖评估"},
 {"disease_id":"DIS-W-PU","western":"消化性溃疡","tcm":"胃脘痛病","subtype":"all","guideline_symptom":"胃脘疼痛","a_layer":"胃脘疼痛","source_id":"GL-PU-2025","source_text":"主症：胃脘疼痛","needs_review":1,"note":"证型覆盖评估"},
 {"disease_id":"DIS-T-WP","western":"痞满","tcm":"胃痞病","subtype":"all","guideline_symptom":"胃脘痞满","a_layer":"胃脘痞满","source_id":"GL-PM-2023","source_text":"痞满定义：胃脘痞塞满闷","needs_review":1,"note":"中医病名"},
 {"disease_id":"DIS-T-WT","western":"胃痛","tcm":"胃脘痛病","subtype":"all","guideline_symptom":"胃脘疼痛","a_layer":"胃脘疼痛","source_id":"GL-WT-2024","source_text":"胃痛定义：胃脘部疼痛","needs_review":1,"note":"中医病名"},
 {"disease_id":"DIS-T-XE","western":"泄泻","tcm":"泄泻病","subtype":"all","guideline_symptom":"大便稀溏","a_layer":"大便稀溏","source_id":"GL-XE-2023","source_text":"泄泻定义：大便次数增多/溏薄","needs_review":1,"note":"中医病名"},
 {"disease_id":"DIS-T-FT","western":"腹痛","tcm":"腹痛病","subtype":"all","guideline_symptom":"腹痛","a_layer":"腹痛","source_id":"GL-FT-2023","source_text":"腹痛定义：胃脘以下/耻骨以上疼痛","needs_review":1,"note":"中医病名"},
 {"disease_id":"DIS-T-OT","western":"呕吐","tcm":"呕吐病","subtype":"all","guideline_symptom":"恶心呕吐","a_layer":"恶心呕吐","source_id":"GL-OT-2008","source_text":"呕吐定义：胃内容物反出","needs_review":1,"note":"中医病名"},
 {"disease_id":"DIS-T-WX","western":"胃下垂","tcm":"胃缓病","subtype":"all","guideline_symptom":"胃脘痞满","a_layer":"胃脘痞满","source_id":"GL-WX-2015","source_text":"胃缓：脘腹胀满/食后坠胀","needs_review":1,"note":"中医病名"},
 {"disease_id":"DIS-T-BX","western":"便血","tcm":"便血病","subtype":"all","guideline_symptom":"便血","a_layer":"便血","source_id":"GL-BX-2021","source_text":"便血定义：血从肛门排出","needs_review":1,"note":"中医病名"},
]
NEW_DISEASES = [
 {"prefix":"CNAG","gid":"GL-CNAG-2025","western":"慢性非萎缩性胃炎","tcm":"胃痞病/胃脘痛病","syndromes":[
   ("肝胃不和证","L1_exact",[("肝胃不和证","single")],""),
   ("脾胃湿热证","L1_exact",[("脾胃湿热证","single")],""),
   ("脾胃虚弱证","L1_near",[("脾气虚证","single")],"脾胃虚弱→脾气虚"),
   ("胃阴不足证","L1_near",[("胃阴虚证","single")],"胃阴不足→胃阴虚"),
   ("胃络瘀阻证","DROP",[],"主干无血瘀对应，按规则丢弃")]},
 {"prefix":"PU","gid":"GL-PU-2025","western":"消化性溃疡","tcm":"胃脘痛病/胃疡病","syndromes":[
   ("肝气犯胃证","L1_near",[("肝胃不和证","single")],"肝气犯胃→肝胃不和"),
   ("脾胃湿热证","L1_exact",[("脾胃湿热证","single")],""),
   ("脾胃虚弱证","L1_near",[("脾气虚证","single")],""),
   ("胃阴不足证","L1_near",[("胃阴虚证","single")],""),
   ("胃络瘀阻证","DROP",[],"主干无血瘀对应，按规则丢弃")]},
 {"prefix":"PM","gid":"GL-PM-2023","western":"痞满","tcm":"胃痞病","syndromes":[
   ("肝胃不和证","L1_exact",[("肝胃不和证","single")],""),
   ("痰湿内阻证","L1_near",[("湿痰证","single")],"痰湿内阻→湿痰"),
   ("胃阴不足证","L1_near",[("胃阴虚证","single")],"")]},
 {"prefix":"WT","gid":"GL-WT-2024","western":"胃痛","tcm":"胃脘痛病","syndromes":[
   ("肝气犯胃证","L1_near",[("肝胃不和证","single")],""),
   ("脾胃湿热证","L1_exact",[("脾胃湿热证","single")],""),
   ("脾胃虚寒证","L1_near",[("脾胃阳虚证","single")],""),
   ("胃阴不足证","L1_near",[("胃阴虚证","single")],""),
   ("瘀血停胃证","DROP",[],"主干无血瘀对应，按规则丢弃")]},
 {"prefix":"XE","gid":"GL-XE-2023","western":"泄泻","tcm":"泄泻病","syndromes":[
   ("湿热伤中证","L1_near",[("大肠湿热证","single")],""),
   ("食滞肠胃证","L1_near",[("食伤脾胃证","single")],"食滞肠胃→食伤脾胃"),
   ("肝气乘脾证","L1_near",[("肝脾不调证","single")],""),
   ("脾胃虚弱证","L1_near",[("脾气虚证","single")],""),
   ("肾阳虚衰证","L1_near",[("脾肾阳虚证","single")],"")]},
 {"prefix":"FT","gid":"GL-FT-2023","western":"腹痛","tcm":"腹痛病","syndromes":[
   ("饮食积滞证","L1_near",[("食伤脾胃证","single")],""),
   ("瘀血内停证","DROP",[],"主干无血瘀对应，按规则丢弃")]},
 {"prefix":"OT","gid":"GL-OT-2008","western":"呕吐","tcm":"呕吐病","syndromes":[
   ("饮食停滞证","L1_near",[("食伤脾胃证","single")],""),
   ("痰饮内阻证","L1_near",[("湿痰证","single")],""),
   ("肝气犯胃证","L1_near",[("肝胃不和证","single")],""),
   ("脾胃虚寒证","L1_near",[("脾胃阳虚证","single")],""),
   ("胃阴不足证","L1_near",[("胃阴虚证","single")],"")]},
 {"prefix":"WX","gid":"GL-WX-2015","western":"胃下垂","tcm":"胃缓病","syndromes":[
   ("脾虚气陷证","L1_near",[("脾气下陷证","single")],"脾虚气陷→脾气下陷"),
   ("脾胃虚弱证","L1_near",[("脾气虚证","single")],""),
   ("肝胃不和证","L1_exact",[("肝胃不和证","single")],"")]},
 {"prefix":"BX","gid":"GL-BX-2021","western":"便血","tcm":"便血病","syndromes":[
   ("肠道湿热证","L1_near",[("大肠湿热证","single")],""),
   ("脾胃虚寒证","L1_near",[("脾胃阳虚证","single")],""),
   ("气不摄血证","L1_near",[("脾不统血证","single")],"气不摄血→脾不统血")]},
]
DEFERRED = [
 {"guideline_id":"GL-PM-2023","western_disease":"痞满","tcm_disease":"胃痞病","syndrome_id":"PM-D1","syndrome_guideline":"胆胃郁热证","mapping_layer":"L2_composite","reason":"composite_not_used","note":"按精确+低风险口径暂缓","source_url":"https://zxyxh.whuhzzs.com/article/id/663f0acb798df2658cca3d50"},
 {"guideline_id":"GL-PM-2023","western_disease":"痞满","tcm_disease":"胃痞病","syndrome_id":"PM-D2","syndrome_guideline":"脾胃虚弱（寒）证","mapping_layer":"L2_composite","reason":"composite_not_used","note":"按精确+低风险口径暂缓","source_url":"https://zxyxh.whuhzzs.com/article/id/663f0acb798df2658cca3d50"},
 {"guideline_id":"GL-XE-2023","western_disease":"泄泻","tcm_disease":"泄泻病","syndrome_id":"XE-D1","syndrome_guideline":"寒湿内盛证","mapping_layer":"L1_near","reason":"medium_or_high_risk_near","note":"寒湿→脾虚湿困，寒邪成分丢失","source_url":"https://en.whuhzzs.com/data/article/zxyxh/preview/pdf/zgzxyjhxhzz-33-4-435.pdf"},
 {"guideline_id":"GL-FT-2023","western_disease":"腹痛","tcm_disease":"腹痛病","syndrome_id":"FT-D1","syndrome_guideline":"寒邪内阻证","mapping_layer":"L1_near","reason":"medium_or_high_risk_near","note":"寒邪内阻→胃寒，实寒/部位有偏差","source_url":"https://zxyxh.whuhzzs.com/article/doi/10.3969/j.issn.1671-038X.2024.09.02"},
 {"guideline_id":"GL-FT-2023","western_disease":"腹痛","tcm_disease":"腹痛病","syndrome_id":"FT-D2","syndrome_guideline":"湿热壅滞证","mapping_layer":"L1_near","reason":"medium_or_high_risk_near","note":"湿热壅滞→脾胃湿热，壅滞成分弱化","source_url":"https://zxyxh.whuhzzs.com/article/doi/10.3969/j.issn.1671-038X.2024.09.02"},
 {"guideline_id":"GL-FT-2023","western_disease":"腹痛","tcm_disease":"腹痛病","syndrome_id":"FT-D3","syndrome_guideline":"肝郁气滞证","mapping_layer":"L1_near","reason":"medium_or_high_risk_near","note":"肝郁气滞≠肝脾不调","source_url":"https://zxyxh.whuhzzs.com/article/doi/10.3969/j.issn.1671-038X.2024.09.02"},
 {"guideline_id":"GL-FT-2023","western_disease":"腹痛","tcm_disease":"腹痛病","syndrome_id":"FT-D4","syndrome_guideline":"中虚脏寒证","mapping_layer":"L1_near","reason":"medium_or_high_risk_near","note":"中虚脏寒→脾胃阳虚，中虚/寒凝成分弱化","source_url":"https://zxyxh.whuhzzs.com/article/doi/10.3969/j.issn.1671-038X.2024.09.02"},
 {"guideline_id":"GL-OT-2008","western_disease":"呕吐","tcm_disease":"呕吐病","syndrome_id":"OT-D1","syndrome_guideline":"外邪犯胃证","mapping_layer":"L1_near","reason":"medium_or_high_risk_near","note":"外邪犯胃→胃寒，外感表证成分丢失","source_url":"http://medi-guide.meditool.cn/guidepdf/F5FB9070-B063-AA0B-712A-D37A64CB5C9E.pdf"},
]
DISEASE_SYMPTOMS += [
 {"disease_id":"DIS-W-CNAG","western":"慢性非萎缩性胃炎","tcm":"胃痞病/胃脘痛病","subtype":"all","guideline_symptom":"嗳气","a_layer":"嗳气","source_id":"GL-CNAG-2025","source_text":"临床表现：嗳气","needs_review":1,"note":"A层主症补充"},
 {"disease_id":"DIS-W-CNAG","western":"慢性非萎缩性胃炎","tcm":"胃痞病/胃脘痛病","subtype":"all","guideline_symptom":"反酸","a_layer":"泛吐酸水","source_id":"GL-CNAG-2025","source_text":"临床表现：反酸","needs_review":1,"note":"A层主症补充"},
 {"disease_id":"DIS-W-CNAG","western":"慢性非萎缩性胃炎","tcm":"胃痞病/胃脘痛病","subtype":"all","guideline_symptom":"恶心","a_layer":"恶心呕吐","source_id":"GL-CNAG-2025","source_text":"临床表现：恶心","needs_review":1,"note":"A层主症补充"},
 {"disease_id":"DIS-W-PU","western":"消化性溃疡","tcm":"胃脘痛病/胃疡病","subtype":"all","guideline_symptom":"反酸","a_layer":"泛吐酸水","source_id":"GL-PU-2025","source_text":"主症：反酸","needs_review":1,"note":"A层主症补充"},
 {"disease_id":"DIS-W-PU","western":"消化性溃疡","tcm":"胃脘痛病/胃疡病","subtype":"all","guideline_symptom":"嗳气","a_layer":"嗳气","source_id":"GL-PU-2025","source_text":"主症：嗳气","needs_review":1,"note":"A层主症补充"},
 {"disease_id":"DIS-W-PU","western":"消化性溃疡","tcm":"胃脘痛病/胃疡病","subtype":"all","guideline_symptom":"恶心呕吐","a_layer":"恶心呕吐","source_id":"GL-PU-2025","source_text":"主症：恶心呕吐","needs_review":1,"note":"A层主症补充"},
 {"disease_id":"DIS-T-WP","western":"痞满","tcm":"胃痞病","subtype":"all","guideline_symptom":"嗳气","a_layer":"嗳气","source_id":"GL-PM-2023","source_text":"痞满常见症：嗳气","needs_review":1,"note":"A层主症补充"},
 {"disease_id":"DIS-T-WP","western":"痞满","tcm":"胃痞病","subtype":"all","guideline_symptom":"食欲不振","a_layer":"食欲不振","source_id":"GL-PM-2023","source_text":"痞满常见症：纳呆","needs_review":1,"note":"A层主症补充"},
 {"disease_id":"DIS-T-WT","western":"胃痛","tcm":"胃脘痛病","subtype":"all","guideline_symptom":"嗳气","a_layer":"嗳气","source_id":"GL-WT-2024","source_text":"胃痛常见症：嗳气","needs_review":1,"note":"A层主症补充"},
 {"disease_id":"DIS-T-WT","western":"胃痛","tcm":"胃脘痛病","subtype":"all","guideline_symptom":"反酸","a_layer":"泛吐酸水","source_id":"GL-WT-2024","source_text":"胃痛常见症：反酸","needs_review":1,"note":"A层主症补充"},
 {"disease_id":"DIS-T-WT","western":"胃痛","tcm":"胃脘痛病","subtype":"all","guideline_symptom":"腹胀","a_layer":"腹胀","source_id":"GL-WT-2024","source_text":"胃痛常见症：腹胀","needs_review":1,"note":"A层主症补充"},
 {"disease_id":"DIS-T-XE","western":"泄泻","tcm":"泄泻病","subtype":"all","guideline_symptom":"腹痛","a_layer":"腹痛","source_id":"GL-XE-2023","source_text":"泄泻常见症：腹痛","needs_review":1,"note":"A层主症补充"},
 {"disease_id":"DIS-T-XE","western":"泄泻","tcm":"泄泻病","subtype":"all","guideline_symptom":"完谷不化","a_layer":"完谷不化","source_id":"GL-XE-2023","source_text":"泄泻定义：完谷不化","needs_review":1,"note":"A层主症补充"},
 {"disease_id":"DIS-T-FT","western":"腹痛","tcm":"腹痛病","subtype":"all","guideline_symptom":"腹胀","a_layer":"腹胀","source_id":"GL-FT-2023","source_text":"腹痛常见症：腹胀","needs_review":1,"note":"A层主症补充"},
 {"disease_id":"DIS-T-FT","western":"腹痛","tcm":"腹痛病","subtype":"all","guideline_symptom":"嗳气","a_layer":"嗳气","source_id":"GL-FT-2023","source_text":"腹痛常见症：嗳气","needs_review":1,"note":"A层主症补充"},
 {"disease_id":"DIS-T-FT","western":"腹痛","tcm":"腹痛病","subtype":"all","guideline_symptom":"恶心呕吐","a_layer":"恶心呕吐","source_id":"GL-FT-2023","source_text":"腹痛常见症：恶心呕吐","needs_review":1,"note":"A层主症补充"},
 {"disease_id":"DIS-T-OT","western":"呕吐","tcm":"呕吐病","subtype":"all","guideline_symptom":"嗳气","a_layer":"嗳气","source_id":"GL-OT-2008","source_text":"呕吐常见症：嗳气","needs_review":1,"note":"A层主症补充"},
 {"disease_id":"DIS-T-OT","western":"呕吐","tcm":"呕吐病","subtype":"all","guideline_symptom":"食欲不振","a_layer":"食欲不振","source_id":"GL-OT-2008","source_text":"呕吐常见症：纳呆","needs_review":1,"note":"A层主症补充"},
 {"disease_id":"DIS-T-WX","western":"胃下垂","tcm":"胃缓病","subtype":"all","guideline_symptom":"腹胀","a_layer":"腹胀","source_id":"GL-WX-2015","source_text":"胃缓常见症：食后腹胀","needs_review":1,"note":"A层主症补充"},
 {"disease_id":"DIS-T-WX","western":"胃下垂","tcm":"胃缓病","subtype":"all","guideline_symptom":"嗳气","a_layer":"嗳气","source_id":"GL-WX-2015","source_text":"胃缓常见症：嗳气","needs_review":1,"note":"A层主症补充"},
 {"disease_id":"DIS-T-BX","western":"便血","tcm":"便血病","subtype":"all","guideline_symptom":"腹痛","a_layer":"腹痛","source_id":"GL-BX-2021","source_text":"便血常见症：腹痛","needs_review":1,"note":"A层主症补充"},
]
for d in NEW_DISEASES:
    for i,(name,layer,targets,note) in enumerate(d["syndromes"],1):
        SYNDROMES.append({"sid":f"{d['prefix']}-S{i}","gid":d["gid"],"western":d["western"],"tcm":d["tcm"],
                          "name":name,"layer":layer,"primary":[],"secondary":[],"tongue":[],
                          "targets":targets,"formula":[],"note":note or "证型覆盖评估，症状未抽取"})

def split_phrase(s):
    for ch in ["或","，","、","；"]:
        s = s.replace(ch,"|")
    return [x.strip() for x in s.split("|") if len(x.strip())>=2]

PAIN = {"疼痛":"胃脘疼痛","胀痛":"胃脘胀痛","隐痛":"胃脘隐痛","灼痛":"胃脘灼痛","刺痛":"胃脘刺痛","冷痛":"胃脘冷痛","绞痛":"胃脘绞痛"}

def match_atom(text):
    t = PAIN.get(text, text)
    if t in atoms: return t, "exact"
    if t in variants: return variants[t], "exact_alias"
    best = max((a for a in atoms if len(a)>=2 and a in t), key=len, default="")
    if best: return best, "near"
    bestv = max((v for v in variants if len(v)>=2 and v in t), key=len, default="")
    if bestv: return variants[bestv], "near"
    return t, "new"

def write(base, fname, rows, fields):
    path = P("data", base, fname)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path,"w",encoding="utf-8-sig",newline="") as f:
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(rows)

write("official/guideline", "guideline_sources.csv", SOURCES, ["guideline_id","title","version","publisher","source_type","scope","url","accessed"])
write("official/guideline", "guideline_disease_nodes.csv", DISEASES, ["disease_id","name","type","source_id","note"])
write("official/guideline", "guideline_disease_map.csv", DISEASE_MAP, ["western_id","western_name","tcm_id","tcm_name","subtype","note"])
write("curated/pending_review", "guideline_disease_symptom.csv", DISEASE_SYMPTOMS, ["disease_id","western","tcm","subtype","guideline_symptom","a_layer","source_id","source_text","needs_review","note"])

ds_rows=[]; sym_rows=[]; formula_rows=[]; drop_rows=[]
missing_targets=[]
layer_counter=collections.Counter()

for s in SYNDROMES:
    src_url = next(x["url"] for x in SOURCES if x["guideline_id"]==s["gid"])
    if s["layer"]=="DROP":
        drop_rows.append({"guideline_id":s["gid"],"western_disease":s["western"],"tcm_disease":s["tcm"],
                          "syndrome_id":s["sid"],"syndrome_guideline":s["name"],"reason":"no_main_syndrome_counterpart",
                          "review_status":"dropped","note":s["note"],"source_url":src_url})
    else:
        for tname,role in s["targets"]:
            if tname not in synd:
                missing_targets.append(tname); continue
            r=synd[tname]; sc=scope.get(tname,"")
            in99 = 1 if tname in scope else 0
            in37 = 1 if sc in ("脾胃内科","脾胃相关") else 0
            ds_rows.append({"guideline_id":s["gid"],"western_disease":s["western"],"tcm_disease":s["tcm"],
                            "syndrome_id":s["sid"],"syndrome_guideline":s["name"],"mapping_layer":s["layer"],
                            "component_role":role,"sofda_syndrome":tname,"sofda_syndrome_id":r["Syndrome_ID"],
                            "sofda_scope":sc,"in_99_subgraph":in99,"in_main_37":in37,"review_status":"approved","note":s["note"],"source_url":src_url})
        layer_counter[s["layer"]]+=1
    for field,items in [("主症",s["primary"]),("次症",s["secondary"]),("舌脉",s["tongue"])]:
        for phrase in items:
            for seg in split_phrase(phrase):
                atom,status=match_atom(seg)
                sym_rows.append({"guideline_id":s["gid"],"western_disease":s["western"],"syndrome_id":s["sid"],
                                 "syndrome_guideline":s["name"],"field":field,"symptom_text":phrase,
                                 "segment":seg,"atom_guess":atom,"match_status":status,"note":"规则匹配初稿"})
    for f in s["formula"]:
        if f in formulas:
            formula_rows.append({"guideline_id":s["gid"],"western_disease":s["western"],"syndrome_id":s["sid"],
                                 "syndrome_guideline":s["name"],"formula_guideline":f,"formula_status":"in_sofda",
                                 "formula_id_sofda":formulas[f],"target_syndrome":";".join(t for t,_ in s["targets"]),
                                 "note":"指南推荐方在 SoFDA 方剂表中命中"})
        else:
            formula_rows.append({"guideline_id":s["gid"],"western_disease":s["western"],"syndrome_id":s["sid"],
                                 "syndrome_guideline":s["name"],"formula_guideline":f,"formula_status":"missing",
                                 "formula_id_sofda":"","target_syndrome":";".join(t for t,_ in s["targets"]),
                                 "note":"指南推荐方未在 SoFDA 方剂表中；以目标证候的 SoFDA 方剂为准"})

RUNTIME_PREFIX = {"FD":"DIS-W-FD","CAG":"DIS-W-CAG","GERD":"DIS-W-GERD",
                  "IBSD":"DIS-W-IBS","IBSC":"DIS-W-IBS","UC":"DIS-W-UC","CONST":"DIS-W-CONST",
                  "CNAG":"DIS-W-CNAG","PU":"DIS-W-PU","PM":"DIS-T-WP","WT":"DIS-T-WT",
                  "XE":"DIS-T-XE","FT":"DIS-T-FT","OT":"DIS-T-OT","WX":"DIS-T-WX","BX":"DIS-T-BX"}
runtime_rows = []
for r in ds_rows:
    if r["review_status"] != "approved": continue
    prefix = r["syndrome_id"].split("-")[0]
    runtime_rows.append({"disease_id":RUNTIME_PREFIX[prefix],"disease_name":r["western_disease"],
                         "guideline_id":r["guideline_id"],"syndrome_id":r["syndrome_id"],
                         "syndrome_guideline":r["syndrome_guideline"],
                         "sofda_syndrome_id":r["sofda_syndrome_id"],"sofda_syndrome":r["sofda_syndrome"],
                         "mapping_layer":r["mapping_layer"],"component_role":r["component_role"],
                         "review_status":r["review_status"]})

write("official/guideline", "guideline_disease_syndrome.csv", ds_rows, ["guideline_id","western_disease","tcm_disease","syndrome_id","syndrome_guideline","mapping_layer","component_role","sofda_syndrome","sofda_syndrome_id","sofda_scope","in_99_subgraph","in_main_37","review_status","note","source_url"])
write("official/guideline", "disease_syndrome_runtime.csv", runtime_rows, ["disease_id","disease_name","guideline_id","syndrome_id","syndrome_guideline","sofda_syndrome_id","sofda_syndrome","mapping_layer","component_role","review_status"])
# 以下两张表仅用于映射审计/未来 L3，不进入主推理图
write("generated/guideline/audit", "guideline_syndrome_symptom_audit.csv", sym_rows, ["guideline_id","western_disease","syndrome_id","syndrome_guideline","field","symptom_text","segment","atom_guess","match_status","note"])
write("generated/guideline/audit", "guideline_syndrome_formula_audit.csv", formula_rows, ["guideline_id","western_disease","syndrome_id","syndrome_guideline","formula_guideline","formula_status","formula_id_sofda","target_syndrome","note"])
write("curated/rejected", "guideline_mapping_dropped.csv", drop_rows, ["guideline_id","western_disease","tcm_disease","syndrome_id","syndrome_guideline","reason","review_status","note","source_url"])
write("curated/pending_review", "guideline_mapping_deferred.csv", [dict(r, review_status="deferred") for r in DEFERRED], ["guideline_id","western_disease","tcm_disease","syndrome_id","syndrome_guideline","mapping_layer","reason","review_status","note","source_url"])

print("sources:",len(SOURCES))
print("disease nodes:",len(DISEASES))
print("disease map:",len(DISEASE_MAP))
print("disease symptom edges:",len(DISEASE_SYMPTOMS))
print("syndrome defs:",len(SYNDROMES))
print("mapping edges:",len(ds_rows))
print("dropped:",len(drop_rows))
print("layers:",dict(layer_counter))
print("missing targets:",missing_targets)
print("symptom rows:",len(sym_rows),"status:",dict(collections.Counter(r["match_status"] for r in sym_rows)))
print("formula rows:",len(formula_rows),"status:",dict(collections.Counter(r["formula_status"] for r in formula_rows)))
