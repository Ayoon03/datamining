# Existing-data metabolism overlap

This is a record-level comparison of CYP/UGT gene-symbol associations in existing CSVs. It does not estimate exposure, concentration, clinical effect, toxicity, or interaction direction.

## Sources and interpretation

- `evidence_table.csv`: 117 CYP rows across 13 active substances; all have `activity_call=reported`. These are reported CTD metabolism/enzyme relationships, not active binding calls or affinity measurements.
- `bonus_variability.csv`: 151 rows with 17 distinct nonblank genes across 22 substances. CYP/UGT genes enter the enzyme-symbol comparison; other genes (for example ABCB1) are retained separately as ClinPGx context.
- Existing CTD chemical-gene extracts contributed 207 CYP/UGT rows for exact-key active substances and 256 for stressors. CTD relation types and species are preserved in the CSV.
- A row-level enzyme association means only that the listed database records a relationship involving that gene. CTD relation types include metabolism, expression, activity, reaction, and other terms; they are not reduced to a claim that every compound is a substrate or inhibitor.
- Pair counts use exact CYP/UGT gene-symbol overlap. A separate count requires an explicit shared species in both source records; no orthology or species conversion is inferred.

## Enzyme associations by substance

| Group | Substance | CYP symbols | UGT symbols | ClinPGx genes outside CYP/UGT | CYP/UGT evidence rows (evidence table / ClinPGx / CTD) |
|---|---|---|---|---|---|
| active_22 | ALPRAZOLAM | CYP3A23-3A1;CYP3A4;CYP3A5 | — | — | 5 / 12 / 5 |
| active_22 | BROMAZEPAM | — | — | — | 0 / 0 / 0 |
| active_22 | CAMAZEPAM | — | — | — | 0 / 0 / 0 |
| active_22 | CLOBAZAM | CYP2B6;CYP2C18;CYP2C19;CYP3A4 | — | POR;SCN1A | 7 / 23 / 7 |
| active_22 | CLONAZEPAM | CYP2B1 | — | NAT2 | 1 / 0 / 1 |
| active_22 | DIAZEPAM | CYP2B1;CYP2B10;CYP2B2;CYP2B6;CYP2C19;CYP2C9;CYP3A12;CYP3A4 | UGT1A4 | ABCB1;ABCG2;NAT2 | 15 / 19 / 15 |
| active_22 | ESTAZOLAM | CYP3A4 | — | — | 1 / 0 / 1 |
| active_22 | ETIZOLAM | — | — | — | 0 / 0 / 0 |
| active_22 | FLUNITRAZEPAM | CYP2C19;CYP3A4;CYP3A5 | UGT1A1;UGT1A3;UGT2B15 | — | 7 / 0 / 11 |
| active_22 | FLURAZEPAM | — | — | — | 0 / 0 / 0 |
| active_22 | HALAZEPAM | — | — | — | 0 / 0 / 0 |
| active_22 | LORAZEPAM | — | UGT2B15;UGT2B7 | SLCO1B1 | 0 / 7 / 0 |
| active_22 | LORMETAZEPAM | — | — | — | 0 / 0 / 0 |
| active_22 | MEDAZEPAM | CYP3A4 | — | — | 1 / 0 / 1 |
| active_22 | MIDAZOLAM | CYP1A1;CYP1B1;CYP2A4;CYP2B10;CYP2C19;CYP2C29;CYP2C9;CYP2D6;CYP2E1;CYP3A11;CYP3A2;CYP3A23-3A1;CYP3A4;CYP3A5 | UGT1A1 | ABCB1;NR1I2;POR;VDR | 61 / 29 / 140 |
| active_22 | NITRAZEPAM | CYP3A4 | — | — | 2 / 0 / 3 |
| active_22 | NORDAZEPAM | CYP3A4 | — | — | 1 / 0 / 1 |
| active_22 | OXAZEPAM | CYP2B1;CYP2B10;CYP2B2;CYP2C40;CYP4A10;CYP4A14 | UGT1A1;UGT1A9;UGT2B15;UGT2B7 | — | 6 / 10 / 12 |
| active_22 | PENTOBARBITAL | — | — | — | 0 / 0 / 0 |
| active_22 | TEMAZEPAM | CYP3A4 | — | — | 2 / 0 / 2 |
| active_22 | TRIAZOLAM | CYP3A4 | — | — | 8 / 0 / 8 |
| active_22 | ZOLPIDEM | — | — | — | 0 / 0 / 0 |
| stressor_7 | Dieldrin | CYP19A1;CYP19A1A;CYP1A;CYP1A1;CYP1A2;CYP1B1;CYP26A1;CYP2B10;CYP2B6;CYP3A11;CYP3A4;CYP4F39;CYP8B1 | UGT5B6 | — | 0 / 0 / 21 |
| stressor_7 | Endosulfan | CYP-34A9;CYP11A1;CYP11B2;CYP17;CYP17A1;CYP18A1;CYP19A1;CYP19A1A;CYP19A1B;CYP1A;CYP1A1;CYP1A2;CYP1B1-AS1;CYP20A1;CYP26A1;CYP26B1;CYP26C1;CYP27A1;CYP27B1;CYP2A13;CYP2A3;CYP2A5;CYP2A6;CYP2A7;CYP2B1;CYP2B10;CYP2B6;CYP2B9;CYP2C12;CYP2C13;CYP2C22;CYP2C24;CYP2C29;CYP2C6;CYP2C7;CYP2D2;CYP2D4;CYP2E1;CYP2F4;CYP2J10;CYP2J4;CYP2T1;CYP2U1;CYP39A1;CYP3A11;CYP3A18;CYP3A4;CYP3A5;CYP3A9;CYP4A2;CYP4A3;CYP4AC1;CYP4C3;CYP4E3;CYP4F37;CYP4F4;CYP4G1;CYP4V3;CYP51;CYP7A1;CYP7B1;CYP8B1 | UGT1A1;UGT2B1;UGT2B17;UGT2B35;UGT37C1 | — | 0 / 0 / 134 |
| stressor_7 | Fipronil | CYP19A1A;CYP19A1B;CYP1A;CYP1A1;CYP1A2;CYP20A1;CYP21A2;CYP24A1;CYP26A1;CYP26B1;CYP27C1;CYP2A1;CYP2A6;CYP2A7;CYP2B1;CYP2B10;CYP2B2;CYP2B6;CYP2B7P;CYP2C19;CYP2C22;CYP2C29;CYP2C8;CYP2C9;CYP2D2;CYP2D6;CYP2D7;CYP2E1;CYP2U1;CYP2V1;CYP3A11;CYP3A18;CYP3A2;CYP3A23-3A1;CYP3A4;CYP3A43;CYP3A5;CYP3A62;CYP3A7;CYP3A9;CYP46A1;CYP4A1;CYP4A11;CYP4A22;CYP4A3;CYP4A8;CYP4F11;CYP4F12;CYP4F17;CYP4F2;CYP4F22;CYP4V2;CYP51A1;CYP7A1;CYP8B1 | UGT1A1;UGT1A2;UGT1A6;UGT1A6A;UGT1A9;UGT1B7;UGT2A3;UGT2B1;UGT2B15;UGT2B5;UGT8 | — | 0 / 0 / 98 |
| stressor_7 | Heptachlor | CYP19A1;CYP19A1B;CYP6A2 | — | — | 0 / 0 / 3 |
| stressor_7 | Lindane | — | — | — | 0 / 0 / 0 |
| stressor_7 | Picrotoxin | — | — | — | 0 / 0 / 0 |
| stressor_7 | RDX | — | — | — | 0 / 0 / 0 |

An empty enzyme field means no matching CYP/UGT record was found in these selected files; it is not evidence of no biological relationship. `ClinPGx genes outside CYP/UGT` are shown for context and are not counted as shared CYP/UGT enzymes.

## Shared CYP/UGT symbols across active–stressor pairs

- Cross-group pairs evaluated: 154 (22 active substances × 7 stressors).
- Pairs with at least one shared CYP/UGT gene symbol: 39; pairs with at least one shared enzyme symbol and explicit matching species: 35.
- Of the six saved GABA-A receptor-sharing pairs, 4 share a CYP/UGT gene symbol and 4 have at least one such symbol with matching explicit species.

| Active substance | Stressor | Shared CYP symbols | Shared UGT symbols | Same-species shared symbols | GABA-A shared UniProt |
|---|---|---|---|---|---|
| ALPRAZOLAM | Dieldrin | CYP3A4 | — | CYP3A4 | — |
| CLOBAZAM | Dieldrin | CYP2B6; CYP3A4 | — | — | — |
| DIAZEPAM | Dieldrin | CYP2B10; CYP2B6; CYP3A4 | — | CYP2B10; CYP3A4 | — |
| ESTAZOLAM | Dieldrin | CYP3A4 | — | CYP3A4 | — |
| FLUNITRAZEPAM | Dieldrin | CYP3A4 | — | CYP3A4 | — |
| MEDAZEPAM | Dieldrin | CYP3A4 | — | CYP3A4 | — |
| MIDAZOLAM | Dieldrin | CYP1A1; CYP1B1; CYP2B10; CYP3A11; CYP3A4 | — | CYP2B10; CYP3A11; CYP3A4 | — |
| NITRAZEPAM | Dieldrin | CYP3A4 | — | CYP3A4 | — |
| NORDAZEPAM | Dieldrin | CYP3A4 | — | CYP3A4 | — |
| OXAZEPAM | Dieldrin | CYP2B10 | — | CYP2B10 | — |
| TEMAZEPAM | Dieldrin | CYP3A4 | — | CYP3A4 | — |
| TRIAZOLAM | Dieldrin | CYP3A4 | — | CYP3A4 | — |
| ALPRAZOLAM | Endosulfan | CYP3A4; CYP3A5 | — | CYP3A4; CYP3A5 | — |
| CLOBAZAM | Endosulfan | CYP2B6; CYP3A4 | — | — | — |
| CLONAZEPAM | Endosulfan | CYP2B1 | — | CYP2B1 | — |
| DIAZEPAM | Endosulfan | CYP2B1; CYP2B10; CYP2B6; CYP3A4 | — | CYP2B1; CYP2B10; CYP3A4 | — |
| ESTAZOLAM | Endosulfan | CYP3A4 | — | CYP3A4 | — |
| FLUNITRAZEPAM | Endosulfan | CYP3A4; CYP3A5 | UGT1A1 | CYP3A4; CYP3A5; UGT1A1 | — |
| MEDAZEPAM | Endosulfan | CYP3A4 | — | CYP3A4 | — |
| MIDAZOLAM | Endosulfan | CYP1A1; CYP2B10; CYP2C29; CYP2E1; CYP3A11; CYP3A4; CYP3A5 | UGT1A1 | CYP1A1; CYP2B10; CYP2C29; CYP2E1; CYP3A11; CYP3A4; CYP3A5 | — |
| NITRAZEPAM | Endosulfan | CYP3A4 | — | CYP3A4 | — |
| NORDAZEPAM | Endosulfan | CYP3A4 | — | CYP3A4 | — |
| OXAZEPAM | Endosulfan | CYP2B1; CYP2B10 | UGT1A1 | CYP2B1; CYP2B10 | — |
| TEMAZEPAM | Endosulfan | CYP3A4 | — | CYP3A4 | — |
| TRIAZOLAM | Endosulfan | CYP3A4 | — | CYP3A4 | — |
| ALPRAZOLAM | Fipronil | CYP3A23-3A1; CYP3A4; CYP3A5 | — | CYP3A23-3A1; CYP3A4; CYP3A5 | P14867; P31644 |
| CLOBAZAM | Fipronil | CYP2B6; CYP2C19; CYP3A4 | — | — | — |
| CLONAZEPAM | Fipronil | CYP2B1 | — | CYP2B1 | — |
| DIAZEPAM | Fipronil | CYP2B1; CYP2B10; CYP2B2; CYP2B6; CYP2C19; CYP2C9; CYP3A4 | — | CYP2B1; CYP2B10; CYP2B2; CYP2C19; CYP3A4 | P14867; P31644 |
| ESTAZOLAM | Fipronil | CYP3A4 | — | CYP3A4 | — |
| FLUNITRAZEPAM | Fipronil | CYP2C19; CYP3A4; CYP3A5 | UGT1A1; UGT2B15 | CYP2C19; CYP3A4; CYP3A5 | P14867; P31644 |
| LORAZEPAM | Fipronil | — | UGT2B15 | — | — |
| MEDAZEPAM | Fipronil | CYP3A4 | — | CYP3A4 | — |
| MIDAZOLAM | Fipronil | CYP1A1; CYP2B10; CYP2C19; CYP2C29; CYP2C9; CYP2D6; CYP2E1; CYP3A11; CYP3A2; CYP3A23-3A1; CYP3A4; CYP3A5 | UGT1A1 | CYP1A1; CYP2B10; CYP2C29; CYP2E1; CYP3A11; CYP3A2; CYP3A23-3A1; CYP3A4; CYP3A5 | — |
| NITRAZEPAM | Fipronil | CYP3A4 | — | CYP3A4 | — |
| NORDAZEPAM | Fipronil | CYP3A4 | — | CYP3A4 | — |
| OXAZEPAM | Fipronil | CYP2B1; CYP2B10; CYP2B2 | UGT1A1; UGT1A9; UGT2B15 | CYP2B1; CYP2B10; CYP2B2 | — |
| PENTOBARBITAL | Fipronil | — | — | — | P14867 |
| TEMAZEPAM | Fipronil | CYP3A4 | — | CYP3A4 | — |
| TRIAZOLAM | Fipronil | CYP3A4 | — | CYP3A4 | P14867; P31644 |
| ZOLPIDEM | Fipronil | — | — | — | P14867; P31644 |

## Receptor sharing versus metabolism

GABA-A sharing is a receptor-level overlap from the saved active-target results. CYP/UGT sharing is a gene-level metabolism-record overlap from CTD/ClinPGx/evidence records. These are different mechanisms; their directions can differ, and neither overlap establishes a net interaction or toxicity outcome.

## Limits

The 117 CYP rows use `activity_call=reported`, not `active`. Interpret them as reported substrate/metabolism or enzyme-related relationships only, not binding affinity. Species and CTD interaction types remain source-specific. No concentrations, dose adjustments, clinical outcomes, or toxicity magnitudes are inferred.
