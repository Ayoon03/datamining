이 문서에는 분석 결과가 없다. 보고서를 쓰는 모델은 이 파일을 읽지 않는다. 수치는 각 장 프롬프트가 주는 근거에서만 읽는다.

# Disease pathway layer task handoff

## User request

Add CTD disease-based collection for MeSH tree-number descendants of C10 and F03 (no keyword scoping), CTD disease-to-gene associations with direct/inferred evidence, joins to the existing CTD/WikiPathways/Reactome pathway files, and overlap summaries for 22 active chemicals, 12 AOP 10 MIE 667 proteins, and seven AOP 10 stressors. Mark the AOP 10 AO seizure disease separately. Do not alter prior analysis outputs. Preserve `db`, `source_url`, `retrieved`, `release`, and SHA-256 on every data row; distinguish `mapped`, `no_results`, and `mapping_failed`; make collection resumable and output CSVs deterministic. Update SOURCES, attempt_log, caveats. User expects GitHub push when work is complete.

## Repository state at handoff

- Repo: `C:\Users\DS\datamining\github-clone`, WIP branch `wip/disease-layer`; do not change `main` as part of resuming this collection.
- A baseline of the 123 tracked files was saved outside the repo at `C:\Users\DS\disease_task_baseline.json`. Compare it before completion; only the three specifically requested existing docs may change (`data/SOURCES.md`, `experiment/attempt_log.md`, `experiment/results/caveats.md`). Existing analysis result files must remain byte-identical.
- CTD current official files were reached directly at `https://ctdbase.org/reports/` (network worked; no bypass used):
  - `CTD_diseases.tsv.gz`, Last-Modified `Tue, 24 Nov 2026 18:01:50 GMT`, size 1,785,354 bytes.
  - `CTD_genes_diseases.tsv.gz`, Last-Modified `Tue, 24 Nov 2026 20:30:25 GMT`, size 3,280,099,155 bytes.
- Full raw files are now cached under ignored `data/raw/` and the gene-disease gzip download completed.
- Collection was stopped deliberately on user request, using Ctrl-C after row-level flush/fsync. Latest SQLite checkpoint: 443,991 emitted rows in `disease_genes.csv`; 4,218 rows in `disease_scope.csv`; two source rows in `disease_downloads.csv`; `disease_collection_status.csv` and `disease_gene_pathways.csv` currently contain headers only. The process is no longer running.
- Current generated files: `data/collect_disease_genes.py`, `data/disease_collection_status.csv`, `data/disease_downloads.csv`, `data/disease_gene_pathways.csv`, `data/disease_scope.csv`, `experiment/05_disease_overlap.py`, and `data/disease_genes.csv.gz` are committed to `wip/disease-layer`. The 88,842,240-byte `data/disease_collection_state.sqlite` and 210,361,980-byte `data/disease_genes.csv` are local-only and ignored by Git; both remain present in the original work folder. The gzip is retained in Git because it restores the durable 443,991-row partial CSV for a fresh clone while keeping the individual file under GitHub's limit. `disease_task_handoff.md` is committed and this note.

## Implemented so far

- `data/collect_disease_genes.py` uses `collection_common.Context` with `prefix="disease_"` and `include_raw=False`; cached input URLs are the two files above. It scopes via CTD `TreeNumbers` under exact roots `C10` and `F03`; no disease-name keyword filter.
- It preserves CTD `DirectEvidence`, `InferenceChemicalName`, `InferenceScore`, OmimIDs, PubMedIDs, and an `evidence_type` of direct/inferred/unspecified.
- It reads existing `pathway_ctd_gene_pathways.csv`, `pathway_wikipathways.csv`, and `pathway_reactome_uniprot.csv` only. Reactome's gene-to-UniProt bridge uses existing mapped human `aop_event_proteins.csv` HGNC symbol rows; no new pathway source is queried.
- The AO event in existing `aop_events.csv` is AOP 10 KE 613, role AO, “Occurrence, Epileptic seizure”. The separate MeSH seizure descriptor is `MESH:D012640` (verified against current NLM MeSH Browser).
- `experiment/05_disease_overlap.py` is drafted. It prepares rows for aggregate active 22, each active compound, aggregate seven stressors (including unresolved RDX), each stressor, aggregate 12 MIE proteins, and each MIE UniProt. It compares disease genes/pathways, normalizes CTD `REACT:R-HSA-...` to Reactome `R-HSA-...`, and writes a summary Markdown with a 12-protein table.
- Both Python files compiled before the source scan began. After edits to the overlap script, compile it again.

## Resume steps

1. Confirm no `python.exe` process is still running. Read this file first.
2. In the original working copy, resume with `python -X utf8 data/collect_disease_genes.py`; the ignored local SQLite checkpoint, uncompressed partial CSV, and ignored `data/raw/` downloads remain present. In a fresh checkout, restore `data/disease_genes.csv` byte-for-byte from the committed `data/disease_genes.csv.gz` using Python `gzip.open(..., "rb")` copied to the `.csv` path. SQLite is intentionally not in Git; `Context` will rebuild its emitted-key index and output offsets from the committed CSV files. CTD original dumps under `data/raw/` are ignored and must be downloaded again in a fresh checkout. The collector currently does not mark a completed scan for fast reruns, so it will scan the full 3.28 GB association source from the start while skipping durable emitted rows.
3. Before allowing `disease_gene_pathways.csv` to be populated, review/fix the collector's Reactome crosswalk `retrieved` provenance. It currently records only the date `2026-12-04`; use exact `retrieved` and `mapping_source_url` / `source_url` from corresponding `aop_event_proteins.csv` rows. The pathway output is still header-only, so this can be changed safely now.
4. Let collection finish. Check that there are 4,218 unique scoped disease IDs and that `mapped + mapping_failed + no_results` equals that count. Count direct/inferred association rows, genes, and pathways. Check no blank `db`, `source_url`, `retrieved`, `release`, or `source_sha256` on all emitted data rows.
5. Run `python -X utf8 experiment/05_disease_overlap.py`; inspect all 12 MIE 667 rows and the AO seizure flag.
6. Capture SHA-256s for all `data/disease_*.csv`, rerun the collector using the saved Context state (it will currently re-scan the full association source), rerun 05, and confirm the CSV hashes are unchanged. If adding a source-complete skip to the collector, only do so after the first complete scan and preserve emitted keys.
7. Update `data/SOURCES.md`, `experiment/attempt_log.md`, and `experiment/results/caveats.md` with source details, actual counts, MeSH scope, direct/inferred interpretation, exact Reactome crosswalk limit, and non-causal interpretation.
8. Compare current tracked-file hashes with `C:\Users\DS\disease_task_baseline.json`; no prior analysis result files may differ. Add ignore rules for disease-prefixed local SQLite/lock state if needed to keep the repository clean.
9. Commit and push only after all validations and documentation are complete. Report only collection row counts, disease count, overlap results, and incomplete items as requested.

## Important code/state caveats

- `disease_genes.csv` currently keys each source row by SHA-256 of the source file plus row contents, not source line number. `collect_ctd.py` uses source line number to preserve exact duplicate source lines. Do not alter the key while resuming unless existing emitted state/output is migrated, or duplicates will be appended.
- `data/disease_collection_status.csv` is empty until the source scan finishes; do not infer final mapping/no-result counts yet.
- Existing analysis results were not modified at handoff.
