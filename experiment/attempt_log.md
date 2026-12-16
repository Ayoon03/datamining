| 시도 | 결과 | 배운점 | 개선 | 상태 |
| --- | --- | --- | --- | --- |
| 2026-12-04 16:59:46 +09:00 원본 정리·수업안내 검토 | 원본 4개 source/ 이동, 요청 폴더 생성 | 행 수와 화합물 수 구분 및 미확정 연결 확인 | 원본 SHA-256 저장 | 완료 |
| 2026-12-04 16:59:46 +09:00 패키지 설치 | .venv에 요청 7개 패키지와 PDF 확인용 pypdf 설치 | 전역 Python과 분리된 재현 환경 필요 | requirements.txt 저장 | 완료 |
| 2026-12-04 16:59:46 +09:00 엑셀 최초 읽기 | PowerShell 파이프에서 한글 경로가 물음표로 바뀌어 실패 | 파이프 기본 인코딩 문제 | UTF-8 명시 후 재실행 성공 | 해결 |
| 2026-12-04 16:59:46 +09:00 엑셀 전체 점검 | Yellow 197행, Green 176행; 원본 수식 없음 | NC 008은 CID가 있지만 혼합물; PT 002와 PD 010은 동일 InChIKey | 혼합물 제외를 중복 병합보다 먼저 적용; 미확정 상태 전파 | 완료 |
| 2026-12-04 16:59:46 +09:00 의심 행 PDF 확인 | No match 33행과 clonazolam 1행을 지정 페이지에서 확인 | clonazolam의 33887-0-4는 PDF 원문과 같음 | CAS 원문 보존, PDF 대조표에 근거 기록 | 완료 |
| 2026-12-04 17:02:54 +09:00 PDF 행 매칭 검증 | NC 051 검색 시 원본 행과 NX 계산식의 줄바꿈을 함께 찾음; 검증에서 중단 | IDS 코드 뒤 공백과 계산식의 더하기 기호를 구분해야 함 | 행 경계 조건을 강화하고 재실행 | 해결 |
| 2026-12-04T17:02:55+09:00 master 생성·PDF 대조·합계 검증 | 373 → 단일 구조 없는 행 34 제외 → 중복 19 병합 → 320 고유 키; PDF 34행 | CID 존재와 단일 구조 여부는 별개; PT 002/PD 010 후보 키 병합에도 unresolved 유지 | 전체 InChIKey 사용, 원본 행별 근거·빈칸·조회 상태 보존, 스크립트 재실행 시 로그 추가 | 완료 |
| 2026-12-04T17:04:43+09:00 출력 재읽기·원본 독립 대조 | PASS: 원본 373행 전부 추적, 제외 53행, master 320행, PDF 34행; 패키지 import 및 pip check 통과 | 원본 해시·수치·구조·빈칸·미확정 상태 보존 확인 | experiment/validate_preparation.py로 재검증 가능 | 완료 |
| 2026-12-04 17:05:15 +09:00 보고서·기록 최종 대조 | 보고서의 병합 페이지 설명을 실제 CSV 값 5;6으로 맞추고 출처·시도 기록 확인 | 요약 문서의 숫자도 출력 데이터와 대조해야 함 | report/data_preparation.md에 집계·처리 규칙·재실행 방법 기록 | 완료 |
| 2026-12-04 17:24:07 +09:00 수집기 사전 점검·재시작 검증 | 공식 ChEMBL/CTD/AOP/PubChem 경로를 파이썬으로 점검; 단일 행 저장·중복 건너뛰기·중간 쓰기 복구 테스트 통과 | 최신 AOP에서 author_status가 폐지됨을 공식 문서와 XML로 확인 | unknown과 라이선스를 보존; 수집기 4개 및 순차 실행기 작성 | 완료 |

<!-- incb-clinical-sources-v1-final -->
| 2026-12-04T17:30:24+09:00 ClinPGx·ClinicalTrials 스키마 확인 | Python 스크립트로 공식 ZIP/API 응답 점검; chemicals TSV 대형 필드 제한 오류 확인 후 상향 | 현행 summaryAnnotations 사용; generic/trade synonym에 물질 혼재 확인 | 대표명/CID 기반 매핑, 근거수준 미부여 명시 | 해결 |
| 2026-12-04T17:30:24+09:00 수집 중 파서·페이지 보정 | MDMA의 3,4-명칭 내부 쉼표를 약물 구분자로 오인한 사례와 후속 API 페이지 totalCount 생략 확인 | 화학명 내부 쉼표와 목록 구분을 구별; 총건수는 첫 페이지 값 유지 | 주석 재대조·누락분 append, 실패 시험은 기존 행 중복 없이 재개; 이전 완료행은 최신 완료행으로 대체 해석 | 해결 |
| 2026-12-04T17:30:24+09:00 임상시험 약어 충돌 검증 | PMMA·DET·DMT·DOC·MPA 등 다른 뜻의 중재 후보 확인 | 검색어 일치만으로 화학물질 동일성을 보장하지 못함 | 자신의 clinicaltrials.csv 후보만 excluded_trial/superseded로 원자적 재분류하고 master 원문 별칭 보강 후 영향 물질 재조회; 원래 관측/오류 이력 보존 | 해결 |
| 2026-12-04T17:30:24+09:00 ClinPGx 320물질 수집 | 주석 3653행; 있음 42, 없음 278; 오류 이력 0행 | summary 유전형별 반응과 논문별 variant 주석 구별 | 즉시 append·실패 기록·완료행 기반 재개 | 완료 |
| 2026-12-04T17:30:24+09:00 ClinicalTrials 320물질 수집 | 물질–시험 7404행; 고유 NCT 6396; 있음 71, 없음 249; 오류 이력 6행 | query.intr의 확장검색만으로 직접 약물–시험 연관을 확정할 수 없음 | 중재명/otherNames 후검증; 17726 API건 중 10322 제외; 페이지 합계 대조 | 완료 |
| 2026-12-04T17:30:24+09:00 출력·재실행 검증 | 두 CSV 320/320 완료, URL·조회시각·고유키·물질별 합계·JSON·NCT 검증 | outcome은 등록 평가변수이며 실측 결과와 구별 | 완료 후 재실행 시 CSV SHA-256 불변 확인; 스크립트 --validate 제공 | 완료 |

### ChEMBL · CTD · AOP-Wiki · PubChem 수집

| 시도 | 결과 | 배운점 | 개선 | 상태 |
| --- | --- | --- | --- | --- |
| 2026-12-04T17:31:38+09:00 chembl | {"chembl_activities.csv":30924,"no_chembl.csv":69,"chembl_molecules.csv":251}; {"done":197,"no_activities":54,"no_match":69} | 원문 측정값·상태 보존; 빈 결과와 실패 구분 | CSV 행별 fsync·중복키·체크포인트; --retry-failed로 실패 재시도 | 완료 |
| 2026-12-04T17:31:50+09:00 chembl | {"chembl_activities.csv":30924,"no_chembl.csv":69,"chembl_molecules.csv":251}; {"done":197,"no_activities":54,"no_match":69} | 원문 측정값·상태 보존; 빈 결과와 실패 구분 | CSV 행별 fsync·중복키·체크포인트; --retry-failed로 실패 재시도 | 완료 |
| 2026-12-04T17:42:48+09:00 ctd | {"ctd_chem_gene.csv":31803,"ctd_chem_disease.csv":91070,"ctd_mapping.csv":327}; {"done":147,"no_mapping":132,"no_records":41} | 원문 측정값·상태 보존; 빈 결과와 실패 구분 | CSV 행별 fsync·중복키·체크포인트; --retry-failed로 실패 재시도 | 완료 |
| 2026-12-04T17:44:00+09:00 aop | {"aops.csv":604,"aop_events.csv":3710,"aop_kers.csv":3300,"aop_stressors.csv":1110,"aop_event_proteins.csv":785}; {"done":604} | 원문 측정값·상태 보존; 빈 결과와 실패 구분 | CSV 행별 fsync·중복키·체크포인트; --retry-failed로 실패 재시도 | 완료 |
| 2026-12-04T18:12:28+09:00 pubchem | {"pubchem_assays.csv":66003,"no_pubchem_assays.csv":106}; {"done":214,"no_summary":106} | 원문 측정값·상태 보존; 빈 결과와 실패 구분 | CSV 행별 fsync·중복키·체크포인트; --retry-failed로 실패 재시도 | 완료 |
| 2026-12-04T18:14:03+09:00 aop | {"aops.csv":604,"aop_events.csv":3710,"aop_kers.csv":3300,"aop_stressors.csv":1110,"aop_event_proteins.csv":785}; {"done":604} | 원문 측정값·상태 보존; 빈 결과와 실패 구분 | CSV 행별 fsync·중복키·체크포인트; --retry-failed로 실패 재시도 | 완료 |
| 2026-12-04T18:14:03+09:00 AOP UniProt accession 형식 보완 | G5EGD2 같은 유효한 비 O/P/Q accession을 포함해 AOP 결과 재생성 | PR 직접 식별자에 UniProt의 전체 accession 형식을 적용해야 함 | 이전 CSV·상태 DB는 report/aop_accession_format_revision에 보관; 원본 덤프·캐시 재사용, 행별 append 유지 | 완료 |
| 2026-12-04T18:14:43+09:00 chembl | {"chembl_activities.csv":30924,"no_chembl.csv":69,"chembl_molecules.csv":251}; {"done":197,"no_activities":54,"no_match":69} | 원문 측정값·상태 보존; 빈 결과와 실패 구분 | CSV 행별 fsync·중복키·체크포인트; --retry-failed로 실패 재시도 | 완료 |
| 2026-12-04T18:14:44+09:00 ctd | {"ctd_chem_gene.csv":31803,"ctd_chem_disease.csv":91070,"ctd_mapping.csv":327}; {"done":147,"no_mapping":132,"no_records":41} | 원문 측정값·상태 보존; 빈 결과와 실패 구분 | CSV 행별 fsync·중복키·체크포인트; --retry-failed로 실패 재시도 | 완료 |
| 2026-12-04T18:14:45+09:00 aop | {"aops.csv":604,"aop_events.csv":3710,"aop_kers.csv":3300,"aop_stressors.csv":1110,"aop_event_proteins.csv":785}; {"done":604} | 원문 측정값·상태 보존; 빈 결과와 실패 구분 | CSV 행별 fsync·중복키·체크포인트; --retry-failed로 실패 재시도 | 완료 |
| 2026-12-04T18:14:45+09:00 pubchem | {"pubchem_assays.csv":66003,"no_pubchem_assays.csv":106}; {"done":214,"no_summary":106} | 원문 측정값·상태 보존; 빈 결과와 실패 구분 | CSV 행별 fsync·중복키·체크포인트; --retry-failed로 실패 재시도 | 완료 |
| 2026-12-04T18:14:45.602719+09:00 전체 수집기 재실행 검증 | 15개 수집 CSV의 SHA-256·바이트 수 불변 | 완료 항목 재실행으로 중복 행이 생기지 않음 | 중단 복구 테스트와 완료 후 재실행 검증을 함께 보관 | 완료 |
| 2026-12-04T18:15:04.438908+09:00 수집 결과 최종 검증 | 모든 CSV 행 수·체크포인트·원문 측정값·AOP ID 집합 대조 PASS | 빈 결과와 미제공 author_status를 성공 매핑으로 해석하지 않음 | experiment/validate_collection.py로 오프라인 재검증 | 완료 |
| 2026-12-04T18:16:26.581839+09:00 수집 결과 정리 | 검증된 개수·무결과·AOP 상태 미제공·미해결 단백질을 report/collection_summary.md에 기록 | 행 수와 고유 개수, unknown과 false를 구별해야 함 | 출처·시도 기록의 표 헤더 보완; 공유 로그 내용 보존 | 완료 |
| 2026-12-15 활성 판정 없이 네트워크 구성 | ChEMBL 레코드 존재만으로 연결을 세어 오피오이드·아모바르비탈이 GABA-A에 결합하는 것처럼 나옴 | "측정했으나 반응 없음"도 레코드로 남으므로 존재는 활성의 근거가 아님 | standard_relation이 >, >= 인 농도형 기록은 비활성으로 판정하도록 수정 → 재계산 (MIE 667 기록 46종 → 활성 22종, 제외 24종) | 해결 |
| 2026-12-15 MIE 667 네트워크 재계산 | 시스템 Python 실행 성공; MIE 667 기록 물질 46종 → 활성 22종 / 제외 24종; 상위 10쌍과 동점 2쌍 확인 | ChEMBL 레코드 존재만으로 연결을 세어 오피오이드·아모바르비탈이 GABA-A에 결합하는 것처럼 나옴 | standard_relation이 >, >= 인 농도형 기록은 비활성으로 판정하도록 수정 → 재계산 | 완료 |
| 2026-12-15 정신과적 연관/개인차 가산점 분석 | 시스템 Python 실행; 22종 중 CTD 16종(371행/46질병), ClinicalTrials 15종(317조건), ClinPGx 7종(136 주석/17 유전자); 합집합 19종, 둘 다 없음 3종 | no_annotation은 조회했으나 주석이 없다는 기록이므로 미조회와 구분해야 함; ClinicalTrials condition은 JSON 목록이라 항목별로 풀어 비교해야 함 | 활성 22종의 InChIKey로 기존 수집 파일을 필터하고 record_type을 구분; source_url·retrieved 보존 | 완료 |
| 2026-12-16 용량 제약으로 제외했던 입력 CSV의 분석 사용분 추출 | 46종 서브셋으로 기존 산출물 재현 확인 | 재현에 필요한 최소 입력 식별 | data/subset/ 커밋 및 경로 폴백 추가 | 완료 |
| 2026-12-16T01:45:19+09:00 AOP 10 stressor 7종 수집 및 양성 대조 교차쌍 생성 | CAS 6종은 PubChem CID/InChIKey 확정, RDX는 CAS 공란으로 미확정; ChEMBL 555행·CTD gene 12,043행·PubChem 15,616행, 7×22=154쌍 재현 | UniProt ID만으로 종을 추정할 수 없으며 ChEMBL organism을 별도 보존해야 함; RDX는 조회 근거가 없으므로 미확정 상태가 결과 없음과 다름 | stressors_master와 stressor_ 접두사 결과 분리; raw JSON 제외; source_url/retrieved 및 미조회 상태 보존; GABA-A UniProt 교차 대조 | 완료 |
| 2026-12-16 가산점 분석 인코딩 복구·열 이름 영문화·줄바꿈 정규화 | 03_bonus.py의 깨진 키(`??` 등)를 영문 열 이름(substance, disease_id, gene, variant, role 등)으로 교체하고 bonus_summary.md를 영문으로 재작성; 재생성 결과 psychiatric 374행(CTD 371행+ClinicalTrials 전용 3행), 22종 중 CTD 16·ClinicalTrials 15·합집합 19·ClinPGx 7종으로 기존과 동일; 깨끗한 클론에서 02·03 재실행 후 git status 변경 없음 | 깨진 키끼리 이름이 겹쳐 substance·gene 열 값이 덮어써져 있었음; csv 모듈은 OS와 무관하게 CRLF를 쓰므로 LF 커밋본과 크기가 달라 git status에 수정으로 보였음 | .gitattributes(eol=lf) 추가 후 renormalize; 02·03 출력 줄바꿈을 LF로 고정; SOURCES.md MIE 667 절과 2026-12-15 행 한국어 복구 | 완료 |
| 2026-12-16 보고서 그림 6장 생성 (matplotlib) | experiment/make_figures.py로 fig1~fig6과 figures.md 생성; 수치는 전부 CSV에서 읽고 하드코딩 없음; fig3 154칸 중 6칸만 1 이상(전부 Fipronil), fig5 상위 15쌍 합계 29~9로 pair_shared_nodes.csv와 일치 | pair_shared_nodes.csv의 shared_examples는 알파벳순 앞 8개만 담아 UniProt 노드가 통째로 빠지고 노드 ID 내부 세미콜론과 구분자가 충돌해 분류용으로 쓸 수 없음 | 02_build_network.py에 pair_shared_nodes_detail.csv(쌍×공유노드 1행, 잘림 없음) 출력만 추가하고 기존 계산·열은 유지; 쌍별 행 수가 shared_active와 같은지 스크립트에서 검증; 그림 텍스트는 전부 영문이며 비ASCII 문자가 있으면 저장을 중단하도록 가드 추가 | 완료 |
| 2026-12-16 evidence_table.csv 추론 행 근거 문구 영문화 | 02_build_network.py의 may_affect 근거 문자열을 영문으로 바꿔 재생성; 553행 중 추론 22행의 evidence 열만 변경되고 행 수·수치·다른 열은 그대로 | 지난 인코딩 복구는 깨진 글자만 찾아서, 멀쩡한 한국어로 남아 있던 데이터 열은 걸러지지 않았음 | 영문 보고서의 채점자가 여는 데이터 파일에는 한국어를 남기지 않음; 그림 6장은 재생성해도 바이트 동일함을 확인 | 완료 |
