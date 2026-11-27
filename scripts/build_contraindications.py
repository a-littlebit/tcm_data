import csv, re, os, collections
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(BASE,*a)

# ---------- 规则数据 ----------
PAIRS_18 = [
 ("甘草","甘遂"),("甘草","大戟"),("甘草","海藻"),("甘草","芫花"),
 ("乌头","贝母"),("乌头","瓜蒌"),("乌头","半夏"),("乌头","白蔹"),("乌头","白及"),
 ("藜芦","人参"),("藜芦","沙参"),("藜芦","丹参"),("藜芦","玄参"),("藜芦","细辛"),("藜芦","芍药"),
]
PAIRS_19 = [
 ("硫黄","朴硝"),("水银","砒霜"),("狼毒","密陀僧"),("巴豆","牵牛"),
 ("丁香","郁金"),("牙硝","三棱"),("川乌草乌","犀角"),("人参","五灵脂"),("官桂","石脂"),
]
PREG_BAN = [
 "巴豆","巴豆霜","牵牛子","黑丑","白丑","甘遂","醋甘遂","大戟","京大戟","红大戟",
 "芫花","醋芫花","商陆","麝香","三棱","醋三棱","莪术","醋莪术","水蛭","虻虫",
 "斑蝥","蟾酥","砒霜","砒石","雄黄","朱砂","轻粉","马钱子","狼毒","密陀僧","水银",
 "川乌","草乌","天南星","白附子",
]
PREG_CAUTION = [
 "桃仁","红花","大黄","枳实","附子","制附子","干姜","肉桂","桂枝","半夏","法半夏","姜半夏","清半夏",
 "天南星","白附子","细辛","牛膝","川芎","益母草","乳香","没药","五灵脂","王不留行",
 "冬葵子","常山","穿山甲","皂角刺","苏木","凌霄花","卷柏","蒲黄","茜草","木通","通草",
 "硫黄","蜈蚣","全蝎",
]
TOXIC = [
 "川乌","草乌","附子","制附子","马钱子","斑蝥","蟾酥","巴豆","巴豆霜","甘遂","醋甘遂",
 "大戟","京大戟","红大戟","芫花","醋芫花","商陆","雄黄","朱砂","轻粉","砒霜","砒石",
 "水银","密陀僧","狼毒","天南星","白附子","半夏","法半夏","姜半夏","全蝎","蜈蚣",
 "水蛭","虻虫","蕲蛇","苦楝皮","苦楝子","关木通","罂粟壳",
]
TOXIC_MINOR = ["细辛","吴茱萸","苦杏仁","桃仁","鸦胆子","川楝子","艾叶","土鳖虫","蛇床子","蒺藜"]

CATEGORY = {
 "乌头": ["川乌","草乌","附子","制附子","黑顺片","白附片","淡附片","炮附片","乌头"],
 "川乌草乌": ["川乌","草乌","制川乌","制草乌","生川乌","生草乌","川乌头","草乌头"],
 "贝母": ["川贝母","浙贝母","平贝母","伊贝母","贝母"],
 "芍药": ["白芍","赤芍","芍药"],
 "沙参": ["南沙参","北沙参","沙参"],
 "瓜蒌": ["瓜蒌","瓜蒌皮","瓜蒌子","瓜蒌仁","全瓜蒌","天花粉"],
 "半夏": ["半夏","法半夏","姜半夏","清半夏","半夏曲","法夏","姜夏","清夏"],
 "甘草": ["甘草","炙甘草","生甘草","甘草梢"],
 "犀角": ["犀角","水牛角"],
 "朴硝": ["芒硝","玄明粉","朴硝","牙硝"],
 "牙硝": ["芒硝","玄明粉","朴硝","牙硝"],
 "官桂": ["肉桂","官桂","桂皮"],
 "石脂": ["赤石脂","白石脂"],
 "牵牛": ["牵牛子","黑丑","白丑"],
 "大戟": ["京大戟","红大戟","大戟"],
 "芫花": ["芫花","醋芫花"],
 "甘遂": ["甘遂","醋甘遂","煨甘遂"],
 "巴豆": ["巴豆","巴豆霜"],
 "狼毒": ["狼毒","白狼毒","红狼毒"],
 "砒霜": ["砒霜","砒石"],
 "硫黄": ["硫黄","制硫黄"],
 "丁香": ["丁香","公丁香","母丁香"],
 "郁金": ["郁金","川郁金","广郁金"],
 "三棱": ["三棱","醋三棱"],
 "人参": ["人参","红参","生晒参"],
 "五灵脂": ["五灵脂","醋五灵脂"],
}
EXPLICIT = {
 "黑顺片":"附子","白附片":"附子","淡附片":"附子","炮附片":"附子",
 "元参":"玄参","法夏":"半夏","姜夏":"半夏","清夏":"半夏",
 "公丁香":"丁香","母丁香":"丁香","川郁金":"郁金","广郁金":"郁金",
 "黑丑":"牵牛子","白丑":"牵牛子","京大戟":"大戟","红大戟":"大戟",
 "南沙参":"沙参","北沙参":"沙参","川贝母":"贝母","浙贝母":"贝母","平贝母":"贝母","伊贝母":"贝母",
 "白芍":"芍药","赤芍":"芍药","红参":"人参","生晒参":"人参",
 "水牛角":"犀角","朴硝":"芒硝","牙硝":"芒硝","官桂":"肉桂",
 "赤石脂":"石脂","白石脂":"石脂","砒石":"砒霜",
}
PREFIXES = ["生","炙","炒","焦","醋","酒","盐","姜","法","清","煨","制","熟","煅","蜜","土","麸","砂","滑石","蛤粉","朱砂","胆汁"]
SUFFIXES = ["片","粉","炭","梢","曲","霜","叶","仁","子","皮","根","茎","花","果"]

def clean(name):
    n = str(name).strip()
    n = re.sub(r"[（(].*?[)）]", "", n)
    n = re.sub(r"\d+.*$", "", n).strip()
    return n

HERB_ROWS = [r for r in csv.DictReader(open(P("data","generated","formula","nodes_herb.csv"),encoding="utf-8-sig")) if r["ingredient_type"]=="herb"]
HERB_NAMES = {r["herb_name"] for r in HERB_ROWS}

def norm(name):
    n = clean(name)
    if n in HERB_NAMES: return n
    if n in EXPLICIT: return EXPLICIT[n]
    for p in PREFIXES:
        if n.startswith(p) and n[len(p):] in HERB_NAMES: return n[len(p):]
    for s in SUFFIXES:
        if n.endswith(s) and n[:-len(s)] in HERB_NAMES: return n[:-len(s)]
    return n

# ---------- 别名表 ----------
alias_rows = []
seen=set()
for raw,canon in EXPLICIT.items():
    if raw in HERB_NAMES and (raw,canon) not in seen:
        alias_rows.append({"原始名":raw,"规范名":canon,"类别":canon,"来源":"药典/教材","备注":"别名/炮制品归并"})
        seen.add((raw,canon))
for raw in HERB_NAMES:
    n = norm(raw)
    if n!=raw and (raw,n) not in seen:
        alias_rows.append({"原始名":raw,"规范名":n,"类别":n,"来源":"规则推断","备注":"去炮制前缀/后缀"})
        seen.add((raw,n))
for cat,members in CATEGORY.items():
    for m in members:
        if m in HERB_NAMES and (m,cat) not in seen:
            alias_rows.append({"原始名":m,"规范名":cat,"类别":cat,"来源":"经典分类","备注":"类别展开"})
            seen.add((m,cat))
with open(P("data","generated","contraindication","herb_alias.csv"),"w",encoding="utf-8-sig",newline="") as f:
    w=csv.DictWriter(f,fieldnames=["原始名","规范名","类别","来源","备注"]); w.writeheader(); w.writerows(alias_rows)

# ---------- 禁忌表 ----------
contra=[]
for a,b in PAIRS_18:
    contra.append({"type":"十八反","herb_a":a,"herb_b":b,"severity":"禁忌","source":"《儒门事亲》十八反/中药学教材","note":"经典配伍禁忌"})
for a,b in PAIRS_19:
    contra.append({"type":"十九畏","herb_a":a,"herb_b":b,"severity":"禁忌","source":"《珍珠囊补遗药性赋》十九畏","note":"经典配伍禁忌"})
for h in PREG_BAN:
    contra.append({"type":"妊娠禁用","herb_a":h,"herb_b":"","severity":"禁用","source":"《中国药典》2020/中药学教材（摘要）","note":"非穷尽；炮制品按基名归并"})
for h in PREG_CAUTION:
    if h in PREG_BAN: continue
    contra.append({"type":"妊娠慎用","herb_a":h,"herb_b":"","severity":"慎用","source":"《中国药典》2020/中药学教材（摘要）","note":"非穷尽；炮制品按基名归并"})
for h in TOXIC:
    contra.append({"type":"有毒","herb_a":h,"herb_b":"","severity":"有毒","source":"《中国药典》2020（摘要）","note":"非穷尽；炮制品毒性可能降低"})
for h in TOXIC_MINOR:
    contra.append({"type":"小毒","herb_a":h,"herb_b":"","severity":"小毒","source":"《中国药典》2020（摘要）","note":"非穷尽"})
with open(P("data","generated","contraindication","herb_contraindication.csv"),"w",encoding="utf-8-sig",newline="") as f:
    w=csv.DictWriter(f,fieldnames=["type","herb_a","herb_b","severity","source","note"]); w.writeheader(); w.writerows(contra)

# ---------- 方剂警告 ----------
edges=list(csv.DictReader(open(P("data","generated","formula","edges_formula_herb.csv"),encoding="utf-8-sig")))
by_f=collections.defaultdict(set); fname={}
for r in edges:
    if r["ingredient_type"]!="herb": continue
    by_f[r["Formula_ID"]].add(norm(r["herb_name"])); fname[r["Formula_ID"]]=r["Formula_name"]

warns=[]
for fid,herbs in by_f.items():
    for a,b in PAIRS_18+PAIRS_19:
        ma=set(herbs)&set(CATEGORY.get(a,[a])); mb=set(herbs)&set(CATEGORY.get(b,[b]))
        if ma and mb:
            typ="十八反" if (a,b) in PAIRS_18 else "十九畏"
            warns.append({"Formula_ID":fid,"Formula_name":fname[fid],"warning_type":typ,
                          "herb_a":a+"("+",".join(sorted(ma))+")",
                          "herb_b":b+"("+",".join(sorted(mb))+")",
                          "severity":"禁忌","source":"经典配伍禁忌","note":"规则命中"})
    for h in set(herbs):
        if h in PREG_BAN:
            warns.append({"Formula_ID":fid,"Formula_name":fname[fid],"warning_type":"妊娠禁用","herb_a":h,"herb_b":"","severity":"禁用","source":"药典/教材摘要","note":"规则命中"})
        elif h in PREG_CAUTION:
            warns.append({"Formula_ID":fid,"Formula_name":fname[fid],"warning_type":"妊娠慎用","herb_a":h,"herb_b":"","severity":"慎用","source":"药典/教材摘要","note":"规则命中"})
        if h in TOXIC:
            warns.append({"Formula_ID":fid,"Formula_name":fname[fid],"warning_type":"有毒","herb_a":h,"herb_b":"","severity":"有毒","source":"药典摘要","note":"规则命中"})
        elif h in TOXIC_MINOR:
            warns.append({"Formula_ID":fid,"Formula_name":fname[fid],"warning_type":"小毒","herb_a":h,"herb_b":"","severity":"小毒","source":"药典摘要","note":"规则命中"})

# 去重
uniq={}
for w in warns:
    k=(w["Formula_ID"],w["warning_type"],w["herb_a"],w["herb_b"])
    uniq[k]=w
warns=list(uniq.values())
warns.sort(key=lambda x:(x["Formula_ID"],x["warning_type"]))
with open(P("data","generated","contraindication","formula_warnings.csv"),"w",encoding="utf-8-sig",newline="") as f:
    w=csv.DictWriter(f,fieldnames=["Formula_ID","Formula_name","warning_type","herb_a","herb_b","severity","source","note"]); w.writeheader(); w.writerows(warns)

# ---------- 覆盖率 ----------
def canon_set(lst): return set(lst)
def matched(c):
    n = norm(c)
    if n in HERB_NAMES: return True
    if n in CATEGORY and any(norm(m) in HERB_NAMES for m in CATEGORY[n]): return True
    return False

cov=[]
for typ,lst in [("十八反",[x for p in PAIRS_18 for x in p]),("十九畏",[x for p in PAIRS_19 for x in p]),
                ("妊娠禁用",PREG_BAN),("妊娠慎用",PREG_CAUTION),("有毒",TOXIC),("小毒",TOXIC_MINOR)]:
    cans=sorted(set(lst)); hit=[c for c in cans if matched(c)]; miss=[c for c in cans if not matched(c)]
    fw={w["Formula_ID"] for w in warns if w["warning_type"]==typ or (typ=="十八反" and w["warning_type"]=="十八反") or (typ=="十九畏" and w["warning_type"]=="十九畏")}
    cov.append({"list_type":typ,"required_herbs":len(cans),"matched_herbs":len(hit),
                "unmatched_herbs":"；".join(miss),"formulas_with_warning":len(fw)})
with open(P("data","generated","contraindication","contraindication_coverage.csv"),"w",encoding="utf-8-sig",newline="") as f:
    w=csv.DictWriter(f,fieldnames=["list_type","required_herbs","matched_herbs","unmatched_herbs","formulas_with_warning"]); w.writeheader(); w.writerows(cov)

print("herb_alias:",len(alias_rows))
print("herb_contraindication:",len(contra))
print("formula_warnings:",len(warns))
print("formulas with any warning:",len({w['Formula_ID'] for w in warns}))
print("warning types:",collections.Counter(w['warning_type'] for w in warns))
print("coverage:")
for r in cov: print("  ",r)
