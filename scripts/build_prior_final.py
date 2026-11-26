import csv, json, re, os, collections
BASE = r"d:\workspace\src\tcm\tcm_data"
P = lambda *a: os.path.join(BASE,*a)
def norm(s):
    s = re.sub(r"\s+","",str(s)).strip()
    return s.replace("虛","虚").replace("證","证").replace("証","证")
def jl(p): return [json.loads(l) for l in open(p,encoding="utf-8") if l.strip()]

GROUPS={"胃痞病":{"胃痞病","痞满"},"胃脘痛病":{"胃脘痛病","胃痛"},"腹痛病":{"腹痛病","腹痛"},
        "泄泻病":{"泄泻病"},"便秘病":{"便秘","便秘病","脾系病（便秘病）"},
        "呕吐病":{"呕吐病","呕吐"},"吐酸病":{"吐酸病","吐酸"},"反胃病":{"反胃病"},
        "痢疾病":{"痢疾","外感热病（痢疾病）"},"便血病":{"便血病","便血"}}
gmap={n:g for g,ns in GROUPS.items() for n in ns}
COND={"":set(GROUPS),"便血/肛肠":{"便血病"},"痢疾/便血":{"痢疾病","便血病"},
      "便血/便秘/泄泻/肛肠":{"便血病","便秘病","泄泻病"},
      "泄泻/腹痛":{"泄泻病","腹痛病"},"痢疾":{"痢疾病"},"腹痛/气滞为主":{"腹痛病"},
      "气虚为主":set(GROUPS),"腹痛/湿热为主":{"腹痛病"},
      "胃痞/胃脘痛/腹痛":{"胃痞病","胃脘痛病","腹痛病"},"腹痛":{"腹痛病"},
      "跨系统参考":set(),"跨科室噪声":set()}
def allowed(d,c): return c=="" or d in COND.get(c,set())

# 基础投影
pairs=[]
for r in csv.DictReader(open(P("data","processed","projection_weighted_final.csv"),encoding="utf-8-sig")):
    w=float(r["封顶后权重"])
    if w>0: pairs.append([r["TCM-SD证型"],r["SoFDA证候"],w,r["适用条件"]])

# v2 修正
OVERRIDE={
 ("湿热蕴结证","脾胃湿热证"):(0.5,"泄泻/腹痛"),
 ("气滞血瘀证","气滞证"):(0.5,"腹痛/气滞为主"),
 ("湿热下注证","大肠湿热证"):(0.5,"便血/便秘/泄泻/肛肠"),
 ("湿热瘀阻证","脾胃湿热证"):(0.6,"腹痛/湿热为主"),
 ("肝郁脾虚证","肝脾不调证"):(0.5,"胃痞/胃脘痛/腹痛"),
 ("脾胃虚寒证","脾胃阳虚证"):(0.8,""),
}
for p in pairs:
    k=(p[0],p[1])
    if k in OVERRIDE: p[2],p[3]=OVERRIDE[k]
# 湿热蕴结→大肠湿热：允许便血
for p in pairs:
    if (p[0],p[1])==("湿热蕴结证","大肠湿热证"): p[3]="痢疾/便血"

# v3 补同义缺口 + 腹痛血瘀分量
ADD=[
 ("气虚不摄证","脾不统血证",0.9,"便血/肛肠"),
 ("气虚血溢证","脾不统血证",0.9,"便血/肛肠"),
 ("气滞血瘀证","血瘀证",0.2,"腹痛"),
 ("湿热瘀阻证","血瘀证",0.2,"腹痛"),
]
targets={p[1] for p in pairs}
for s,t,w,c in ADD:
    if not any(x[0]==s and x[1]==t for x in pairs):
        pairs.append([s,t,w,c])

# 计数
recs=[]
for x in ["train","dev"]: recs += jl(P("data","raw","tcm_sd","extracted",f"{x}.json"))
recs += jl(P("data","raw","tcm_sd","repo","ZY-BERT-main","test.json"))
cnt=collections.Counter(); total=collections.Counter()
for r in recs:
    d=gmap.get(r["lcd_name"])
    if not d: continue
    cnt[(d,norm(r["norm_syndrome"]))]+=1; total[d]+=1

long=[]; raw=collections.defaultdict(float); case_cov=collections.Counter()
for d in GROUPS:
    for (dd,s),n in cnt.items():
        if dd!=d or n<3: continue
        ps=[(t,w,c) for src,t,w,c in pairs if src==s and allowed(d,c)]
        if not ps: continue
        case_cov[d]+=n
        share=n/total[d]
        for t,w,c in ps:
            long.append({"病名":d,"TCM-SD证型":s,"频次":n,"病名内占比":round(share,4),
                         "SoFDA证候":t,"投影权重":w,"贡献":round(share*w,6),"适用条件":c})
            raw[(d,t)]+=share*w

p1=P("data","processed","disease_syndrome_prior_v3.csv")
with open(p1,"w",encoding="utf-8-sig",newline="") as f:
    w=csv.DictWriter(f,fieldnames=list(long[0].keys())); w.writeheader(); w.writerows(long)
by_d=collections.defaultdict(float)
for (d,t),v in raw.items(): by_d[d]+=v
p2=P("data","processed","disease_syndrome_prior_v3_matrix.csv")
with open(p2,"w",encoding="utf-8-sig",newline="") as f:
    w=csv.writer(f); w.writerow(["病名","SoFDA证候","先验权重_raw","先验权重_norm"])
    for (d,t),v in sorted(raw.items(),key=lambda kv:(kv[0][0],-kv[1])):
        w.writerow([d,t,round(v,6),round(v/by_d[d],6) if by_d[d] else 0])
p3=P("data","processed","disease_coverage_v3.csv")
with open(p3,"w",encoding="utf-8-sig",newline="") as f:
    w=csv.writer(f); w.writerow(["病名","总病例","有生效投影病例","病例覆盖率","加权质量"])
    for d in GROUPS:
        w.writerow([d,total[d],case_cov[d],round(case_cov[d]/total[d],4),round(by_d[d],4)])

v1={r["病名"]:r for r in csv.DictReader(open(P("data","processed","disease_coverage_weighted.csv"),encoding="utf-8-sig"))}
v2={r["病名"]:r for r in csv.DictReader(open(P("data","processed","disease_coverage_v2.csv"),encoding="utf-8-sig"))}
print("病名\tv1质量\tv2质量\tv3质量\tv3覆盖\t通过0.7?")
for d in sorted(GROUPS):
    m1=float(v1[d]["加权质量"]); m2=float(v2[d]["加权质量"]); m3=by_d[d]
    print(f"{d}\t{m1:.3f}\t{m2:.3f}\t{m3:.3f}\t{case_cov[d]/total[d]:.3f}\t{'是' if m3>=0.7 else '否'}")
print("\n写入:",p1,p2,p3)
