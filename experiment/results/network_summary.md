# AOP 10 네트워크 — 쌍별 공통 노드

- 대상 물질 46종 (pChEMBL>=5 강한 결합 21종)
- 근거표 11,105행
- 공통 노드가 1개 이상인 쌍: 1,035 / 1035
- 공통 노드 수의 서로 다른 값: 58가지 (최소 27, 최대 345)
- 1위와 동점인 쌍: 1

## 상위 15쌍

| 물질 A | 물질 B | 공통 | UniProt | CTD | KE | 사람만 | DB종류 | Jaccard |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| AMFETAMINE | COCAINE | 345 | 60 | 284 | 1 | 70 | 3 | 0.0961 |
| DIAZEPAM | ALPRAZOLAM | 150 | 145 | 4 | 1 | 124 | 3 | 0.4792 |
| DIAZEPAM | CLONAZEPAM | 148 | 143 | 4 | 1 | 118 | 3 | 0.5051 |
| DIAZEPAM | LORAZEPAM | 141 | 135 | 5 | 1 | 114 | 3 | 0.4716 |
| DIAZEPAM | NITRAZEPAM | 136 | 130 | 5 | 1 | 115 | 3 | 0.4533 |
| NITRAZEPAM | ALPRAZOLAM | 126 | 123 | 2 | 1 | 106 | 3 | 0.6462 |
| DIAZEPAM | AMOBARBITAL | 124 | 122 | 1 | 1 | 103 | 3 | 0.4218 |
| PHENCYCLIDINE | COCAINE | 116 | 56 | 59 | 1 | 61 | 3 | 0.0711 |
| DIAZEPAM | AMFETAMINE | 107 | 72 | 34 | 1 | 71 | 3 | 0.0422 |
| DIAZEPAM | FLUNITRAZEPAM | 104 | 90 | 13 | 1 | 90 | 3 | 0.3502 |
| DIAZEPAM | COCAINE | 97 | 60 | 36 | 1 | 60 | 3 | 0.0547 |
| OXYCODONE | AMFETAMINE | 96 | 57 | 38 | 1 | 55 | 3 | 0.0382 |
| PHENCYCLIDINE | AMFETAMINE | 95 | 56 | 38 | 1 | 55 | 3 | 0.0392 |
| OXYCODONE | COCAINE | 90 | 58 | 31 | 1 | 58 | 3 | 0.0515 |
| DIAZEPAM | MIDAZOLAM | 86 | 71 | 14 | 1 | 65 | 3 | 0.2493 |

DB 종류가 2 이상인 쌍은 서로 다른 데이터베이스가 함께 지지하는 연결이다.
UNIPROT 노드와 SYMBOL 노드는 이 버전에서 통합하지 않았다 (UniProt-Entrez 매핑 필요). 같은 단백질이 두 노드로 셀 수 있다.