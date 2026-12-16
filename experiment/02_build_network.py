"""AOP 10(MIE 667)에 닿는 물질의 네트워크를 만들고 쌍별 공통 노드를 센다.

v2 변경점 — 활성 판정 추가:
    ChEMBL은 "측정했으나 반응 없음"도 레코드로 남긴다. 예: AC50 > 30 uM.
    v1은 레코드 존재만으로 연결을 세어 코데인·옥시코돈 같은 오피오이드가
    GABA-A에 결합하는 것처럼 나왔다. standard_relation을 읽어 걸러낸다.

판정 규칙:
    pchembl 있음                         -> active
    주석에 not active / inactive 등      -> inactive
    농도형 지표(IC50, Ki, Kd, EC50, AC50)
        relation 이 > 또는 >=            -> inactive  (시험 농도까지 반응 없음)
        값 있음                          -> active
    백분율형 지표(INH, Activity 등) 값 있음 -> active
    그 외                                -> unknown

노드 세 종류:
    UNIPROT:<acc>  ChEMBL 표적      SYMBOL:<gene>  CTD 유전자     KE:<id>  AOP 사건

실행: python -X utf8 experiment\\02_build_network.py
"""
import csv
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

csv.field_size_limit(10_000_000)
ROOT = Path(__file__).resolve().parent.parent
DATA, OUT = ROOT / "data", ROOT / "experiment" / "results"
OUT.mkdir(parents=True, exist_ok=True)

def input_path(name):
    subset = DATA / "subset" / name
    return subset if subset.exists() else DATA / name
AOP, MIE_KE = "10", "667"

CONC = {"IC50", "KI", "KD", "EC50", "AC50", "GI50", "XC50", "ED50", "CC50", "POTENCY", "KB"}
PCT = ("INH", "ACTIVITY", "EFFICACY", "CONTROL", "RESIDUAL")
DEAD = ("not active", "inactive", "inconclusive", "not determined", "no activity")


def rows(p):
    with open(p, encoding="utf-8-sig", newline="") as f:
        yield from csv.DictReader(f)


def g(r, k):
    return (r.get(k) or "").strip()


def activity_call(r):
    if g(r, "pchembl"):
        return "active"
    cmt = (g(r, "activity_comment") + " " + g(r, "data_validity_comment")).lower()
    if any(k in cmt for k in DEAD):
        return "inactive"
    m = (g(r, "standard_measure") or g(r, "measure")).upper()
    rel = g(r, "standard_relation") or g(r, "relation")
    val = g(r, "standard_value") or g(r, "value")
    base = m.split()[0] if m else ""
    if base in CONC:
        if rel in (">", ">="):
            return "inactive"
        return "active" if val else "unknown"
    if any(k in m for k in PCT):
        return "active" if val else "unknown"
    return "unknown"


# ---- MIE 667 단백질 ---------------------------------------------------------
mie_prots, chain = set(), []
ke_title = {}
for r in rows(DATA / "aop_events.csv"):
    if r["aop_id"] != AOP:
        continue
    chain.append(r)
    ke_title[g(r, "ke_id")] = g(r, "title")
    if r["ke_id"] == MIE_KE:
        mie_prots = {p.strip() for p in g(r, "uniprot").split(";") if p.strip()}
print(f"MIE 667 단백질 {len(mie_prots)}개")

name_of = {g(r, "inchikey"): g(r, "substance_name") for r in rows(DATA / "chemicals_master.csv")}

# ---- ChEMBL 1차 통과: MIE 소속 판정 + 노드 수집 ------------------------------
mie_calls = defaultdict(lambda: {"active": 0, "inactive": 0, "unknown": 0, "prots": set(), "best": None})
nodes_all, nodes_act = defaultdict(set), defaultdict(set)
uniprot_name = {}
chembl_rows = []
for r in rows(input_path("chembl_activities.csv")):
    ik, up = g(r, "inchikey"), g(r, "target_uniprot")
    if not ik or not up:
        continue
    if up not in uniprot_name and g(r, "target_name"):
        uniprot_name[up] = g(r, "target_name")   # 복합체 표적은 accession 묶음이 그대로 키
    call = activity_call(r)
    nodes_all[ik].add("UNIPROT:" + up)
    if call == "active":
        nodes_act[ik].add("UNIPROT:" + up)
    if up in mie_prots:
        d = mie_calls[ik]
        d[call] += 1
        if call == "active":
            d["prots"].add(up)
            p = g(r, "pchembl")
            if p and (d["best"] is None or float(p) > d["best"]):
                d["best"] = float(p)
        chembl_rows.append((r, call))

focus = {ik for ik, d in mie_calls.items() if d["active"] > 0}
dropped = {ik for ik, d in mie_calls.items() if d["active"] == 0}
print(f"MIE 667 기록 있는 물질 {len(mie_calls)} -> 활성 {len(focus)}, 제외 {len(dropped)}")

# ---- 제외 목록 (반례 근거) --------------------------------------------------
with open(OUT / "mie667_membership.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["inchikey", "substance_name", "call", "n_active", "n_inactive", "n_unknown",
                "active_proteins", "best_pchembl"])
    for ik, d in sorted(mie_calls.items(), key=lambda kv: (-kv[1]["active"], name_of.get(kv[0], ""))):
        w.writerow([ik, name_of.get(ik, ""), "included" if ik in focus else "excluded_no_active",
                    d["active"], d["inactive"], d["unknown"], ";".join(sorted(d["prots"])),
                    "" if d["best"] is None else f"{d['best']:.2f}"])

# ---- 근거표 -----------------------------------------------------------------
ev, seen = [], set()
for r, call in chembl_rows:
    ik = g(r, "inchikey")
    if ik not in focus:
        continue
    key = (ik, g(r, "target_uniprot"), g(r, "measure"), g(r, "species"), call)
    if key in seen:
        continue
    seen.add(key)
    ev.append(dict(source_db="ChEMBL", source_id=ik, source_name=name_of.get(ik, ""),
                   relation="binds", direction="directed", target_type="protein",
                   target_id="UNIPROT:" + g(r, "target_uniprot"), target_name=g(r, "target_name"),
                   edge_kind="observed", activity_call=call, species=g(r, "species"),
                   measure=g(r, "measure"), rel_sign=g(r, "standard_relation"),
                   value=g(r, "value"), unit=g(r, "unit"), evidence=g(r, "pchembl"),
                   reference=g(r, "pmid"), source_url=g(r, "source_url"), retrieved=g(r, "retrieved")))

seen = set()
for r in rows(input_path("ctd_chem_gene.csv")):
    ik, gene = g(r, "inchikey"), g(r, "gene_name")
    if not gene or ik not in nodes_all:
        continue
    nodes_all[ik].add("SYMBOL:" + gene)
    nodes_act[ik].add("SYMBOL:" + gene)        # CTD는 보고된 상호작용만 수록
    if ik not in focus:
        continue
    key = (ik, gene, g(r, "interaction_type"), g(r, "organism"))
    if key in seen:
        continue
    seen.add(key)
    ev.append(dict(source_db="CTD", source_id=ik, source_name=name_of.get(ik, ""),
                   relation=g(r, "interaction_type"), direction="directed", target_type="gene",
                   target_id="SYMBOL:" + gene, target_name=gene, edge_kind="observed",
                   activity_call="reported", species=g(r, "organism"), measure="", rel_sign="",
                   value="", unit="", evidence=g(r, "interaction"), reference=g(r, "pmid"),
                   source_url=g(r, "source_url"), retrieved=g(r, "retrieved")))

for r in chain:
    ev.append(dict(source_db="AOP-Wiki", source_id="AOP:" + AOP, source_name="AOP 10",
                   relation="contains", direction="directed", target_type=g(r, "role"),
                   target_id="KE:" + g(r, "ke_id"), target_name=g(r, "title"),
                   edge_kind="observed", activity_call="", species="", measure="", rel_sign="",
                   value="", unit="", evidence=g(r, "oecd_status"), reference="",
                   source_url=g(r, "source_url"), retrieved=g(r, "retrieved")))
for r in rows(DATA / "aop_kers.csv"):
    if r.get("aop_id") != AOP:
        continue
    ev.append(dict(source_db="AOP-Wiki", source_id="KE:" + g(r, "upstream_event_id"),
                   source_name=g(r, "upstream_title"), relation="leads_to", direction="directed",
                   target_type="KE", target_id="KE:" + g(r, "downstream_event_id"),
                   target_name=g(r, "downstream_title"), edge_kind="observed", activity_call="",
                   species="", measure="", rel_sign="", value="", unit="",
                   evidence=g(r, "evidence"), reference="", source_url=g(r, "source_url"),
                   retrieved=g(r, "retrieved")))
for ik in sorted(focus):
    nodes_all[ik].add("KE:" + MIE_KE)
    nodes_act[ik].add("KE:" + MIE_KE)
    d = mie_calls[ik]
    prots = ";".join(sorted(d["prots"]))
    best = "" if d["best"] is None else ", best pChEMBL {:.2f}".format(d["best"])
    ev.append(dict(source_db="ChEMBL+AOP-Wiki", source_id=ik, source_name=name_of.get(ik, ""),
                   relation="may_affect", direction="undirected", target_type="MIE",
                   target_id="KE:" + MIE_KE,
                   target_name="Binding at picrotoxin site, iGABAR chloride channel",
                   edge_kind="inferred", activity_call="active", species="", measure="",
                   rel_sign="", value="", unit="",
                   evidence="{} active record{}, proteins {}{}".format(
                       d["active"], "" if d["active"] == 1 else "s", prots, best),
                   reference="", source_url="", retrieved=""))

with open(OUT / "evidence_table.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(ev[0].keys()), lineterminator="\n")
    w.writeheader()
    w.writerows(ev)

# ---- 쌍별 공통 노드 ---------------------------------------------------------
pairs = []
shared_sets = {}
for a, b in combinations(sorted(focus), 2):
    sa, sb = nodes_act[a] & nodes_act[b], nodes_all[a] & nodes_all[b]
    if not sa:
        continue
    shared_sets[(a, b)] = sa
    up = {n for n in sa if n.startswith("UNIPROT:")}
    sy = {n for n in sa if n.startswith("SYMBOL:")}
    ke = {n for n in sa if n.startswith("KE:")}
    pairs.append(dict(chem_a=name_of.get(a, a), chem_b=name_of.get(b, b),
                      inchikey_a=a, inchikey_b=b, shared_active=len(sa),
                      shared_uniprot=len(up), shared_symbol=len(sy), shared_ke=len(ke),
                      shared_any_record=len(sb), n_db_types=sum(1 for s in (up, sy, ke) if s),
                      jaccard=round(len(sa) / len(nodes_act[a] | nodes_act[b]), 4),
                      shared_examples="; ".join(sorted(sa)[:8])))
pairs.sort(key=lambda d: (-d["n_db_types"], -d["shared_active"], d["chem_a"], d["chem_b"]))
with open(OUT / "pair_shared_nodes.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(pairs[0].keys()), lineterminator="\n")
    w.writeheader()
    w.writerows(pairs)

# ---- 쌍별 공통 노드 상세 (잘림 없이 한 노드 한 행) ---------------------------
# pair_shared_nodes.csv의 shared_examples는 알파벳순 앞 8개만 담아 UniProt 노드가
# 통째로 빠진다. 노드 ID 안에도 세미콜론이 있어(복합체 표적) 문자열 파싱으로는
# 복원할 수 없으므로, 분류용 입력은 이 파일을 쓴다. 기존 열과 계산은 그대로 둔다.
PREFIXES = {"UNIPROT:": "UNIPROT", "SYMBOL:": "SYMBOL", "KE:": "KE"}


def node_detail(node):
    prefix = next(p for p in PREFIXES if node.startswith(p))
    body, kind = node[len(prefix):], PREFIXES[prefix]
    if kind == "UNIPROT":
        accs = [x for x in body.split(";") if x]
        return kind, uniprot_name.get(body, ""), len(accs)
    if kind == "SYMBOL":
        return kind, body, 1
    return kind, ke_title.get(body, ""), 1


detail = []
for p in pairs:
    for node in sorted(shared_sets[(p["inchikey_a"], p["inchikey_b"])]):
        kind, node_name, n_acc = node_detail(node)
        detail.append(dict(chem_a=p["chem_a"], chem_b=p["chem_b"], node_id=node,
                           node_type=kind, node_name=node_name, n_accessions=n_acc))

seen_counts = Counter((d["chem_a"], d["chem_b"]) for d in detail)
mismatch = [(p["chem_a"], p["chem_b"], p["shared_active"], seen_counts[(p["chem_a"], p["chem_b"])])
            for p in pairs if seen_counts[(p["chem_a"], p["chem_b"])] != p["shared_active"]]
if mismatch:
    raise ValueError(f"상세 행 수가 shared_active와 다름: {mismatch[:5]}")
with open(OUT / "pair_shared_nodes_detail.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(detail[0].keys()), lineterminator="\n")
    w.writeheader()
    w.writerows(detail)
print(f"공통 노드 상세 {len(detail):,}행 (쌍별 합계 = shared_active 확인)")
missing_name = sum(1 for d in detail if not d["node_name"])
if missing_name:
    print(f"  이름 미상 노드 {missing_name}행 (node_name 공란)")

# ---- 요약 -------------------------------------------------------------------
vals = sorted({p["shared_active"] for p in pairs})
tie = sum(1 for p in pairs if p["shared_active"] == pairs[0]["shared_active"])
L = ["# AOP 10 네트워크 (v2 — 활성 판정 적용)", "",
     f"- MIE 667 단백질 {len(mie_prots)}개",
     f"- MIE 667에 기록이 있는 물질 {len(mie_calls)}종",
     f"  - 활성 기록 있음 → 분석 대상 **{len(focus)}종**",
     f"  - 비활성 기록뿐 → 제외 **{len(dropped)}종** (mie667_membership.csv)",
     f"- 근거표 {len(ev):,}행",
     f"- 공통 노드 1개 이상인 쌍 {len(pairs):,} / {len(focus)*(len(focus)-1)//2}",
     f"- 공통 노드 값 {len(vals)}가지 (최소 {vals[0]}, 최대 {vals[-1]}), 1위 동점 {tie}쌍", "",
     "## 상위 15쌍", "",
     "| A | B | 활성공통 | UniProt | CTD | KE | 전체기록 | Jaccard |",
     "|---|---|---:|---:|---:|---:|---:|---:|"]
for p in pairs[:15]:
    L.append(f"| {p['chem_a'][:20]} | {p['chem_b'][:20]} | {p['shared_active']} | "
             f"{p['shared_uniprot']} | {p['shared_symbol']} | {p['shared_ke']} | "
             f"{p['shared_any_record']} | {p['jaccard']} |")
L += ["", "## 제외된 물질 (반례)", "",
      "| 물질 | 비활성 기록 |", "|---|---:|"]
for ik in sorted(dropped, key=lambda k: name_of.get(k, k)):
    L.append(f"| {name_of.get(ik, ik)[:34]} | {mie_calls[ik]['inactive']} |")
(OUT / "network_summary.md").write_text("\n".join(L), encoding="utf-8", newline="\n")
print("\n".join(L[:10]))
print(f"\n저장: {OUT}")
