"""AOP 10(MIE 667)에 닿는 물질들의 네트워크를 만들고 쌍별 공통 노드를 센다.

노드 세 종류:
    UNIPROT:<acc>   ChEMBL이 기록한 물질의 표적          (실선, DB 기록)
    SYMBOL:<gene>   CTD가 기록한 물질-유전자 상호작용     (실선, DB 기록)
    KE:<id>         AOP-Wiki의 AOP 10 사건                (실선, DB 기록)

물질과 KE를 잇는 변만 분석자의 제안(inferred, 점선)이다. 그 근거는
ChEMBL 표적 UniProt이 MIE 667에 기재된 단백질과 같다는 것이다.

주의: UniProt 일치는 '같은 단백질'을 뜻할 뿐 '같은 결합 부위'나 '같은 방향'을
      뜻하지 않는다. MIE 667은 picrotoxin 부위이며, 벤조디아제핀은 같은 수용체의
      다른 부위(BZD 부위)에 결합하는 양성 조절자다. caveats.md에 기록한다.

실행: python -X utf8 experiment\\02_build_network.py
출력: experiment/results/ 아래 evidence_table.csv, pair_shared_nodes.csv,
      network_summary.md, caveats.md
"""
import csv
from collections import defaultdict
from itertools import combinations
from pathlib import Path

csv.field_size_limit(10_000_000)
ROOT = Path(__file__).resolve().parent.parent
DATA, OUT = ROOT / "data", ROOT / "experiment" / "results"
TARGET_AOP, TARGET_MIE = "10", "667"
PCHEMBL_MIN = 5.0


def rows(p):
    with open(p, encoding="utf-8-sig", newline="") as f:
        yield from csv.DictReader(f)


def g(r, k):
    return (r.get(k) or "").strip()


# ---- 0. 대상 물질: AOP 10 MIE 667에 닿는 것 --------------------------------
focus, strong = set(), set()
for r in rows(OUT / "chem_ke_links.csv"):
    if r["aop_id"] == TARGET_AOP and r["ke_id"] == TARGET_MIE:
        focus.add(r["inchikey"])
        if r["best_pchembl"] and float(r["best_pchembl"]) >= PCHEMBL_MIN:
            strong.add(r["inchikey"])
name_of = {g(r, "inchikey"): g(r, "substance_name") for r in rows(DATA / "chemicals_master.csv")}
print(f"대상 물질 {len(focus)}종 (강한 결합 {len(strong)}종)")

ev = []            # 근거표 행
nodes = defaultdict(set)          # inchikey -> {node_id}
nodes_human = defaultdict(set)

# ---- 1. ChEMBL 표적 ---------------------------------------------------------
seen = set()
for r in rows(DATA / "chembl_activities.csv"):
    ik, up = g(r, "inchikey"), g(r, "target_uniprot")
    if ik not in focus or not up:
        continue
    node, sp = "UNIPROT:" + up, g(r, "species")
    nodes[ik].add(node)
    if sp.lower().startswith("homo"):
        nodes_human[ik].add(node)
    key = (ik, up, g(r, "measure"), sp)
    if key in seen:
        continue
    seen.add(key)
    ev.append(dict(
        source_db="ChEMBL", source_type="chemical", source_id=ik,
        source_name=name_of.get(ik, ""), relation="binds_or_modulates",
        direction="directed", target_type="protein", target_id=node,
        target_name=g(r, "target_name"), edge_kind="observed", species=sp,
        measure=g(r, "measure"), value=g(r, "value"), unit=g(r, "unit"),
        evidence=g(r, "pchembl"), reference=g(r, "pmid"),
        source_url=g(r, "source_url"), retrieved=g(r, "retrieved")))

# ---- 2. CTD 유전자 ----------------------------------------------------------
seen = set()
for r in rows(DATA / "ctd_chem_gene.csv"):
    ik, gene = g(r, "inchikey"), g(r, "gene_name")
    if ik not in focus or not gene:
        continue
    node, sp = "SYMBOL:" + gene, g(r, "organism")
    nodes[ik].add(node)
    if sp.lower().startswith("homo"):
        nodes_human[ik].add(node)
    key = (ik, gene, g(r, "interaction_type"), sp)
    if key in seen:
        continue
    seen.add(key)
    ev.append(dict(
        source_db="CTD", source_type="chemical", source_id=ik,
        source_name=name_of.get(ik, ""), relation=g(r, "interaction_type"),
        direction="directed", target_type="gene", target_id=node, target_name=gene,
        edge_kind="observed", species=sp, measure="", value="", unit="",
        evidence=g(r, "interaction"), reference=g(r, "pmid"),
        source_url=g(r, "source_url"), retrieved=g(r, "retrieved")))

# ---- 3. AOP 10 사슬 + 물질->MIE 제안 변 -------------------------------------
chain = [r for r in rows(DATA / "aop_events.csv") if r["aop_id"] == TARGET_AOP]
for r in chain:
    ev.append(dict(
        source_db="AOP-Wiki", source_type="aop", source_id="AOP:" + TARGET_AOP,
        source_name="AOP 10", relation="contains", direction="directed",
        target_type=g(r, "role"), target_id="KE:" + g(r, "ke_id"),
        target_name=g(r, "title"), edge_kind="observed", species="",
        measure="", value="", unit="", evidence=g(r, "oecd_status"),
        reference="", source_url=g(r, "source_url"), retrieved=g(r, "retrieved")))
for r in rows(DATA / "aop_kers.csv"):
    if r.get("aop_id") != TARGET_AOP:
        continue
    ev.append(dict(
        source_db="AOP-Wiki", source_type="KE", source_id="KE:" + g(r, "upstream_event_id"),
        source_name=g(r, "upstream_title"), relation="leads_to", direction="directed",
        target_type="KE", target_id="KE:" + g(r, "downstream_event_id"),
        target_name=g(r, "downstream_title"), edge_kind="observed", species="",
        measure="", value="", unit="", evidence=g(r, "evidence"), reference="",
        source_url=g(r, "source_url"), retrieved=g(r, "retrieved")))
for ik in sorted(focus):
    nodes[ik].add("KE:" + TARGET_MIE)
    ev.append(dict(
        source_db="ChEMBL+AOP-Wiki", source_type="chemical", source_id=ik,
        source_name=name_of.get(ik, ""), relation="may_affect", direction="undirected",
        target_type="MIE", target_id="KE:" + TARGET_MIE,
        target_name="Binding at picrotoxin site, iGABAR chloride channel",
        edge_kind="inferred",            # 점선: 두 DB를 이어 만든 제안
        species="", measure="", value="", unit="",
        evidence="ChEMBL 표적 UniProt이 MIE 667 기재 단백질과 일치 (결합 부위 미확인)",
        reference="", source_url="", retrieved=""))

with open(OUT / "evidence_table.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(ev[0].keys()))
    w.writeheader()
    w.writerows(ev)

# ---- 4. 쌍별 공통 노드 ------------------------------------------------------
pairs = []
for a, b in combinations(sorted(focus), 2):
    sh = nodes[a] & nodes[b]
    if not sh:
        continue
    up = {n for n in sh if n.startswith("UNIPROT:")}
    sy = {n for n in sh if n.startswith("SYMBOL:")}
    ke = {n for n in sh if n.startswith("KE:")}
    dbs = sum(1 for s in (up, sy, ke) if s)
    pairs.append(dict(
        chem_a=name_of.get(a, a), chem_b=name_of.get(b, b), inchikey_a=a, inchikey_b=b,
        shared_total=len(sh), shared_uniprot=len(up), shared_symbol=len(sy),
        shared_ke=len(ke), shared_human_only=len(nodes_human[a] & nodes_human[b]),
        n_db_types=dbs,
        both_strong="yes" if a in strong and b in strong else "no",
        jaccard=round(len(sh) / len(nodes[a] | nodes[b]), 4),
        shared_examples="; ".join(sorted(sh)[:8])))

pairs.sort(key=lambda d: (-d["n_db_types"], -d["shared_total"], d["chem_a"], d["chem_b"]))
with open(OUT / "pair_shared_nodes.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(pairs[0].keys()))
    w.writeheader()
    w.writerows(pairs)

# ---- 5. 요약 ----------------------------------------------------------------
tot = sorted({p["shared_total"] for p in pairs})
tie = len([p for p in pairs if p["shared_total"] == pairs[0]["shared_total"]])
L = ["# AOP 10 네트워크 — 쌍별 공통 노드", "",
     f"- 대상 물질 {len(focus)}종 (pChEMBL>=5 강한 결합 {len(strong)}종)",
     f"- 근거표 {len(ev):,}행",
     f"- 공통 노드가 1개 이상인 쌍: {len(pairs):,} / {len(focus)*(len(focus)-1)//2}",
     f"- 공통 노드 수의 서로 다른 값: {len(tot)}가지 (최소 {tot[0]}, 최대 {tot[-1]})",
     f"- 1위와 동점인 쌍: {tie}", "",
     "## 상위 15쌍", "",
     "| 물질 A | 물질 B | 공통 | UniProt | CTD | KE | 사람만 | DB종류 | Jaccard |",
     "|---|---|---:|---:|---:|---:|---:|---:|---:|"]
for p in pairs[:15]:
    L.append(f"| {p['chem_a'][:22]} | {p['chem_b'][:22]} | {p['shared_total']} "
             f"| {p['shared_uniprot']} | {p['shared_symbol']} | {p['shared_ke']} "
             f"| {p['shared_human_only']} | {p['n_db_types']} | {p['jaccard']} |")
L += ["", "DB 종류가 2 이상인 쌍은 서로 다른 데이터베이스가 함께 지지하는 연결이다.",
      "UNIPROT 노드와 SYMBOL 노드는 이 버전에서 통합하지 않았다 "
      "(UniProt-Entrez 매핑 필요). 같은 단백질이 두 노드로 셀 수 있다."]
(OUT / "network_summary.md").write_text("\n".join(L), encoding="utf-8")

(OUT / "caveats.md").write_text("\n".join([
    "# 한계와 반례", "",
    "## 1. UniProt 일치 != 결합 부위 일치",
    "AOP 10의 MIE 667은 GABA-A 수용체의 **picrotoxin 부위** 결합이다. "
    "ChEMBL이 기록한 GABA-A 표적 결합은 부위를 구분하지 않으므로, "
    "벤조디아제핀(α/γ 경계의 BZD 부위, 양성 조절자)도 같은 UniProt으로 일치한다.",
    "방향이 반대다. picrotoxin 부위 차단은 Cl- 전도를 낮춰 발작을 유도하고, "
    "벤조디아제핀은 Cl- 전도를 높여 발작을 억제한다.",
    "따라서 물질-MIE 변은 edge_kind=inferred로만 쓰고, 부위와 방향은 "
    "문헌으로 따로 확인해야 한다.", "",
    "## 2. 종 혼재",
    "ChEMBL 활성에 사람과 설치류가 섞여 있다. pair_shared_nodes.csv의 "
    "shared_human_only 열로 사람 자료만 쓴 경우를 따로 볼 수 있다.", "",
    "## 3. 노드 통합 미실시",
    "ChEMBL의 UNIPROT 노드와 CTD의 SYMBOL 노드를 합치지 않았다. "
    "같은 단백질이 두 번 셀 수 있다. UniProt-Entrez 매핑으로 개선 가능.", "",
    "## 4. AOP-Wiki 상태",
    "현재 덤프에 author_status 필드가 없어 do_not_cite=unknown이다. "
    "보고서에 쓰는 AOP는 해당 페이지에서 직접 확인한다.",
]), encoding="utf-8")

print("\n".join(L[:9]))
print(f"\n저장: {OUT}")
