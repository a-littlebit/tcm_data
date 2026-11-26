import csv, os, collections
BASE = r"d:\workspace\src\tcm\tcm_data"
P = lambda *a: os.path.join(BASE,*a)

GROUPS={"胃痞病","胃脘痛病","腹痛病","泄泻病","便秘病","呕吐病","吐酸病","反胃病","痢疾病","便血病"}
COND={"":set(GROUPS),"便血/肛肠":{"便血病"},"痢疾/便血":{"痢疾病","便血病"},
      "便血/便秘/泄泻/肛肠":{"便血病","便秘病","泄泻病"},
      "泄泻/腹痛":{"泄泻病","腹痛病"},"痢疾":{"痢疾病"},"腹痛/气滞为主":{"腹痛病"},
      "气虚为主":set(GROUPS),"腹痛/湿热为主":{"腹痛病"},
      "胃痞/胃脘痛/腹痛":{"胃痞病","胃脘痛病","腹痛病"},"腹痛":{"腹痛病"},
      "跨系统参考":set(),"跨科室噪声":set()}
def allowed(d,c): return c=="" or d in COND.get(c,set())

# v3 投影规则
pairs=[]
for r in csv.DictReader(open(P("data","processed","projection_weighted_final.csv"),encoding="utf-8-sig")):
    w=float(r["封顶后权重"])
    if w>0: pairs.append([r["TCM-SD证型"],r["SoFDA证候"],w,r["适用条件"]])
OVERRIDE={
 ("湿热蕴结证","脾胃湿热证"):(0.5,"泄泻/腹痛"),
 ("气滞血瘀证","气滞证"):(0.5,"腹痛/气滞为主"),
 ("湿热下注证","大肠湿热证"):(0.5,"便血/便秘/泄泻/肛肠"),
 ("湿热瘀阻证","脾胃湿热证"):(0.6,"腹痛/湿热为主"),
 ("肝郁脾虚证","肝脾不调证"):(0.5,"胃痞/胃脘痛/腹痛"),
 ("脾胃虚寒证","脾胃阳虚证"):(0.8,""),
}
for p in pairs:
    if (p[0],p[1]) in OVERRIDE: p[2],p[3]=OVERRIDE[(p[0],p[1])]
for p in pairs:
    if (p[0],p[1])==("湿热蕴结证","大肠湿热证"): p[3]="痢疾/便血"
ADD=[("气虚不摄证","脾不统血证",0.9,"便血/肛肠"),
     ("气虚血溢证","脾不统血证",0.9,"便血/肛肠"),
     ("气滞血瘀证","血瘀证",0.2,"腹痛"),
     ("湿热瘀阻证","血瘀证",0.2,"腹痛")]
for s,t,w,c in ADD:
    if not any(x[0]==s and x[1]==t for x in pairs): pairs.append([s,t,w,c])

# keep=1 的病例
rows=list(csv.DictReader(open(P("data","processed","cases_filtered.csv"),encoding="utf-8-sig")))
total=collections.Counter(); kept=collections.Counter(); cnt=collections.Counter()
for r in rows:
    d=r["disease_group"]; total[d]+=1
    if r["keep"]=="1":
        kept[d]+=1; cnt[(d,r["syndrome"])]+=1

long=[]; raw=collections.defaultdict(float); case_mapped=collections.Counter()
for d in GROUPS:
    for (dd,s),n in cnt.items():
        if dd!=d or n<3: continue
        ps=[(t,w,c) for src,t,w,c in pairs if src==s and allowed(d,c)]
        if not ps: continue
        case_mapped[d]+=n
        share=n/kept[d]
        for t,w,c in ps:
            long.append({"病名":d,"TCM-SD证型":s,"频次":n,"过滤后占比":round(share,4),
                         "SoFDA证候":t,"投影权重":w,"贡献":round(share*w,6),"适用条件":c})
            raw[(d,t)]+=share*w

p1=P("data","processed","disease_syndrome_prior_filtered.csv")
with open(p1,"w",encoding="utf-8-sig",newline="") as f:
    w=csv.DictWriter(f,fieldnames=list(long[0].keys())); w.writeheader(); w.writerows(long)

by_d=collections.defaultdict(float)
for (d,t),v in raw.items(): by_d[d]+=v
p2=P("data","processed","disease_syndrome_prior_filtered_matrix.csv")
with open(p2,"w",encoding="utf-8-sig",newline="") as f:
    w=csv.writer(f); w.writerow(["病名","SoFDA证候","先验权重_raw","先验权重_norm"])
    for (d,t),v in sorted(raw.items(),key=lambda kv:(kv[0][0],-kv[1])):
        w.writerow([d,t,round(v,6),round(v/by_d[d],6) if by_d[d] else 0])

p3=P("data","processed","disease_coverage_filtered.csv")
with open(p3,"w",encoding="utf-8-sig",newline="") as f:
    w=csv.writer(f); w.writerow(["病名","总病例","过滤保留","保留率","有映射病例","有映射覆盖率","加权覆盖","原始病例加权覆盖","证型数"])
    for d in sorted(GROUPS):
        w.writerow([d,total[d],kept[d],round(kept[d]/total[d],4) if total[d] else 0,
                    case_mapped[d],round(case_mapped[d]/kept[d],4) if kept[d] else 0,
                    round(by_d[d],4),round((kept[d]/total[d])*by_d[d],4) if total[d] else 0,
                    sum(1 for (dd,_) in raw if dd==d)])

# 主干证型覆盖率
scope=list(csv.DictReader(open(P("data","processed","subgraph_scope_v2.csv"),encoding="utf-8-sig")))
covered={t for (_,t),v in raw.items() if v>0}
cats=[
 ("main（37）",lambda r:r["keep_in_main_kg"]=="1"),
 ("classical（34）",lambda r:r["layer"]=="classical"),
 ("classical-脾胃相关（23）",lambda r:r["layer"]=="classical" and r["spleen_stomach_related"]=="1"),
 ("excluded（28）",lambda r:r["layer"]=="excluded"),
 ("全部99",lambda r:True),
]
p4=P("data","processed","syndrome_coverage_filtered.csv")
with open(p4,"w",encoding="utf-8-sig",newline="") as f:
    w=csv.writer(f); w.writerow(["分类","证型总数","被先验覆盖","覆盖率","未覆盖证型"])
    for name,fn in cats:
        ss=[r for r in scope if fn(r)]
        cov=[r for r in ss if r["证候名称"] in covered]
        unc=[r["证候名称"] for r in ss if r["证候名称"] not in covered]
        w.writerow([name,len(ss),len(cov),round(len(cov)/len(ss),4) if ss else 0,"；".join(unc)])

# 明细
p5=P("data","processed","syndrome_coverage_detail.csv")
with open(p5,"w",encoding="utf-8-sig",newline="") as f:
    w=csv.writer(f); w.writerow(["证候","分类","layer","是否覆盖","先验权重合计"])
    for r in scope:
        wt=sum(v for (d,t),v in raw.items() if t==r["证候名称"])
        w.writerow([r["证候名称"],r["scope_class"],r["layer"],1 if wt>0 else 0,round(wt,6)])

print("写入:",p1,p2,p3,p4,p5)
print("\n病名覆盖:")
print("病名\t总\t过滤保留\t保留率\t有映射覆盖\t加权覆盖")
for d in sorted(GROUPS):
    print(f"{d}\t{total[d]}\t{kept[d]}\t{kept[d]/total[d]:.3f}\t{case_mapped[d]/kept[d]:.3f}\t{by_d[d]:.3f}")
print("\n主干证型覆盖:")
for r in csv.DictReader(open(p4,encoding="utf-8-sig")):
    print(f"  {r['分类']}\t{r['被先验覆盖']}/{r['证型总数']}\t{r['覆盖率']}")
print("\n未被覆盖的 main 证型:")
for r in csv.DictReader(open(p4,encoding="utf-8-sig")):
    if r["分类"].startswith("main"):
        print("  "+r["未覆盖证型"])
