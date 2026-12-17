"""ChEMBL 표적과 AOP-Wiki Key Event 단백질의 겹침을 계산한다.

연결 경로:
    화학물질(InChIKey) --[ChEMBL assay]--> UniProt --[AOP-Wiki]--> KE --> AOP --> AO

ChEMBL의 물질-표적 변과 AOP-Wiki의 KE-단백질 변은 각 DB가 기록한 관계(observed)다.
둘을 이어 만든 "이 물질이 이 KE에 관여할 수 있다"는 분석자의 제안(inferred)이며,
그림에서 점선으로 그린다.

실행: .venv\\Scripts\\python -X utf8 experiment\\01_target_overlap.py
출력: experiment/results/ 아래 chem_ke_links.csv, ao_candidates.csv, overlap_summary.md
"""
import csv
from collections import defaultdict
from pathlib import Path

csv.field_size_limit(10_000_000)

ROOT = Path(__file__).resolve().parent.parent
DATA, OUT = ROOT / "data", ROOT / "experiment" / "results"
OUT.mkdir(parents=True, exist_ok=True)

PCHEMBL_MIN = 5.0          # pChEMBL 5 = IC50/Ki/EC50 10 uM. 고신뢰 부분집합 기준


def require(name):
    """이 스크립트는 전체 파일이 있어야 한다.

    02_build_network.py / 03_bonus.py 는 `data/subset/` 의 46종 서브셋으로도 돌지만,
    01은 그 46종을 **찾아내는** 선별 단계다. 서브셋으로 돌리면 입력이 곧 출력이 되어
    (320종 중 92종 -> 46종) 숫자가 달라지므로 서브셋 대체를 허용하지 않는다.
    커밋된 `experiment/results/` 의 산출물이 전체 파일로 돌린 공식 결과다.
    """
    path = DATA / name
    if not path.exists():
        raise SystemExit(
            f"[01_target_overlap] 필요한 전체 파일이 없다: {path}\n"
            "  이 파일은 용량 때문에 .gitignore 로 제외돼 있다 (README '용량 때문에 제외한 파일').\n"
            "  복원: python -X utf8 data/collect_all.py  (조회 조건은 data/SOURCES.md)\n"
            "  data/subset/ 의 서브셋은 이 선별 단계의 결과물이므로 입력으로 쓰지 않는다.\n"
            "  재수집 없이 결과만 필요하면 커밋된 experiment/results/overlap_summary.md,\n"
            "  chem_ke_links.csv, ao_candidates.csv 를 그대로 쓴다. 보고서 작성에는 이 산출물만 있으면 된다."
        )
    return path


def rows(name):
    with open(require(name), encoding="utf-8-sig", newline="") as f:
        yield from csv.DictReader(f)


def g(r, k):
    return (r.get(k) or "").strip()


# ---- 1. AOP-Wiki: UniProt -> KE -------------------------------------------
prot_kes = defaultdict(set)                     # uniprot -> {ke_id}
prot_meta = {}                                  # uniprot -> (symbol, species)
for r in rows("aop_event_proteins.csv"):
    up, ke = g(r, "uniprot"), g(r, "ke_id")
    if not up or not ke:
        continue
    prot_kes[up].add(ke)
    prot_meta.setdefault(up, (g(r, "hgnc_symbol"), g(r, "species")))

# ---- 2. AOP-Wiki: KE -> AOP, 제목, 역할 / AOP -> AO ------------------------
ke_aops, ke_title = defaultdict(set), {}
aop_ao, aop_do_not_cite = {}, {}
for r in rows("aop_events.csv"):
    ke, aop, role = g(r, "ke_id"), g(r, "aop_id"), g(r, "role")
    if ke:
        ke_aops[ke].add(aop)
        ke_title.setdefault(ke, g(r, "title"))
    if aop:
        aop_do_not_cite.setdefault(aop, g(r, "do_not_cite") or "unknown")
        if "adverse" in role.lower() or role.upper() == "AO":
            aop_ao[aop] = g(r, "title")

# ---- 3. 물질명 --------------------------------------------------------------
name_of = {g(r, "inchikey"): g(r, "substance_name") for r in rows("chemicals_master.csv")}
n_master = len([k for k in name_of if k])

# ---- 4. ChEMBL: InChIKey -> UniProt (스트리밍) ------------------------------
# (inchikey, uniprot) -> [assay 수, 최고 pchembl, {species}]
pairs = defaultdict(lambda: [0, None, set()])
chem_targets = defaultdict(set)
n_act = 0
for r in rows("chembl_activities.csv"):
    n_act += 1
    ik, up = g(r, "inchikey"), g(r, "target_uniprot")
    if not ik or not up:
        continue
    chem_targets[ik].add(up)
    rec = pairs[(ik, up)]
    rec[0] += 1
    try:
        p = float(g(r, "pchembl"))
        if rec[1] is None or p > rec[1]:
            rec[1] = p
    except ValueError:
        pass
    sp = g(r, "species")
    if sp:
        rec[2].add(sp)

# ---- 5. 교집합 --------------------------------------------------------------
links = []                                      # 물질 x KE
hit_chems, hit_prots = set(), set()
for (ik, up), (n, best_p, spp) in pairs.items():
    if up not in prot_kes:
        continue
    hit_chems.add(ik)
    hit_prots.add(up)
    sym, aop_sp = prot_meta[up]
    for ke in sorted(prot_kes[up]):
        for aop in sorted(ke_aops.get(ke, {""})):
            links.append({
                "inchikey": ik,
                "substance_name": name_of.get(ik, ""),
                "uniprot": up,
                "hgnc_symbol": sym,
                "ke_id": ke,
                "ke_title": ke_title.get(ke, ""),
                "aop_id": aop,
                "ao_title": aop_ao.get(aop, ""),
                "do_not_cite": aop_do_not_cite.get(aop, "unknown"),
                "n_chembl_activities": n,
                "best_pchembl": "" if best_p is None else f"{best_p:.2f}",
                "chembl_species": ";".join(sorted(spp)),
                "aop_species": aop_sp,
                "edge_kind": "inferred",        # DB 두 개를 이어 만든 연결
            })

links.sort(key=lambda d: (d["aop_id"], d["ke_id"], d["substance_name"]))
with open(OUT / "chem_ke_links.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(links[0].keys()) if links else ["inchikey"])
    w.writeheader()
    w.writerows(links)

# ---- 6. AO 후보 순위 --------------------------------------------------------
by_aop = defaultdict(lambda: {"chems": set(), "kes": set(), "strong": set()})
for d in links:
    b = by_aop[d["aop_id"]]
    b["chems"].add(d["inchikey"])
    b["kes"].add(d["ke_id"])
    if d["best_pchembl"] and float(d["best_pchembl"]) >= PCHEMBL_MIN:
        b["strong"].add(d["inchikey"])

cands = sorted(by_aop.items(), key=lambda kv: (-len(kv[1]["chems"]), kv[0]))
with open(OUT / "ao_candidates.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f)
    w.writerow(["aop_id", "ao_title", "n_chemicals", f"n_chemicals_pchembl>={PCHEMBL_MIN}",
                "n_kes_hit", "do_not_cite", "example_chemicals"])
    for aop, b in cands:
        ex = sorted({name_of.get(i, i) for i in b["chems"]})[:6]
        w.writerow([aop, aop_ao.get(aop, ""), len(b["chems"]), len(b["strong"]),
                    len(b["kes"]), aop_do_not_cite.get(aop, "unknown"), "; ".join(ex)])

# ---- 7. 요약 ----------------------------------------------------------------
lines = [
    "# ChEMBL x AOP-Wiki 표적 겹침",
    "",
    f"- ChEMBL 활동 행: {n_act:,}",
    f"- ChEMBL 표적이 있는 물질: {len(chem_targets)} / master {n_master}",
    f"- AOP-Wiki KE에 연결된 UniProt: {len(prot_kes)}",
    "",
    f"**AOP 단백질에 닿는 물질: {len(hit_chems)}**",
    f"**겹친 UniProt: {len(hit_prots)}**",
    f"- 물질 x KE 연결: {len(links):,}행",
    f"- 닿는 AOP: {len(by_aop)}개",
    "",
    "## 상위 AO 후보",
    "",
    "| AOP | AO | 물질 수 | 강한 활성 | KE 수 |",
    "|---|---|---:|---:|---:|",
]
for aop, b in cands[:15]:
    lines.append(f"| {aop} | {aop_ao.get(aop,'')[:60]} | {len(b['chems'])} "
                 f"| {len(b['strong'])} | {len(b['kes'])} |")
lines += ["", f"전체 순위는 ao_candidates.csv, 물질별 근거는 chem_ke_links.csv.",
          "", "ChEMBL 변과 AOP 변은 각 DB가 기록한 관계이고, 둘을 이은 물질-KE 연결은 "
          "분석자의 제안(inferred)이다."]
(OUT / "overlap_summary.md").write_text("\n".join(lines), encoding="utf-8")

print("\n".join(lines[:12]))
print(f"\n저장: {OUT}")
