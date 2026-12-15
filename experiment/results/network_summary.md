# AOP 10 네트워크 (v2 — 활성 판정 적용)

- MIE 667 단백질 12개
- MIE 667에 기록이 있는 물질 46종
  - 활성 기록 있음 → 분석 대상 **22종**
  - 비활성 기록뿐 → 제외 **24종** (mie667_membership.csv)
- 근거표 553행
- 공통 노드 1개 이상인 쌍 231 / 231
- 공통 노드 값 17가지 (최소 1, 최대 29), 1위 동점 2쌍

## 상위 15쌍

| A | B | 활성공통 | UniProt | CTD | KE | 전체기록 | Jaccard |
|---|---|---:|---:|---:|---:|---:|---:|
| DIAZEPAM | FLUNITRAZEPAM | 29 | 15 | 13 | 1 | 104 | 0.1871 |
| DIAZEPAM | MIDAZOLAM | 23 | 8 | 14 | 1 | 86 | 0.1211 |
| DIAZEPAM | TRIAZOLAM | 20 | 12 | 7 | 1 | 79 | 0.1299 |
| DIAZEPAM | ALPRAZOLAM | 18 | 13 | 4 | 1 | 150 | 0.1104 |
| FLUNITRAZEPAM | ALPRAZOLAM | 13 | 9 | 3 | 1 | 84 | 0.2031 |
| TRIAZOLAM | ALPRAZOLAM | 13 | 8 | 4 | 1 | 77 | 0.2407 |
| DIAZEPAM | CLONAZEPAM | 12 | 7 | 4 | 1 | 148 | 0.0811 |
| MIDAZOLAM | TRIAZOLAM | 11 | 7 | 3 | 1 | 74 | 0.125 |
| NITRAZEPAM | FLUNITRAZEPAM | 11 | 3 | 7 | 1 | 72 | 0.2444 |
| TRIAZOLAM | FLUNITRAZEPAM | 11 | 9 | 1 | 1 | 69 | 0.1864 |
| DIAZEPAM | MEDAZEPAM | 10 | 3 | 6 | 1 | 65 | 0.0654 |
| DIAZEPAM | NITRAZEPAM | 10 | 4 | 5 | 1 | 136 | 0.0667 |
| DIAZEPAM | NORDAZEPAM | 10 | 8 | 1 | 1 | 84 | 0.068 |
| DIAZEPAM | ESTAZOLAM | 9 | 2 | 6 | 1 | 65 | 0.0621 |
| DIAZEPAM | ETIZOLAM | 9 | 4 | 4 | 1 | 65 | 0.0621 |

## 제외된 물질 (반례)

| 물질 | 비활성 기록 |
|---|---:|
| AMFETAMINE | 2 |
| AMINEPTINE | 2 |
| AMOBARBITAL | 2 |
| BENZFETAMINE | 2 |
| BUTALBITAL | 2 |
| CARISOPRODOL | 2 |
| COCAINE | 2 |
| CODEINE | 2 |
| DEXTROPROPOXYPHENE | 2 |
| DIHYDROCODEINE | 2 |
| ETHINAMATE | 2 |
| GLUTETHIMIDE | 2 |
| HYDROCODONE | 2 |
| LEVORPHANOL2 | 2 |
| MAZINDOL | 2 |
| MEPROBAMATE | 2 |
| METHYPRYLON | 2 |
| OXYCODONE | 2 |
| PEMOLINE | 2 |
| PETHIDINE | 2 |
| PHENCYCLIDINE | 1 |
| PHENMETRAZINE | 2 |
| PHENTERMINE | 2 |
| butobarbital | 1 |