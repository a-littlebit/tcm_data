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

COND_MATCH={"":set(GROUPS),"便血/肛肠":{"便血病"},"泄泻/腹痛":{"泄泻病","腹痛病"},
            "痢疾":{"痢疾病"},"腹痛/气滞为主":{"腹痛病"},"气虚为主":set(GROUPS),
            "腹痛/湿热为主":{"腹痛病"},"跨系统参考":set(),"跨科室噪声":set()}

# 1) 加权投影表
proj=[]
for r in csv.DictReader(open(P("data","processed","projection_weighted_final.csv"),encoding="utf-8-sig")):
    w=float(r["封顶后权重"])
    if w<=0: continue
    proj.append((r["TCM-SD证型"],r["SoFDA证候"],w,r["适用条件"]))
print("生效投影:",len(proj))

def allowed(d,cond):
    return cond=="" or d in COND_MATCH.get(cond,set())

# 2) 全部病历计数
recs=[]
for s in ["train","dev"]: recs += jl(P("data","raw","tcm_sd","extracted",f"{s}.json"))
recs += jl(P("data","raw","tcm_sd","repo","ZY-BERT-main","test.json"))
cnt=collections.Counter(); total=collections.Counter()
for r in recs:
    d=gmap.get(r["lcd_name"])
    if not d: continue
    s=norm(r["norm_syndrome"]); cnt[(d,s)]+=1; total[d]+=1

# 3) 聚合
long=[]; raw=collections.defaultdict(float); srcs=collections.defaultdict(list); freq=collections.defaultdict(int)
case_covered=collections.Counter()
for d in GROUPS:
    for (dd,s),n in cnt.items():
        if dd!=d or n<3: continue
        pairs=[(t,w,c) for src,t,w,c in proj if src==s and allowed(d,c)]
        if not pairs: continue
        case_covered[d]+=n
        share=n/total[d]
        for t,w,c in pairs:
            contrib=share*w
            long.append({"病名":d,"TCM-SD证型":s,"频次":n,"病名内占比":round(share,4),
                         "SoFDA证候":t,"投影权重":w,"贡献":round(contrib,6),"适用条件":c})
            raw[(d,t)]+=contrib; freq[(d,t)]+=n
            if s not in srcs[(d,t)]: srcs[(d,t)].append(s)

p1=P("data","processed","disease_syndrome_prior_weighted.csv")
with open(p1,"w",encoding="utf-8-sig",newline="") as f:
    w=csv.DictWriter(f,fieldnames=list(long[0].keys())); w.writeheader(); w.writerows(long)
print("长表:",len(long),"写入:",p1)

# 4) 矩阵 + 归一化
by_d=collections.defaultdict(float)
for (d,t),v in raw.items(): by_d[d]+=v
p2=P("data","processed","disease_syndrome_prior_weighted_matrix.csv")
with open(p2,"w",encoding="utf-8-sig",newline="") as f:
    w=csv.writer(f); w.writerow(["病名","SoFDA证候","先验权重_raw","先验权重_norm","总频次","来源证型"])
    for (d,t),v in sorted(raw.items(),key=lambda kv:(kv[0][0],-kv[1])):
        w.writerow([d,t,round(v,6),round(v/by_d[d],6) if by_d[d] else 0,freq[(d,t)],"；".join(srcs[(d,t)][:5])])
print("矩阵:",len(raw),"写入:",p2)

# 5) 覆盖率
p3=P("data","processed","disease_coverage_weighted.csv")
with open(p3,"w",encoding="utf-8-sig",newline="") as f:
    w=csv.writer(f); w.writerow(["病名","总病例","有生效投影的病例","病例覆盖率","加权质量","证型数"])
    for d in GROUPS:
        w.writerow([d,total[d],case_covered[d],round(case_covered[d]/total[d],4) if total[d] else 0,
                    round(by_d[d],4),sum(1 for (dd,_),v in raw.items() if dd==d)])
print("覆盖率写入:",p3)

# 6) 与简单 1:1 先验对比 Top3
simple=collections.defaultdict(list)
for r in csv.DictReader(open(P("data","processed","disease_syndrome_prior_matrix.csv"),encoding="utf-8-sig")):
    simple[r["病名"]].append(r)
wmat=collections.defaultdict(list)
for r in csv.DictReader(open(p2,encoding="utf-8-sig")):
    wmat[r["病名"]].append(r)
print("\n病名\t简单Top3\t加权Top3")
for d in ["胃痞病","胃脘痛病","腹痛病","泄泻病","便秘病","便血病"]:
    s="、".join(f"{x['SoFDA证候']}{float(x['先验权重']):.2f}" for x in sorted(simple[d],key=lambda x:-float(x['先验权重']))[:3])
    w3="、".join(f"{x['SoFDA证候']}{float(x['先验权重_norm']):.2f}" for x in sorted(wmat[d],key=lambda x:-float(x['先验权重_norm']))[:3])
    print(f"{d}\t{s}\t{w3}")
