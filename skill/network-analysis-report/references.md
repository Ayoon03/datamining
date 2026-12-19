# External references

Literature and public-body sources used in addition to the databases.
Blogs and sources without traceable origin are excluded (course requirement).

Retrieved: 2026-12-16

---

## R1 — Fipronil poisoning managed with diazepam (clinical, primary)

Mohamed F, et al. Acute human self-poisoning with the N-phenylpyrazole
insecticide fipronil — a GABA-A-gated chloride channel blocker.
*Journal of Toxicology: Clinical Toxicology.* 2004;42(7).
DOI: 10.1081/CLT-200041784 · PMID: 15641641

**Supports:** Fipronil poisoning presents with vomiting, agitation and seizures.
In a prospective series of seven self-poisoning cases, two patients had
non-sustained generalised tonic-clonic seizures (peak plasma fipronil 1600 and
3744 ug/L) and both were managed with diazepam without complications.

**Use in report:** Direct clinical evidence for the Fipronil x diazepam pair.
This is the only source that links the two in a patient setting.

> 메모: 6쌍 중 디아제팜 쌍이 문헌으로 확인된다는 근거. 본문 Results 또는
> Discussion에서 교차쌍 표 바로 뒤에 인용.

---

## R2 — AOP 10 as published by OECD (public body, primary source of the DB record)

OECD. Adverse Outcome Pathway on Binding to the Picrotoxin Site of Ionotropic
GABA Receptors Leading to Epileptic Seizures in Adult Brain.
*OECD Series on Adverse Outcome Pathways No. 11.* OECD Publishing, Paris; 2019.
https://www.oecd.org/content/dam/oecd/en/publications/reports/2019/07/adverse-outcome-pathway-on-binding-to-the-picrotoxin-site-of-ionotropic-gaba-receptors-leading-to-epileptic-seizures-in-adult-brain_d5500269/9226875e-en.pdf

**Supports:** Picrotoxin and fipronil are both listed as stressors with High
evidence. Non-competitive channel blockers including picrotoxin, lindane,
alpha-endosulfan and fipronil act by binding at or near the central pore of the
receptor complex.

**Use in report:** Methods section. Confirms the AOP-Wiki records against their
original publication rather than relying on the database export alone.

> 메모: AOP-Wiki에서 긁은 데이터의 1차 출처. "DB 기록 → 원출처 확인"의 증거.

---

## R3 — Fipronil antagonises mammalian GABA-A, at a site distinct from picrotoxin

Ikeda T, Zhao X, Nagata K, Kono Y, Shono T, Yeh JZ, Narahashi T. Fipronil
modulation of gamma-aminobutyric acid(A) receptors in rat dorsal root ganglion
neurons. *Journal of Pharmacology and Experimental Therapeutics.*
2001;296(3):914-921. PMID: 11181924
(verified against the PubMed record, 2026-12-17)

**Supports:** Fipronil suppresses GABA-induced whole-cell currents in both closed
and activated receptor states. Co-application experiments with picrotoxinin
showed that fipronil and picrotoxinin do not compete for the same binding site.

**Use in report:** Limitations. The AOP names the molecular initiating event as
binding to the picrotoxin site, but fipronil acts at a distinct site on the same
channel. The match established here is at receptor level, not binding-site level.

> 메모: caveats.md의 "ChEMBL은 결합 부위를 구분하지 않는다"를 문헌이 독립적으로
> 확인해주는 자리. DB 라벨과 전기생리 근거가 어긋나는 지점.

---

## R4 — Subunit composition determines fipronil sensitivity (alpha-6)

Soualah Z, Taly A, Crespin L, Saulais O, Henrion D, Legendre C, Tricoire-Leignel H, Legros C, Mattei C. GABA-A Receptor Subunit Composition Drives Its Sensitivity to the Insecticide Fipronil. *Frontiers in Neuroscience.* 2021;15:768466.
DOI: 10.3389/fnins.2021.768466 · PMC8668240

**Supports:** Fipronil acts as a non-competitive antagonist (negative allosteric
modulator) on ternary mammalian GABA-A receptors, inhibiting GABA currents at
micromolar concentrations. The gamma/delta subunit incorporation drives the
level of inhibition.

**Use in report:** Mechanism, and species/concentration limitation. Matches the
ChEMBL hit on Q16445 (GABRA6) for fipronil.

> 메모: ChEMBL 일치 3종 중 Q16445가 바로 alpha-6. 이 논문과 정확히 맞물림.

---

## R5 — Benzodiazepines as first-line for seizures from another AOP 10 stressor

Moon JM, Chun BJ, Lee SD. In-hospital outcomes and delayed neurologic sequelae
of seizure-related endosulfan poisoning. *Seizure: European Journal of
Epilepsy.* 2017;51:43-49. DOI: 10.1016/j.seizure.2017.07.009
(verified against the publisher record, 2026-12-17)

**Supports:** Benzodiazepines are recommended as first-line agents for
seizure-related endosulfan poisoning; lorazepam administration was independently
associated with preventing progression to refractory status epilepticus.

**Use in report:** Generalisation. The antagonistic pattern is not specific to
fipronil but applies across AOP 10 stressors that block the same channel.

> 메모: 6쌍이 우연이 아니라는 논거. 엔도설판도 AOP 10 stressor.

---

## R6 — Supporting review (optional)

Berdowska A, Bandurska K. Health Hazards Associated with Exposure to Endosulfan: A Mini-Review. *Toxics.* 2025;13(6):455. DOI: 10.3390/toxics13060455. PMID: 40559928.
https://www.mdpi.com/2305-6304/13/6/455

**Supports:** Endosulfan lowers the seizure threshold through central nervous
system hyperstimulation. Benzodiazepines and barbiturates are described as
first- and second-line drugs; there is no known antidote.

**Use in report:** Optional supporting citation for R5. Also supports the point
that no validated antidote exists, which bounds the detoxification claim.

---

## Limitations these sources impose

1. **Binding site is not identical.** AOP 10's MIE is binding to the picrotoxin
   site, but fipronil does not compete with picrotoxinin for that site (R3).
   The shared node established from ChEMBL is a shared receptor, not a shared
   site. ChEMBL does not resolve binding sites.

2. **Species selectivity and concentration.** Fipronil has higher affinity for
   insect than mammalian GABA receptors, and mammalian inhibition occurs at
   micromolar concentrations (R1, R4). Any interaction inferred here is bounded
   to high-exposure conditions.

3. **No validated antidote.** Benzodiazepines are symptomatic anticonvulsant
   treatment, not an antidote (R6). Computational candidates from this analysis
   are not clinically validated antidotes and must not be used for poisoning
   management or medication decisions.

---

## Argument chain

```
AOP 10 (OECD No. 11)            fipronil = High-evidence stressor
  v  ChEMBL                     activity against 3 human GABA-A subunits
  v  electrophysiology (R3, R4) non-competitive antagonism
                                (distinct site from picrotoxin)
  v  clinical (R1)              fipronil seizures managed with diazepam
  v  generalisation (R5, R6)    benzodiazepines first-line for endosulfan too
  =  antagonistic (mitigating) interaction candidates, 6 pairs
```

## Before submission

- Verify that R4 and R6 author metadata remains complete and record any needed bibliographic corrections.
