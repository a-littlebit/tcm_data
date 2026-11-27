import csv, re, os, collections
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(BASE,*a)

# 1) 方剂表
fr = [r for r in csv.DictReader(open(P("data","raw","sofda","sofda_formula.xls"),encoding="utf-8"), delimiter="\t") if r.get("Formula_ID")]
chain = list(csv.DictReader(open(P("data","generated","sofda","tcm_syndrome_formula_chain.csv"),encoding="utf-8-sig")))
synd = list(csv.DictReader(open(P("data","generated","sofda","sofda_syndrome_detail_cn.csv"),encoding="utf-8-sig")))
synd_id = {r["证候名称"]: r["Syndrome_ID"] for r in synd}

def tokens(s):
    return [x.strip() for x in re.split(r"[,，、;；]", str(s)) if x.strip()]

def norm_comp(s):
    return tuple(sorted(tokens(s)))

DOSAGE = [
 ("注射液","注射剂","现代剂型"),("口服液","口服液","现代剂型"),("糖浆","糖浆剂","现代剂型"),
 ("合剂","合剂","现代剂型"),("胶囊","胶囊剂","现代剂型"),("颗粒","颗粒剂","现代剂型"),
 ("冲剂","颗粒剂","现代剂型"),("片","片剂","现代剂型"),("栓","栓剂","现代剂型"),
 ("汤","汤剂","传统剂型"),("散","散剂","传统剂型"),("丸","丸剂","传统剂型"),
 ("丹","丹剂","传统剂型"),("膏","膏剂","传统剂型"),("酒","酒剂","传统剂型"),
 ("茶","茶剂","传统剂型"),("露","露剂","传统剂型"),
]
def dosage(name):
    for suf, form, typ in DOSAGE:
        if name.endswith(suf): return form, typ
    return "unknown", "未标注"

CHEM = ["维生素","盐酸","硫酸","苯甲酸","亚硫酸","磷酸","氢氧化","氯化","葡萄糖","咖啡因",
        "扑尔敏","麻黄碱","水杨酸","硼砂","硼酸","甘油","乙醇","硬脂酸","滑石粉","二氧化","氧化"]
def ing_type(name):
    if re.search(r"[A-Za-z]", name) or re.search(r"\d", name): return "chemical"
    if any(k in name for k in CHEM): return "chemical"
    if re.search(r"[()（）]", name): return "processed"
    return "herb"

name_count = collections.Counter(r["Formula_name"] for r in fr)
name_to_rows = collections.defaultdict(list)
for r in fr: name_to_rows[r["Formula_name"]].append(r)

# 2) 方剂节点
node_rows=[]
for r in fr:
    form, typ = dosage(r["Formula_name"])
    node_rows.append({
        "Formula_ID": r["Formula_ID"], "Formula_name": r["Formula_name"], "Formula_name_en": r["Formula_name_en"],
        "dosage_form": form, "formula_type": typ,
        "herb_count": len(tokens(r.get("component",""))),
        "syndrome_count": len([x for x in r.get("syndrome_name","").split(";") if x.strip()]),
        "name_missing": 1 if re.fullmatch(r"Formula\d+", r["Formula_name"]) else 0,
        "name_duplicate": 1 if name_count[r["Formula_name"]]>1 else 0,
        "source": "SoFDA",
    })
with open(P("data","generated","formula","nodes_formula.csv"),"w",encoding="utf-8-sig",newline="") as f:
    w=csv.DictWriter(f,fieldnames=list(node_rows[0].keys())); w.writeheader(); w.writerows(node_rows)

# 3) 中药节点 + 方剂-中药边
herb_freq=collections.Counter(); herb_formulas=collections.defaultdict(set); herb_example={}
edge_rows=[]
for r in fr:
    seen=set()
    for i,h in enumerate(tokens(r.get("component","")),1):
        typ=ing_type(h)
        herb_freq[h]+=1
        if r["Formula_ID"] not in seen:
            herb_formulas[h].add(r["Formula_ID"]); seen.add(r["Formula_ID"])
        herb_example.setdefault(h,r["Formula_name"])
        edge_rows.append({"Formula_ID":r["Formula_ID"],"Formula_name":r["Formula_name"],
                          "herb_name":h,"position":i,"ingredient_type":typ})
herb_rows=[]
for h,c in herb_freq.most_common():
    herb_rows.append({"herb_name":h,"ingredient_type":ing_type(h),"frequency":c,
                      "formula_count":len(herb_formulas[h]),
                      "has_parentheses":1 if re.search(r"[()（）]",h) else 0,
                      "example_formula":herb_example[h]})
with open(P("data","generated","formula","nodes_herb.csv"),"w",encoding="utf-8-sig",newline="") as f:
    w=csv.DictWriter(f,fieldnames=list(herb_rows[0].keys())); w.writeheader(); w.writerows(herb_rows)
with open(P("data","generated","formula","edges_formula_herb.csv"),"w",encoding="utf-8-sig",newline="") as f:
    w=csv.DictWriter(f,fieldnames=list(edge_rows[0].keys())); w.writeheader(); w.writerows(edge_rows)

# 4) 证候-方剂边
edge_sf=[]; ambiguous=0
for row in chain:
    name=row["方剂"].strip()
    if not name: continue
    sid=synd_id.get(row["证候"].strip(),"")
    cands=name_to_rows.get(name,[])
    if not cands: continue
    fid=cands[0]["Formula_ID"]; amb=0
    if len(cands)>1:
        target=norm_comp(row.get("方剂组成",""))
        exact=[x for x in cands if norm_comp(x.get("component",""))==target]
        if exact: fid=exact[0]["Formula_ID"]
        else: amb=1; ambiguous+=1
    edge_sf.append({"Syndrome_ID":sid,"证候":row["证候"].strip(),"Formula_ID":fid,
                    "方剂":name,"source":"SoFDA","ambiguous_name":amb})
with open(P("data","generated","formula","edges_syndrome_formula.csv"),"w",encoding="utf-8-sig",newline="") as f:
    w=csv.DictWriter(f,fieldnames=list(edge_sf[0].keys())); w.writeheader(); w.writerows(edge_sf)

print("nodes_formula:",len(node_rows))
print("nodes_herb:",len(herb_rows))
print("edges_formula_herb:",len(edge_rows))
print("edges_syndrome_formula:",len(edge_sf))
print("ambiguous formula edges:",ambiguous)
print("herb types:",collections.Counter(r["ingredient_type"] for r in herb_rows))
print("missing syndrome_id:",sum(1 for r in edge_sf if not r["Syndrome_ID"]))
