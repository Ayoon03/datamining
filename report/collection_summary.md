# 수집 결과

검증 시각: 2026-12-04T18:15:04.438908+09:00

## 입력

원본 373행 → 단일 구조 없는 34행 제외 → 중복 InChIKey 19행 병합 → 고유 InChIKey 320개. excluded.csv는 제외·중복 합계 53행이다. master에는 unresolved 후보 2개가 포함되며 수집 결과에도 원본 상태를 유지했다.

## 저장 레코드

| 파일 | 행 수 |
| --- | ---: |
| [chembl_activities.csv](../data/chembl_activities.csv) | 30,924 |
| [no_chembl.csv](../data/no_chembl.csv) | 69 |
| [ctd_chem_gene.csv](../data/ctd_chem_gene.csv) | 31,803 |
| [ctd_chem_disease.csv](../data/ctd_chem_disease.csv) | 91,070 |
| [aops.csv](../data/aops.csv) | 604 |
| [aop_events.csv](../data/aop_events.csv) | 3,710 |
| [aop_kers.csv](../data/aop_kers.csv) | 3,300 |
| [aop_stressors.csv](../data/aop_stressors.csv) | 1,110 |
| [aop_event_proteins.csv](../data/aop_event_proteins.csv) | 785 |
| [pubchem_assays.csv](../data/pubchem_assays.csv) | 66,003 |
| [no_pubchem_assays.csv](../data/no_pubchem_assays.csv) | 106 |

ChEMBL: 320개 중 활동 있음 197개, 분자 매핑은 있으나 활동 없음 54개, 정확한 InChIKey 매핑 없음 69개. CTD: 결과 있음 147개, 매핑은 있으나 결과 없음 41개, 채택 가능한 매핑 없음 132개. PubChem: summary 있음 214개, 반환된 summary 없음 106개. 무결과를 DB 전체 미등록으로 해석하지 않는다.

## AOP 범위와 미해결 값

공식 XML의 전체 AOP 604개를 수집했다. 고유 KE 1,611개, KER 2,393개, stressor 759개다. CSV 행 수는 AOP별 연결·역할·화학물질별 행 수이므로 고유 개수와 다르다.

[공식 handbook](https://aopwiki.org/handbooks/)에서 Author status가 폐지되고 라이선스로 대체됨을 확인했다. 현재 덤프의 604개 AOP 모두 해당 필드가 없어 author_status=not_provided_current_schema, do_not_cite=unknown으로 기록했다. wiki_license와 oecd_status를 원문대로 보존했으며 과거 Do not cite 여부를 추정하지 않았다. [공식 XML 설명](https://aopwiki.org/info_pages/5)에 따라 AOP에 연결되지 않은 독립 KE/KER는 덤프에 없을 수 있다.

단백질 연결 785행 중 UniProt 레코드로 확인된 매핑 762행, 명시적 연결 근거가 부족한 객체 23행이다. HGNC가 연결된 행은 221행이다. PRO의 is_a/exact 관계 및 원래 종을 보존했으며 일반 단백질군·복합체를 특정 단백질로 추정하지 않았다.

## 검증 및 재실행

수집 CSV 15개의 완료 후 재실행 SHA-256·바이트 수가 동일했다. 모든 행의 source_url·retrieved, 중복 record_id 없음, CSV와 체크포인트 행 수, CTD 전체 벌크 행 수, 원래 측정값·outcome·interaction 및 AOP ID/역할 집합을 검증했다. 최종 failed/partial 항목은 0건이다.

원본 raw 파일과 상태 SQLite·CSV를 함께 보관한다. 동일 실행 명령으로 완료 항목을 건너뛰고 재개한다.

```powershell
& .venv/Scripts/python.exe -u -X utf8 data/collect_all.py
```

자세한 스키마·재시도 정책: [collection_README.md](collection_README.md). 검증 근거: [collection_validation.json](collection_validation.json), [collection_resume_validation.json](collection_resume_validation.json).
