# PubChem BioAssay cross-check

PubChem rows were limited to assay names or target annotations explicitly mentioning GABA-A/GABAA or GABA receptor subunits. Outcome calls are retained as database labels; they do not assign interaction direction.

- ChEMBL-screened substances: 46 (active: 22)
- Substances with at least one qualifying PubChem GABA-A assay: 21
- Neither database provided a positive GABA-A call and no PubChem GABA-A result was available: 21

| Category | Count | Compounds |
| --- | ---: | --- |
| match | 16 | ALPRAZOLAM, AMOBARBITAL, CLONAZEPAM, COCAINE, DIAZEPAM, ESTAZOLAM, FLUNITRAZEPAM, FLURAZEPAM, LORAZEPAM, MIDAZOLAM, NITRAZEPAM, NORDAZEPAM, PEMOLINE, PENTOBARBITAL, TRIAZOLAM, ZOLPIDEM |
| mismatch | 5 | CLOBAZAM, HALAZEPAM, MEDAZEPAM, OXAZEPAM, TEMAZEPAM |
| PubChem-only | 0 | — |
| ChEMBL-only | 4 | BROMAZEPAM, CAMAZEPAM, ETIZOLAM, LORMETAZEPAM |

## Final Fipronil pairs

| Pair member | Qualifying PubChem assays | PubChem/ChEMBL category |
| --- | ---: | --- |
| Fipronil / Zolpidem | 483 | match |
| Fipronil / Diazepam | 1678 | match |
| Fipronil / Alprazolam | 81 | match |
| Fipronil / Flunitrazepam | 184 | match |
| Fipronil / Triazolam | 95 | match |
| Fipronil / Pentobarbital | 48 | match |

Category definitions compare the binary ChEMBL screen call with whether any qualifying PubChem GABA-A assay is Active. Match includes both active calls and measured inactive calls in both sources; mismatch is ChEMBL active versus measured PubChem inactive; PubChem-only is PubChem Active without a ChEMBL active call; ChEMBL-only is an active ChEMBL call without a qualifying PubChem result. Compounds with no positive call and no PubChem GABA-A result are listed separately as not assessable. Assay records differ in design and are not independent replications.

The PubChem cross-check is a separate assay-level sensitivity analysis. It does not change the six-pair result or the antagonist conclusion.
