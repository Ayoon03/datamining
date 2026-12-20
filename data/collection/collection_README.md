# 공개 DB 수집 실행·재시작 안내

모든 실제 데이터 요청과 파일 다운로드는 `data/`의 Python 스크립트에서 수행한다. 입력은 `data/chemicals_master.csv`의 전체 320개 구조 후보이며, 원본의 `unresolved` 표시는 유지한다. 전체 종을 수집하고 임의의 potency·논문·assay-type 필터를 적용하지 않는다.

## 실행

작업 폴더의 PowerShell에서:

```powershell
& .venv/Scripts/python.exe -u -X utf8 data/collect_all.py
```

ChEMBL → CTD → AOP-Wiki → PubChem 순서로 실행한다. 중단한 뒤 **동일한 명령을 재실행**하면 이어서 진행한다. 동시에 두 수집기를 실행하면 잠금으로 차단한다.

```powershell
# 한 단계만 실행
& .venv/Scripts/python.exe -u -X utf8 data/collect_all.py --stage ctd

# 세 번 재시도 후 실패한 항목만 다시 시도 (성공 항목은 건너뜀)
& .venv/Scripts/python.exe -u -X utf8 data/collect_all.py --retry-failed

# 수집 후 오프라인 결과 검증
& .venv/Scripts/python.exe -X utf8 experiment/count_ctd_bulk.py
& .venv/Scripts/python.exe -X utf8 experiment/validate_collection.py
```

입력 master의 SHA-256을 저장하므로 수집 중 입력이 바뀌면 중단한다. 기존 수집 결과와 다른 입력을 섞지 않기 위한 장치다. 수집 파일, SQLite 상태, 원응답 캐시는 함께 보관한다.

## 저장·재시도 방식

- 결과 레코드 한 건이 완성될 때마다 CSV에 append → flush → fsync를 실행한다. 결과들을 모아 나중에 CSV로 쓰지 않는다. 서버 응답의 페이지와 벌크 원본은 파싱을 위한 입력 단위다.
- CSV의 안정적인 `record_id`와 확정된 바이트 위치를 SQLite 트랜잭션으로 저장한다. 재실행 시 이미 확정된 레코드는 건너뛰며, 중단으로 남은 미확정 CSV 꼬리만 정리한 뒤 다시 쓴다.
- 단일 항목 완료 상태는 마지막 결과 행이 저장된 뒤 확정한다. 중간에 중단된 항목은 캐시된 응답부터 재처리하되 기존 CSV 행은 중복하지 않는다.
- 최초 요청 + 최대 3회 재시도한다. 실패 내용은 `collection_errors.csv`, 항목별 결과는 `collection_status.csv`에 즉시 기록한다. 실패/부분 완료 항목은 일반 재실행에서 건너뛰며 `--retry-failed`로 재시도한다.
- HTTP 요청은 호스트마다 직렬로 초당 최대 1회다. `Retry-After` 및 PubChem의 동적 throttling 경고를 반영해 추가 대기한다. 명시적 404 `PUGREST.NotFound`는 무응답 데이터 상태로 기록하며 서버 장애와 구분한다.
- HTTP JSON 응답은 `data/raw/http/`에 출처 URL·조회 시각과 함께 캐시한다. 벌크 파일은 `data/raw/`에 두며 크기·SHA-256·수정일을 `downloads.csv`에 기록한다. 다운로드 재개 시 `Range`와 `If-Range`로 원격 파일 변경을 확인한다.
- 각 단계가 끝나면 `data/SOURCES.md`, `experiment/attempt_log.md`, `data/collection/collection_<단계>.json`에 결과를 기록한다.

## 산출물과 의미

모든 새 수집 CSV 행에는 `source_url`, `retrieved`, `record_id`가 있다. 요청한 핵심 컬럼에 원문 보존·정확한 재시작에 필요한 보조 컬럼을 추가했다. CSV는 UTF-8 BOM이다.

| 파일 | 레코드 단위와 해석 |
| --- | --- |
| `chembl_activities.csv` | master InChIKey × ChEMBL activity. assay가 같은 서로 다른 측정도 유지 |
| `chembl_molecules.csv` | 전체 InChIKey의 정확한 ChEMBL 분자 매핑 |
| `no_chembl.csv` | 성공적으로 조회했지만 정확한 전체 InChIKey 매핑이 없었던 후보. DB 전체 미등록 판정 아님 |
| `ctd_mapping.csv` | CTD ChemicalID 매핑 근거, 충돌 및 미매핑 상태 |
| `ctd_chem_gene.csv` | 일치 물질 × 원본 CTD chemical-gene 행 |
| `ctd_chem_disease.csv` | 일치 물질 × 원본 CTD chemical-disease 행. 직접 근거와 추론을 구분 |
| `aops.csv` | 덤프의 전체 AOP |
| `aop_events.csv` | AOP × event × 역할(MIE/KE/AO). 공유 KE는 각 AOP 관계별로 유지 |
| `aop_kers.csv` | AOP × KER. 방향은 upstream/downstream 원문 그대로 |
| `aop_stressors.csv` | AOP × stressor × 연결 chemical. 덤프 내 미연결 stressor도 보존 |
| `aop_event_proteins.csv` | KE의 명시된 PR 단백질 객체와 UniProt/HGNC 교차참조. 미해결 객체도 기록 |
| `pubchem_assays.csv` | CID의 assay summary 원본 행. 같은 AID의 서로 다른 SID·측정을 합치지 않음 |
| `no_pubchem_assays.csv` | assay summary가 반환되지 않은 CID와 원래 Fault |
| `collection_status.csv` | 항목 완료/무결과/실패 이력. 최신 상태는 SQLite 및 단계 보고서 참조 |
| `collection_errors.csv` | 요청 재시도 소진·파싱·연결 오류 이력. 오류가 있을 때 생성 |

### 측정값과 상호작용

ChEMBL `measure/value/unit/relation`은 원래 `type/value/units/relation`이다. `standard_*`는 ChEMBL이 제공한 표준화 값이며 별도로 저장한다. `pchembl`도 API 제공값이다. `assay_type=B`는 binding 자료이며 억제 작용으로 바꾸지 않는다. 복합체 표적의 UniProt accession은 세미콜론으로 보존하고 target type을 함께 기록한다. PMID가 없는 문서는 빈칸이다. 원응답은 `raw_activity_json`에 보존한다.

CTD의 `interaction_type`은 gene 자료의 `InteractionActions`, disease 자료의 `DirectEvidence`를 그대로 쓴다. 질환 자료에서 직접 근거가 없고 `InferenceGeneSymbol`이 있으면 별도 `evidence_type=inferred`로 표시한다. 이것을 독성 유발·치료 효과로 바꾸지 않는다. 원문 `Interaction`, 추론 유전자·점수, 종/분류군 문자열, PMID를 보존한다.

CTD 매핑은 정확한 전체 InChIKey, PubChem CID, CAS 일치 근거를 사용한다. CAS만으로 연결된 경우 구조 미검증 표시를 한다. 원문 InChIKey 또는 CID와 충돌하는 연결은 `ctd_mapping.csv`에 남기고 활동 결과 필터에는 사용하지 않는다. 이름 유사도로 구조를 추정하지 않는다. 최신 벌크 헤더를 읽으므로 CTD의 새 CID/InChIKey/OrganismTerms 열도 사용한다.

PubChem의 `outcome`은 원래 Activity Outcome이다. `Active`를 억제/활성화 기전으로 바꾸지 않는다. `value`는 Activity Value 열의 문자열이며, `value_field`에 원래 열 이름을 저장한다. 원래 단위가 없는 경우 단위를 추정하지 않는다. `target`은 원문 target 관련 필드의 JSON이며, 원응답 한 행은 `raw_summary_json`에 보존한다.

### AOP의 현재 스키마와 단백질 매핑 한계

[공식 AOP-Wiki handbook 변경 안내](https://aopwiki.org/handbooks/)는 Author status를 폐지하고 라이선스로 대체했다고 명시한다. 현재 XML에 해당 값이 없으면 `author_status=not_provided_current_schema`, `do_not_cite=unknown`으로 기록한다. 과거의 Do not cite 상태를 추정하거나 현재 값으로 복원하지 않는다. `wiki_license`와 `oecd_status`는 그대로 보존한다.

[공식 XML 다운로드 설명](https://aopwiki.org/info_pages/5)에 따르면 어떤 AOP에도 연결되지 않은 KE/KER는 덤프에서 빠질 수 있다. 덤프에 들어 있는 모든 AOP·KE·KER·stressor는 수집하고, 원본 개수와 고유 ID를 대조한다. 따라서 웹사이트에 존재할 수 있는 덤프 밖 독립 KE/KER까지 완전하다고 주장하지 않는다.

단백질 연결은 KE의 biological-object PR 식별자를 [PRO 교차참조](https://proconsortium.org/download/current/)로 읽고, UniProt 레코드와 [HGNC 공식 파일](https://hgnc.genenames.org/download/)로 연결한다. 원래 교차참조의 `is_a`/`exact` 관계는 `mapping_evidence`에 보존하며, `is_a`를 일대일 동일성으로 바꾸지 않는다. 명시적 교차참조가 없고 PR 객체 이름이 HGNC 승인 이름 하나와 정확히 일치하면 human reference 후보로 별도 표시한다. 이는 해당 KE가 인간에만 적용된다는 뜻이 아니다. 종은 UniProt의 원문값으로 남기며 HGNC는 인간 레퍼런스임을 구분한다. 자유서술 텍스트에서 단백질을 추정해 연결하지 않는다. 일반 PR 개념·복합체·미해결 식별자는 누락 대신 미해결 상태로 남긴다.

## 공식 문서

- [ChEMBL REST 문서](https://chembl.gitbook.io/chembl-interface-documentation/web-services/chembl-data-web-services)
- [CTD 다운로드](https://ctdbase.org/downloads/)
- [AOP-Wiki XML 다운로드](https://aopwiki.org/info_pages/5)
- [PubChem PUG REST](https://pubchem.ncbi.nlm.nih.gov/docs/pug-rest)
- [PubChem 동적 요청 제한](https://pubchem.ncbi.nlm.nih.gov/docs/dynamic-request-throttling)

실제 원본·캐시·CSV의 개수 및 검증 결과는 `data/collection/collection_*.json`을 참조한다.
