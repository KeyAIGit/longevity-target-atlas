# Longevity Target Atlas (working title)

A gene-by-gene atlas of aging and longevity targets. Every human protein-coding gene gets a
record with the same structure, the same A–D grades and a machine-readable twin, so a person
can read one section and an AI agent can query all of them.

**Status: private pilot (v0.1). Not peer-reviewed. Not medical advice.**

## What is here

| Path | What it is |
|---|---|
| `engine/` | Backbone pipeline for all ~19,300 protein-coding genes: sources, evidence score, tiers, STRING network prior, computed cards, "dark aging genome" ranking |
| `genes/<SYMBOL>/` | Deep dossier packs: fetch scripts, claim records with verbatim-quote checks, figures, HTML template, PDF build |
| `docs/` | Grading protocol, data layout, storage plan |
| `schema/` | JSON Schema of the per-gene dossier file |
| `data/` | Small release tables (tier lists, candidate lists, summaries); large tables live on Hugging Face |

## Tiers (v0.1 backbone)

| Tier | Rule | Genes |
|---|---|---|
| 1 | Aging evidence score ≥ 3.5 (direct mammalian, human-genetic or top-curated evidence) | 136 |
| 2 | Any evidence in GenAge, Open Genes, LongevityMap or CellAge | 2,964 |
| 3 | No curated aging evidence yet (computed card only) | 16,199 |

Deep dossiers: Tier 1 first. Pilot: MTOR.

## Reproduce

```bash
pip install pandas pyarrow scipy requests matplotlib playwright pypdf
python engine/fetch_backbone_sources.py raw          # ~120 MB of public sources
python engine/build_backbone.py raw build/backbone   # genes.parquet, cards.parquet, tier lists
python engine/aging_literature.py build/backbone 800 # literature attention + dark-genome ranking
# a dossier pack, e.g. MTOR:
cd genes/MTOR && python scripts/fetch_structured.py && python scripts/fetch_more.py && \
  python scripts/fetch_lit.py && python scripts/figures.py && python scripts/build_claims.py && python scripts/build_pdf.py
```

Patent screens need `SERPAPI_KEY` in the environment; never commit keys.

## Sources and licenses

HGNC, UniProt (CC BY 4.0), gnomAD v2.1.1, GTEx v8, STRING v12 (CC BY 4.0), HAGR — GenAge,
DrugAge, LongevityMap, CellAge (CC BY), Open Genes (data license not stated; attribution;
partnership pending), Open Targets Platform (CC0), ChEMBL (CC BY-SA 3.0, referenced by ID),
ClinicalTrials.gov, openFDA, Europe PMC. Atlas-authored content (grades, syntheses, designs):
intended CC BY-NC 4.0 with a commercial license for companies.
