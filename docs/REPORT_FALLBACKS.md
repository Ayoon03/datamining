# Report generation fallbacks and operating notes

The default path is documented in [AGENTS.md](../AGENTS.md): install `python-docx`, set `UPSTAGE_API_KEY`, and run `python -X utf8 scripts/solar_report.py` once.
The script sends the chapter prompts to Solar Pro 4 and handles saving, assembly, and checks; it does not write report prose itself. The full skill is also available at <https://raw.githubusercontent.com/Ayoon03/datamining/main/skill/network-analysis-report/SKILL.md>.

## When `UPSTAGE_API_KEY` is unavailable

- Run `python -X utf8 scripts/report.py` for each of the nine chapters, save each returned chapter to its indicated `report/chapters/chN-*.md` file, then let the final run assemble, check, and save the DOCX.
- Alternatively, run `python -X utf8 scripts/report.py console`, paste the generated `console/chN-*-prompt.md` files into the Solar console, save each response to its indicated chapter file, and run `python -X utf8 scripts/report.py finish`.

## When execution is blocked

- In Plan mode, explain briefly that file and command tools are unavailable; switch to Build mode to proceed.
- If the repository is not local, clone it and work inside that folder.
- If an execution approval is pending, wait for that approval. This is separate from asking whether to generate the report or whether an outline is enough.
- If execution cannot proceed, report that blocker briefly. Do not substitute a repository summary for the requested report.

## Output and evidence notes

- The deliverable is `report/report.docx`; a chat response or repository summary is not the report.
- Do not save the report as Markdown or text, or outside the repository.
- Do not create a DOCX directly with `python-docx` or write a new Python script for DOCX generation. The repository scripts assemble and check the document.
- Use evidence supplied by the chapter prompts. README is not a source for analysis values.
- Figure placement is automatic during assembly. Do not add image markers or draw replacement figures.
- Read pharmacological classes only from `data/substance_classes.csv`.
- On `RESULT: FAIL`, fix the indicated chapter and rerun the workflow; do not switch to writing the report in chat.
- Full instructions: [skill/network-analysis-report/SKILL.md](../skill/network-analysis-report/SKILL.md).
