# 원자료 정리 및 화합물 마스터 작성

작업 폴더: `C:\Users\DS\data_mining\기말과제`

제공된 엑셀의 실제 데이터 행을 읽고 수업안내와 `출처및방법` 시트의 주의사항을 적용했다. 외부 DB 신규 조회는 수행하지 않았다. 접근일은 로컬 제공 자료를 읽은 날짜이며, 원자료 작성일은 엑셀에 기재된 2026-10-31이다.

## 실제 집계

| 단계 | 행/키 수 | 근거 |
| --- | ---: | --- |
| 원본 데이터 행 | 373 | Yellow 197 + Green 176; 헤더와 출처및방법 시트 제외 |
| 식물 재료 제외 | 2 | CANNABIS, Coca leaf |
| 혼합물 재료 제외 | 3 | 대마 수지·추출물·팅크, 양귀비 짚 농축물, OPIUM3 |
| CPS 통계 보고 코드 제외 | 25 | CPS 중량·성분 함량 보고 행 |
| CPS 계산 조합 코드 제외 | 4 | NX 010~NX 040 |
| 구조 후보 행 | 339 | 373 - 34 |
| 동일 InChIKey 중복 행 병합 | 19 | Yellow Schedule I/IV 18행 + Green 동일 후보 키 1행 |
| 최종 고유 InChIKey | 320 | Yellow 145 + Green 175; unresolved 2개 포함 |

**373 → 단일 구조 없는 34행 제외 → 339 → 중복 19행 병합 → 320개 고유 InChIKey.**

`excluded.csv`에는 비화합물 34행과 병합된 중복 19행, 총 53행이 들어 있다. `373 = 53 + 320`으로 모든 원본 행이 추적된다. 320은 제공된 구조 후보의 고유 키 수이며 검증된 화학적 동일성 개수가 아니다. 명시적 `unresolved`는 2개이고 나머지 318개도 전문가 검증 완료를 뜻하지 않는다. 염·입체화학 관련 추가 검토 표시는 별도로 보존한다.

## 처리 규칙과 중요한 예외

- 원본 4개 파일은 `source/`로 이동했다. 이동 전 SHA-256과 이동 후 SHA-256의 일치를 확인했다. 원본 파일 내용은 변경하지 않았다.
- 단일 구조 여부를 먼저 판단한 뒤 **전체 InChIKey**로 중복 제거했다. CID가 있다는 이유로 혼합물을 포함하지 않았다. Yellow NC 008은 CID 16078이 있지만 이름과 원문 설명이 대마 수지·추출물·팅크이므로 제외했다.
- Green PM 017은 `unresolved`로 유지했다. Green PT 002와 PD 010은 동일 후보 InChIKey이므로 `ids_code=PT 002;PD 010`, `schedule=I;II`, `source_pdf_page=5;6`로 병합하고 `mapping_status=unresolved`를 유지했다. 이는 두 INCB 항목의 범위나 입체구조가 동일하다는 판정이 아니다.
- Yellow의 동일 구조 Schedule I/IV 중복은 `I;IV`로 합쳤다. 각 원본 행의 IDS 코드, Schedule, CAS, 페이지, 엑셀 행 번호, 조회 방법, 검토 사항은 `note`의 JSON `source_rows`에 남겼다. 병합 대표는 엑셀 순서상 첫 번째 행이다.
- `No match` 33행은 `excluded.csv`에 원래 표시와 빈 구조 필드를 그대로 유지했다. 빈칸을 미등록·0·추정값으로 바꾸지 않았다. 병합된 필드의 빈칸은 `source_rows`에서 각 원본 행별로 확인할 수 있다.
- `mapping_status`는 원래 조회 경로 라벨(`High (CAS)`, `Medium (이름)`, `Medium (동의어)`)을 유지하되 지정된 미확정 연결은 `unresolved`가 우선한다. 이 라벨은 화학적 동일성 인증이 아니다.
- 염/다성분 SMILES, 라세미체 범위, 원문 입체조건과 SMILES 표기의 차이, 복수 이성질체 범위, 동일 연결성 블록이지만 다른 전체 InChIKey 등을 기계적 검토 신호로 `note.flags`에 표시했다. 염 제거, 구조 교정, 입체이성질체 통합, CID 재선택은 하지 않았다. 플래그는 불일치 확정 판정이 아니다.
- `source_pdf_page`는 제공된 엑셀 값을 보존했다. PDF 대조에서는 해당 값을 1부터 시작하는 PDF 물리 페이지로 확인했다. 인쇄된 쪽번호와 혼용하지 않는다.
- 원본 물질명에 붙은 `OPIUM3` 등의 각주 표기와 CAS 원문을 보존했다. 분자식·분자량·SMILES·InChIKey·CID는 새로 계산하지 않았다.

## 요청된 PDF 대조

`data/pdf_check.csv`에는 No match 33행과 clonazolam 1행, 총 34행이 있다. clonazolam은 CAS 형식 오류 대상에도 해당하므로 한 행에 두 사유를 기록했다. 그 외 비어 있지 않은 CAS의 형식 오류는 없었다.

확인한 물리 페이지는 Yellow 3, 4, 6, 8 및 Green 10이다. 각 레코드에 실제 PDF 발췌, 엑셀 CAS, PDF CAS, 확인 결과를 남겼다. CAS가 양쪽에서 일치하는 정상값 2행, 양쪽 공란 31행, 같은 비정상 원문 표기 1행이다. PDF 행 확인은 PubChem 구조 일치 검증을 의미하지 않는다.

Green PC 016 clonazolam의 `33887-0-4`는 PDF 원문과 일치한다. `cas`에 그대로 남기고 `cas_format_invalid_original_preserved` 플래그를 붙였다. 엑셀 `출처및방법` 시트의 `33887-02-4` 교정 주장은 별도로 검증하지 않았으므로 적용하지 않았다.

## 파일과 재실행

- `data/chemicals_master.csv`: 요청한 13개 컬럼, 320행, UTF-8 BOM.
- `data/excluded.csv`: 원본 값·행 번호·제외/병합 사유·연결된 master 키, 53행.
- `data/pdf_check.csv`: 지정 의심 행만 PDF 대조, 34행.
- `data/SOURCES.md`: 요청한 출처 표와 이번 작업의 실제 접근 기록.
- `experiment/attempt_log.md`: 요청한 시도 표; 실패·수정·생성·검증 기록.
- `data/build_chemicals_master.py`: 로컬 원자료 변환 및 지정 PDF 대조. 실행할 때마다 출처/시도 기록 추가.
- `experiment/validate_preparation.py`: 출력 재읽기, 원본 각 셀 대조, 누락·중복·미확정·패키지 검증. 실행할 때마다 시도 기록 추가.
- `data/collection/preparation_summary.json`, `data/collection/validation.json`: 실제 생성·검증 집계.
- `data/collection/source_manifest.json`: 원본 4개의 크기와 SHA-256.
- `requirements.lock.txt`: 설치된 패키지 버전 전체.
- `skill/network-analysis-report/`: 요청한 빈 폴더 생성.

작업 폴더에서 PowerShell로 실행한다.

```powershell
& .venv/Scripts/python.exe -m pip install -r requirements.txt
& .venv/Scripts/python.exe -X utf8 data/build_chemicals_master.py
& .venv/Scripts/python.exe -X utf8 experiment/validate_preparation.py
```

요청한 pandas, requests, matplotlib, openpyxl, beautifulsoup4, python-docx, chembl_webresource_client를 `.venv`에 설치했다. 재현 가능한 PDF 대조를 위해 pypdf도 requirements.txt에 추가해 설치했다. 설치 패키지의 import와 `pip check`를 통과했다. 스크립트는 생성 CSV와 JSON 집계 파일을 다시 쓰고, Markdown 기록은 추가한다.
