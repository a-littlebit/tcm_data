import csv, os, collections
BASE = r"d:\workspace\src\tcm\tcm_data"
P = lambda *a: os.path.join(BASE,*a)

def load(f):
    return list(csv.DictReader(open(P("data","processed",f), encoding="utf-8-sig")))

synd = {r["证候名称"]: r for r in load("sofda_syndrome_detail_cn.csv")}
scope = {r["证候名称"]: r["scope_class"] for r in load("subgraph_scope_v2.csv")}
formulas = {r["Formula_name"]: r["Formula_ID"] for r in load("nodes_formula.csv")}
atoms = {r["原子词"] for r in load("symptom_atomic_index.csv")}
variants = {}
for r in load("synonym_map.csv"):
    for v in r["同义/变体"].split("；"):
        if v.strip(): variants[v.strip()] = r["规范词"]
EXTRA = {"善叹息":"善太息","手足不温":"四肢不温","稀溏":"大便稀溏","食少":"食欲不振","纳呆":"食欲不振","疲乏":"倦怠乏力"}
variants.update(EXTRA)

SOURCES = [
 {"guideline_id":"GL-FD-2025","title":"国际中医临床实践指南 功能性消化不良","version":"SCM 92-2025","publisher":"世界中联（WFCMS）","source_type":"国际组织标准","scope":"功能性消化不良","url":"https://www.wfcms.org/public/filespath/files/f91840910aa41d03eae8d32224b7dfb9.pdf","accessed":"2026-11-26"},
 {"guideline_id":"GL-CAG-2025","title":"慢性萎缩性胃炎中西医结合诊疗专家共识（2025年）","version":"2025","publisher":"中国中西医结合学会消化系统疾病专业委员会","source_type":"专家共识","scope":"慢性萎缩性胃炎","url":"https://zxyxh.whuhzzs.com/article/doi/10.3969/j.issn.1671-038X.2025.03.04","accessed":"2026-11-26"},
 {"guideline_id":"STD-GBT15657-2021","title":"中医病证分类与代码","version":"GB/T 15657-2021","publisher":"国家市场监督管理总局/国家标准化管理委员会","source_type":"国家标准","scope":"病名/证候代码","url":"https://zynj.shutcm.edu.cn/_upload/article/files/66/b4/b34a95604d04b0bf686251b2d317/56a493cd-be7f-4b69-b21e-25ccd61a9ebd.pdf","accessed":"2026-11-26"},
]

DISEASES = [
 {"disease_id":"DIS-W-FD","name":"功能性消化不良","type":"western","source_id":"GL-FD-2025","note":"PDS/EPS/混合型"},
 {"disease_id":"DIS-W-CAG","name":"慢性萎缩性胃炎","type":"western","source_id":"GL-CAG-2025","note":""},
 {"disease_id":"DIS-T-WP","name":"胃痞病","type":"tcm","source_id":"GB/T 15657-2021","note":"对应 FD-PDS；CAG 常见"},
 {"disease_id":"DIS-T-WT","name":"胃脘痛病","type":"tcm","source_id":"GB/T 15657-2021","note":"对应 FD-EPS；CAG 疼痛为主"},
]
DISEASE_MAP = [
 {"western_id":"DIS-W-FD","western_name":"功能性消化不良","tcm_id":"DIS-T-WP","tcm_name":"胃痞病","subtype":"PDS","note":"餐后不适综合征 → 胃痞"},
 {"western_id":"DIS-W-FD","western_name":"功能性消化不良","tcm_id":"DIS-T-WT","tcm_name":"胃脘痛病","subtype":"EPS","note":"上腹痛综合征 → 胃痛"},
 {"western_id":"DIS-W-FD","western_name":"功能性消化不良","tcm_id":"DIS-T-WP","tcm_name":"胃痞病","subtype":"PDS-EPS重叠","note":"混合型以胃痞为主，兼胃痛"},
 {"western_id":"DIS-W-CAG","western_name":"慢性萎缩性胃炎","tcm_id":"DIS-T-WP","tcm_name":"胃痞病","subtype":"primary","note":"CAG 以上腹饱胀/痞满为主"},
 {"western_id":"DIS-W-CAG","western_name":"慢性萎缩性胃炎","tcm_id":"DIS-T-WT","tcm_name":"胃脘痛病","subtype":"pain-predominant","note":"CAG 以上腹痛为主"},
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
]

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

def write(fname, rows, fields):
    with open(P("data","processed",fname),"w",encoding="utf-8-sig",newline="") as f:
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(rows)

write("guideline_sources.csv", SOURCES, ["guideline_id","title","version","publisher","source_type","scope","url","accessed"])
write("guideline_disease_nodes.csv", DISEASES, ["disease_id","name","type","source_id","note"])
write("guideline_disease_map.csv", DISEASE_MAP, ["western_id","western_name","tcm_id","tcm_name","subtype","note"])
write("guideline_disease_symptom.csv", DISEASE_SYMPTOMS, ["disease_id","western","tcm","subtype","guideline_symptom","a_layer","source_id","source_text","needs_review","note"])

ds_rows=[]; prior_rows=[]; sym_rows=[]; formula_rows=[]; drop_rows=[]
missing_targets=[]
layer_counter=collections.Counter()

for s in SYNDROMES:
    src_url = next(x["url"] for x in SOURCES if x["guideline_id"]==s["gid"])
    if s["layer"]=="DROP":
        drop_rows.append({"guideline_id":s["gid"],"western_disease":s["western"],"tcm_disease":s["tcm"],
                          "syndrome_id":s["sid"],"syndrome_guideline":s["name"],"reason":"no_main_syndrome_counterpart",
                          "note":s["note"],"source_url":src_url})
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
                            "sofda_scope":sc,"in_99_subgraph":in99,"in_main_37":in37,"note":s["note"],"source_url":src_url})
            prior_rows.append({"disease_id":"DIS-W-FD" if "FD" in s["sid"] else "DIS-W-CAG",
                               "disease_name":s["western"],"guideline_id":s["gid"],"syndrome_id":s["sid"],
                               "syndrome_guideline":s["name"],"sofda_syndrome_id":r["Syndrome_ID"],
                               "sofda_syndrome":tname,"mapping_layer":s["layer"],"weight":"","weight_status":"待定（分层已完成）"})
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

write("guideline_disease_syndrome.csv", ds_rows, ["guideline_id","western_disease","tcm_disease","syndrome_id","syndrome_guideline","mapping_layer","component_role","sofda_syndrome","sofda_syndrome_id","sofda_scope","in_99_subgraph","in_main_37","note","source_url"])
write("disease_syndrome_prior_guideline.csv", prior_rows, ["disease_id","disease_name","guideline_id","syndrome_id","syndrome_guideline","sofda_syndrome_id","sofda_syndrome","mapping_layer","weight","weight_status"])
# 以下两张表仅用于映射审计/未来 L3，不进入主推理图
write("audit/guideline_syndrome_symptom_audit.csv", sym_rows, ["guideline_id","western_disease","syndrome_id","syndrome_guideline","field","symptom_text","segment","atom_guess","match_status","note"])
write("audit/guideline_syndrome_formula_audit.csv", formula_rows, ["guideline_id","western_disease","syndrome_id","syndrome_guideline","formula_guideline","formula_status","formula_id_sofda","target_syndrome","note"])
write("guideline_mapping_dropped.csv", drop_rows, ["guideline_id","western_disease","tcm_disease","syndrome_id","syndrome_guideline","reason","note","source_url"])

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
