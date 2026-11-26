import csv, json, re, os, collections
BASE = r"d:\workspace\src\tcm\tcm_data"
P = lambda *a: os.path.join(BASE,*a)
def norm(s):
    s = re.sub(r"\s+","",str(s)).strip()
    return s.replace("虛","虚").replace("證","证").replace("証","证")
def jl(p): return [json.loads(l) for l in open(p,encoding="utf-8") if l.strip()]

# 病种分组
GROUPS={"胃痞病":{"胃痞病","痞满"},"胃脘痛病":{"胃脘痛病","胃痛"},"腹痛病":{"腹痛病","腹痛"},
        "泄泻病":{"泄泻病"},"便秘病":{"便秘","便秘病","脾系病（便秘病）"},
        "呕吐病":{"呕吐病","呕吐"},"吐酸病":{"吐酸病","吐酸"},"反胃病":{"反胃病"},
        "痢疾病":{"痢疾","外感热病（痢疾病）"},"便血病":{"便血病","便血"}}
gmap={n:g for g,ns in GROUPS.items() for n in ns}

# 候选证候（42 个生效投影目标）
targets={r["SoFDA证候"] for r in csv.DictReader(open(P("data","processed","projection_weighted_final.csv"),encoding="utf-8-sig")) if float(r["封顶后权重"])>0}
print("候选证候:",len(targets))

# 对齐表（精确/异名/近义）
align={}
for r in csv.DictReader(open(P("data","processed","tcm_sd_sofda_syndrome_align.csv"),encoding="utf-8-sig")):
    if r["匹配方式"]!="unmapped" and r["SoFDA证候名称"]:
        align[r["TCM-SD证型"]]=(r["SoFDA证候名称"],r["匹配方式"])

# 少量手工映射（只给高频缺口，1:1）
MANUAL={
 "肝胃郁热证":"胃热证",
 "湿热蕴结证":"脾胃湿热证",
 "湿热瘀阻证":"脾胃湿热证",
 "脾胃不和证":"肝胃不和证",
 "湿热下注证":"大肠湿热证",
 "气虚不摄证":"脾不统血证",
 "气滞血瘀证":"气滞证",
 "气虚血瘀证":"气虚证",
 "津亏热结证":"大肠津亏证",
}

# 全部病历
recs=[]
for s in ["train","dev"]: recs += jl(P("data","raw","tcm_sd","extracted",f"{s}.json"))
recs += jl(P("data","raw","tcm_sd","repo","ZY-BERT-main","test.json"))

long=[]; coverage=[]
for g in GROUPS:
    cases=[r for r in recs if gmap.get(r["lcd_name"])==g]
    total=len(cases)
    cnt=collections.Counter(norm(r["norm_syndrome"]) for r in cases)
    kept=0
    for s,n in cnt.most_common():
        if n < 3: continue
        if s in align:
            t,m=align[s]; method=m
        elif s in MANUAL and MANUAL[s] in targets:
            t=MANUAL[s]; method="手工"
        else:
            continue
        if t not in targets: continue
        long.append({"病名":g,"TCM-SD证型":s,"频次":n,"病名内占比":round(n/total,4),"SoFDA证候":t,"映射方式":method})
        kept+=n
    coverage.append({"病名":g,"总病例":total,"已映射病例":kept,"覆盖率":round(kept/total,4) if total else 0,
                     "保留证型数":sum(1 for x in long if x["病名"]==g)})

p1=P("data","processed","disease_syndrome_prior_simple.csv")
with open(p1,"w",encoding="utf-8-sig",newline="") as f:
    w=csv.DictWriter(f,fieldnames=list(long[0].keys())); w.writeheader(); w.writerows(long)
print("长表:",len(long),"写入:",p1)

p2=P("data","processed","disease_coverage_simple.csv")
with open(p2,"w",encoding="utf-8-sig",newline="") as f:
    w=csv.DictWriter(f,fieldnames=list(coverage[0].keys())); w.writeheader(); w.writerows(coverage)
print("覆盖率表:",len(coverage),"写入:",p2)

# 矩阵：病名 × SoFDA证候
mat=collections.defaultdict(float); srcs=collections.defaultdict(list); freq=collections.defaultdict(int)
for x in long:
    k=(x["病名"],x["SoFDA证候"]); mat[k]+=x["病名内占比"]; freq[k]+=x["频次"]
    if x["TCM-SD证型"] not in srcs[k]: srcs[k].append(x["TCM-SD证型"])
p3=P("data","processed","disease_syndrome_prior_matrix.csv")
with open(p3,"w",encoding="utf-8-sig",newline="") as f:
    w=csv.writer(f); w.writerow(["病名","SoFDA证候","先验权重","总频次","来源证型"])
    for (g,t),v in sorted(mat.items(),key=lambda kv:(kv[0][0],-kv[1])):
        w.writerow([g,t,round(v,4),freq[(g,t)],"；".join(srcs[(g,t)][:5])])
print("矩阵:",len(mat),"写入:",p3)

print("\n病种覆盖率:")
for c in coverage:
    print(f"  {c['病名']}\t{c['总病例']}\t{c['已映射病例']}\t{100*c['覆盖率']:.1f}%\t证型数={c['保留证型数']}")
