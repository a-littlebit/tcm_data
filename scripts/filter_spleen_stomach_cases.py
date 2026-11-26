import json, os, random, csv
BASE = r"d:\workspace\src\tcm\tcm_data"
P = lambda *a: os.path.join(BASE,*a)
def jl(p): return [json.loads(l) for l in open(p,encoding="utf-8") if l.strip()]

recs=[]
for x in ["train","dev"]:
    recs += jl(P("data","raw","tcm_sd","extracted",f"{x}.json"))
recs += jl(P("data","raw","tcm_sd","repo","ZY-BERT-main","test.json"))

GROUPS={"胃痞病":{"胃痞病","痞满"},"胃脘痛病":{"胃脘痛病","胃痛"},"腹痛病":{"腹痛病","腹痛"},
        "泄泻病":{"泄泻病"},"便秘病":{"便秘","便秘病","脾系病（便秘病）"},
        "呕吐病":{"呕吐病","呕吐"},"吐酸病":{"吐酸病","吐酸"},"反胃病":{"反胃病"},
        "痢疾病":{"痢疾","外感热病（痢疾病）"},"便血病":{"便血病","便血"}}
gmap={n:g for g,ns in GROUPS.items() for n in ns}

NEG=["月经","经期","经量","痛经","带下","妊娠","怀孕","剖腹","顺产","卵巢","子宫","盆腔","附件","阴道",
     "绝经","崩漏","取环","上环","人流","药流","宫外孕","输卵管","宫颈","妇科",
     "骨折","车祸","摔伤","外伤","刀刺","坠落","砸伤","扭伤"]
POS={
 "胃痞病":["胃脘","胃痞","痞满","痞闷","胀满","嗳气","反酸","烧心","纳呆","食少","恶心","呕吐","上腹","剑下","早饱","餐后饱胀","胃镜","胃炎","溃疡","消化"],
 "胃脘痛病":["胃脘","胃痛","上腹","中上腹","剑下","剑突下","反酸","烧心","嗳气","纳呆","恶心","呕吐","胃镜","胃炎","溃疡","消化"],
 "腹痛病":["胃脘","胃痛","上腹","中上腹","剑下","剑突下","脐周","反酸","烧心","嗳气","痞满","纳呆","恶心","呕吐","腹泻","便溏","便秘","胃镜","肠镜","胃炎","溃疡","反流","食管","十二指肠","结肠","直肠","消化"],
 "泄泻病":["大便次数","大便不成形","次数增多","大便变细","稀便","水样便","便溏","腹泻","完谷不化","里急后重","粘液","脓血","肠鸣","结肠","直肠","肠镜","消化"],
 "便秘病":["排便困难","大便难解","大便困难","大便干结","便秘","排便次数","排便不畅","排便不尽","排便费力","数日一行","羊矢","燥屎","痔","肛裂"],
 "便血病":["便血","大便带血","血便","脓血便","黑便","柏油样","大便发黑","下血","咖啡色便","暗红色血","肛内肿物","痔","肛门","胃镜","肠镜","消化","溃疡"],
 "呕吐病":["呕吐","恶心","干呕","食入即吐","胃内容物","反酸","嗳气","胃脘","上腹","纳呆","胃镜","消化"],
 "吐酸病":["反酸","泛酸","吐酸","吞酸","烧心","胸骨后灼热","嗳气","胃脘","上腹","反流","食管","胃镜","消化"],
 "反胃病":["反胃","朝食暮吐","暮食朝吐","宿食不化","食入即吐","呕吐","胃脘","上腹","腹胀","胃镜","消化"],
 "痢疾病":["痢疾","里急后重","脓血便","粘液脓血","下痢","赤白","腹痛","腹泻","大便次数","肠镜","结肠","直肠","消化"],
}
TH={"胃痞病":2,"胃脘痛病":2,"腹痛病":3,"泄泻病":2,"便秘病":1,"便血病":1,
    "呕吐病":2,"吐酸病":2,"反胃病":1,"痢疾病":1}

def count(text, words): return sum(1 for w in words if w in text)
def evaluate(r, d):
    chief=str(r.get("chief_complaint",""))
    desc=str(r.get("description",""))[:150]
    pos=2*count(chief,POS[d])+count(desc,POS[d])
    neg=2*count(chief,NEG)+count(desc,NEG)
    keep=(pos>=TH[d] and neg==0) or (pos>=TH[d]+2 and neg==1)
    return keep,pos,neg

out=[]; byd={g:[] for g in GROUPS}
for r in recs:
    d=gmap.get(r.get("lcd_name"))
    if not d: continue
    k,p,n=evaluate(r,d)
    byd[d].append(r)
    out.append({"user_id":r.get("user_id"),"disease_group":d,"raw_lcd_name":r.get("lcd_name"),
                "syndrome":r.get("norm_syndrome",""),"keep":int(k),"pos":p,"neg":n})
with open(P("data","processed","cases_filtered.csv"),"w",encoding="utf-8-sig",newline="") as f:
    w=csv.DictWriter(f,fieldnames=list(out[0].keys())); w.writeheader(); w.writerows(out)
print("写入: data/processed/cases_filtered.csv", len(out))

print("\n病名\t总\t保留\t剔除\t保留率\t保留抽样假阳\t剔除抽样假阴")
for d in GROUPS:
    cases=byd[d]
    kept=[r for r in cases if evaluate(r,d)[0]]
    dropped=[r for r in cases if not evaluate(r,d)[0]]
    ks=random.Random(42).sample(kept,min(50,len(kept))) if kept else []
    ds=random.Random(42).sample(dropped,min(50,len(dropped))) if dropped else []
    fp=sum(1 for r in ks if evaluate(r,d)[2]>0)
    fn=sum(1 for r in ds if evaluate(r,d)[1]>=TH[d]+1)
    rate=100*len(kept)/len(cases) if cases else 0
    print(f"{d}\t{len(cases)}\t{len(kept)}\t{len(dropped)}\t{rate:.1f}%\t{fp}/{len(ks)}\t{fn}/{len(ds)}")

print("\n各病名 2 条保留 + 2 条剔除样例：")
for d in GROUPS:
    print(f"\n=== {d} ===")
    kept=[r for r in byd[d] if evaluate(r,d)[0]]
    dropped=[r for r in byd[d] if not evaluate(r,d)[0]]
    for tag,pool in [("保留",kept),("剔除",dropped)]:
        for r in random.Random(7).sample(pool,min(2,len(pool))):
            k,p,n=evaluate(r,d)
            print(f"  [{tag}] pos={p} neg={n} | {str(r.get('chief_complaint',''))[:50]} | {str(r.get('description',''))[:90]}")
