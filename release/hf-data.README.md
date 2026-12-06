---
license: cc-by-nc-4.0
pretty_name: Longevity Target Atlas — data tables
language:
- en
tags:
- biology
- genomics
- aging
- longevity
- geroscience
- drug-discovery
- target-prioritization
size_categories:
- 10K<n<100K
configs:
- config_name: genes
  data_files: backbone/genes.parquet
  default: true
- config_name: cards
  data_files: backbone/cards.parquet
- config_name: tier1
  data_files: backbone/tier1.csv
- config_name: dark_genome_top100
  data_files: backbone/dark_genome_top100.csv
- config_name: claims
  data_files: evidence/claims.parquet
- config_name: experiments
  data_files: evidence/experiments.parquet
- config_name: trials
  data_files: evidence/trials.parquet
- config_name: sources
  data_files: evidence/sources.parquet
- config_name: patents
  data_files: evidence/patents.parquet
- config_name: scores
  data_files: evidence/scores.parquet
---

# Longevity Target Atlas — data tables

[Browse the atlas](https://keyaigit.github.io/longevity-target-atlas/) · [Code and method]({{GH}})

Every human protein-coding gene, scored the same way for its link to aging and its promise as a drug
target. {{GENES}} genes, each with curated aging evidence, loss-of-function constraint, tissue
expression, druggability and its distance in the protein network from established aging genes, sorted
into three tiers. Deep dossiers add graded, fully sourced evidence on single targets, readable by
people and by AI agents.

**Release {{TAG}}** · sources retrieved {{RETRIEVED}} · not peer-reviewed; expert review of the dossiers
is pending · not medical advice.

| Tier | Rule | Genes |
|---|---|---|
| 1 | Evidence score ≥ 3.5: direct mammalian, human-genetic or top-curated evidence | {{TIER1}} |
| 2 | Any evidence in GenAge, Open Genes, LongevityMap or CellAge | {{TIER2}} |
| 3 | No curated aging evidence yet (computed card only) | {{TIER3}} |

Tier 1 starts with {{TIER1_TOP}}. Coverage: UniProt {{WITH_UNIPROT}} · gnomAD constraint
{{WITH_GNOMAD}} · GTEx expression {{WITH_GTEX}} · STRING high-confidence network {{IN_STRING}} · Open
Targets tractability {{WITH_TRACT}} genes ({{APPROVED}} with an approved drug, {{CLINICAL}} more with
clinical-stage compounds).

## The dark aging genome

Genes with no curated aging evidence that sit among aging genes in the protein network and are
rarely studied in aging: candidates nobody is working on yet. `dark_genome_top100` lists {{N_DARK}}
Tier-3 genes with at least 3 Tier-1 partners among ≥ 5 high-confidence STRING v12 partners and at most
25 aging papers in Europe PMC, ranked by network prior. The first ten:

| Gene | Name | Tier-1 partners | Network prior (−log10 p) | Aging papers |
|---|---|---|---|---|
{{DARK_TOP10}}

## Tables

| Config | Rows | What it holds |
|---|---|---|
| `genes` | {{GENES}} | One row per gene: IDs, evidence score and tier, aging-database annotations, gnomAD constraint, GTEx expression, STRING network prior, Open Targets tractability, UniProt function and disease links |
| `cards` | {{N_CARDS}} | A short computed card per gene in Markdown |
| `tier1` | {{TIER1}} | Tier-1 genes, key columns |
| `dark_genome_top100` | {{N_DARK}} | The dark aging genome (above) with literature counts |
| `claims` | {{N_CLAIMS}} | Every factual statement in the dossiers, with its source and, where quoted, the verified quote |
| `experiments` | {{N_EXPERIMENTS}} | Lifespan experiments from the dossiers: species, intervention, direction, effect, grade |
| `trials` | {{N_TRIALS}} | Curated aging-intent clinical trials linked to a target |
| `sources` | {{N_SOURCES}} | Papers, datasets and web sources cited by the dossiers |
| `patents` | {{N_PATENTS}} | Patent families screened per target |
| `scores` | {{N_DOSSIERS}} | Dossier scorecards: six grades, verdict and confidence |

Gene dossiers (PDF, JSON, Markdown) live in
[`{{HF_OWNER}}/longevity-target-atlas-dossiers`](https://huggingface.co/datasets/{{HF_OWNER}}/longevity-target-atlas-dossiers).

## Load

```python
import pandas as pd
genes = pd.read_parquet("hf://datasets/{{HF_OWNER}}/longevity-target-atlas-data/backbone/genes.parquet")
tier1 = genes[genes.tier == 1].sort_values("aging_evidence_score", ascending=False)
```

or with `datasets`: `load_dataset("{{HF_OWNER}}/longevity-target-atlas-data", "genes", split="train")`.
The same files are attached to each [GitHub release]({{GH}}/releases).

## For AI agents

The atlas ships an MCP server: `uvx --from git+{{GH}} longevity-atlas-mcp`. Any MCP client (Claude,
Cursor, VS Code) can then look up a gene's card, search and filter genes, list the dark aging genome and
read full dossiers. Setup: [README]({{GH}}#for-ai-agents).

## Method

`evidence score = GenAge human [0.5 + 3·human_link + 2·mammal + 1·model + 0.5·cell + 0.5·(functional|upstream|downstream)]
+ Open Genes confidence [highest 4, high 3, moderate 2, low 1, lowest 0.5] + 1·LongevityMap significant + 0.5·CellAge`.
The network prior is the hypergeometric enrichment of Tier-1 genes among a gene's STRING v12 partners
(combined score ≥ 700), reported as −log10 p. Open Genes publishes no data licence, so its confidence
level enters the score but is not redistributed; `opengenes_listed` records only whether a gene is
listed. Everything here is rebuilt from public sources by the code in
[{{GH}}]({{GH}}), and the grading protocol is in its `docs/`.

## License

Atlas content (scores, tiers, cards, grades, verdicts, syntheses): CC BY-NC 4.0. Academic and
non-profit use is free; companies and investors need a commercial license, available through the
[Commercial license]({{GH}}/issues/new?template=commercial-license.yml) request form. Facts from
HGNC, UniProt, gnomAD, GTEx, STRING, HAGR, Open Targets and the other sources stay under their own
terms; see `LICENSING.md`.

## Citation

Longevity Target Atlas contributors. *Longevity Target Atlas: a gene-by-gene evidence atlas of aging
and longevity targets*, release {{TAG}}. {{GH}}
