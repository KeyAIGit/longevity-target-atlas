# Longevity Target Atlas

**A gene-by-gene evidence atlas of aging and longevity targets, built for people and for AI agents.**

Choosing an aging target means reading hundreds of papers across yeast, worms, mice and failed human
trials, then guessing how much of it holds. The atlas does that work the same way for every human
gene: one structure, one A–D grading scale, and every claim traceable to its source. Each dossier comes
as a PDF for people and as a JSON twin that an AI agent can query.

[Browse the atlas](https://keyaigit.github.io/longevity-target-atlas/) ·
[Download the latest release](https://github.com/KeyAIGit/longevity-target-atlas/releases/latest) ·
[Data on Hugging Face](https://huggingface.co/datasets/Bekzod25/longevity-target-atlas-data) ·
[Use it from an AI agent](#for-ai-agents) ·
[Request a dossier](https://github.com/KeyAIGit/longevity-target-atlas/issues/new?template=dossier-request.yml)

> Release v0.1.0 · 6 December 2026 · not peer-reviewed; expert review of the dossiers is pending ·
> not medical advice.

## What is in v0.1.0

| Layer | Contents |
|---|---|
| **Backbone** | All 19,300 approved human protein-coding genes (HGNC), each scored for curated aging evidence, loss-of-function constraint (gnomAD), tissue expression (GTEx), druggability (Open Targets) and network proximity to established aging genes (STRING). A computed card for every gene. |
| **Tiers** | Tier 1: 136 genes with direct mammalian, human-genetic or top-curated evidence · Tier 2: 2,964 with any curated evidence · Tier 3: 16,200 with none yet |
| **Dark aging genome** | 100 genes with no curated aging evidence that are wired to aging genes in the protein network yet have at most 25 aging papers: candidates almost nobody is working on |
| **Deep dossiers** | MTOR, the pilot: 68 sourced claims, 50 verbatim quotes all verified against their sources, 37 curated aging-intent trials, 6 patent families screened |

### First dossier: MTOR

| Lifespan (model organisms) | Human genetics | Human interventional | Druggability | Safety at aging doses | Commercial |
|:---:|:---:|:---:|:---:|:---:|:---:|
| **A** | **C** | **C** | **A** | **B** | **B−** |

*Best-validated pharmacological longevity target in animals; unproven in humans. Pursue
mTORC1-selective, intermittent inhibition via an indication with a hard endpoint.* Confidence: moderate.

The dossier is attached to every release as PDF, JSON and Markdown.

## Get the data

Every release attaches the full tables, the evidence tables and the dossiers. The newest files are
always at `https://github.com/KeyAIGit/longevity-target-atlas/releases/latest/download/<file>`.

```python
import pandas as pd

base = "https://github.com/KeyAIGit/longevity-target-atlas/releases/latest/download/"
genes = pd.read_parquet(base + "genes.parquet")          # 19,300 genes, one row each
claims = pd.read_parquet(base + "claims.parquet")        # every sourced claim in the dossiers
tier1 = genes[genes.tier == 1].sort_values("aging_evidence_score", ascending=False)
```

| File | What it holds |
|---|---|
| `genes.parquet` | One row per gene: IDs, evidence score and tier, aging-database annotations, constraint, expression, network prior, tractability, UniProt function and disease links |
| `cards.parquet` | A computed Markdown card per gene |
| `tier1.csv`, `dark_genome_top100.csv`, `summary.json` | Tier-1 genes, the dark aging genome, build summary |
| `claims`, `experiments`, `trials`, `sources`, `patents`, `scores` (`.parquet`) | Dossier evidence as tables |
| `<GENE>_dossier_<version>.pdf` / `.json` / `.md` | The dossiers |
| `SHA256SUMS.txt` | Checksums |

The same data are mirrored on Hugging Face:
[longevity-target-atlas-data](https://huggingface.co/datasets/Bekzod25/longevity-target-atlas-data) (tables) and
[longevity-target-atlas-dossiers](https://huggingface.co/datasets/Bekzod25/longevity-target-atlas-dossiers)
(one folder per gene, keyed by HGNC ID).

## For AI agents

The atlas ships an MCP server. Add it to Claude Code with

```bash
claude mcp add longevity-atlas -- uvx --from git+https://github.com/KeyAIGit/longevity-target-atlas longevity-atlas-mcp
```

or to any MCP client (Claude Desktop, Cursor, VS Code) as a stdio server:

```json
{"mcpServers": {"longevity-atlas": {"command": "uvx",
  "args": ["--from", "git+https://github.com/KeyAIGit/longevity-target-atlas", "longevity-atlas-mcp"]}}}
```

Tools: `get_gene` (tier, evidence score, constraint, expression, druggability, network proximity, card,
dossier scorecard), `search_genes`, `dark_aging_genome`, `list_dossiers` and `get_dossier` (every claim
with its source and verified quote). The server reads the latest release. `space/` holds the same tools
as a Gradio app with a search UI and a hosted MCP endpoint, ready for Hugging Face Spaces.

## How it works

- **Key.** The HGNC ID, never the symbol: symbols get renamed (MTOR used to be FRAP1).
- **Evidence score** = GenAge human [0.5 + 3·human link + 2·mammal + 1·model + 0.5·cell +
  0.5·(functional, upstream or downstream)] + Open Genes confidence [0.5–4] + 1·LongevityMap significant
  + 0.5·CellAge. Tier 1: score ≥ 3.5; Tier 2: score > 0; Tier 3: 0.
- **Network prior.** Hypergeometric enrichment of Tier-1 genes among a gene's STRING v12 partners
  (combined score ≥ 700), reported as −log10 p.
- **Dark aging genome.** Tier-3 genes with ≥ 5 high-confidence partners, ≥ 3 of them Tier-1, and ≤ 25
  aging papers in Europe PMC, ranked by network prior.
- **Dossiers.** Six dimensions graded on one scale: lifespan evidence in model organisms, human genetic
  support, human interventional evidence, druggability, safety at the doses that matter for aging, and
  commercial attractiveness. A = strong and replicated · B = consistent but limited · C = suggestive,
  indirect or mixed · D = absent or contradicted. Plus a one-sentence verdict with a confidence level.
- **Traceable claims.** Every factual statement is a claim record naming its source (PMID/DOI, dataset
  and version, or URL with access date). Verbatim quotes are checked automatically against the source
  abstract, open-access full text or drug label; a release requires every quote to verify. Numbers from
  databases are recomputed by script, not transcribed.

Full protocol: [`docs/grading-protocol.md`](docs/grading-protocol.md). Layout and release plan:
[`docs/data-layout.md`](docs/data-layout.md). Dossier schema: [`schema/`](schema/).

## Reproduce

```bash
pip install -r requirements.txt
python -m playwright install chromium
bash scripts/release.sh v0.1.0      # fetches ~240 MB of public sources, rebuilds everything into dist/
```

The [Release workflow](.github/workflows/release.yml) runs the same script on GitHub Actions, attaches
the files to a release, redeploys the [website](https://keyaigit.github.io/longevity-target-atlas/) and
refreshes the data on the 1st of each month.

| Path | What it is |
|---|---|
| `engine/` | Backbone pipeline, Markdown renderer, release assembly, Hugging Face publishing |
| `genes/<SYMBOL>/` | A dossier pack: fetch scripts, claim records with quote checks, curated inputs, figures, PDF build |
| `atlas_mcp/` | The MCP server for AI agents (`longevity-atlas-mcp`) |
| `site/` | The atlas website, built from each release and served on GitHub Pages |
| `space/` | Search UI and hosted MCP endpoint (Gradio app for Hugging Face Spaces) |
| `data/backbone/` | Small tables from the v0.1.0 build |
| `docs/`, `schema/` | Grading protocol, data layout, dossier JSON Schema |

## Next

- Dossiers on the Tier-1 targets with drugs in hand: IGF1R, GHR, AGTR1, PPARG, SIRT1, FOXO3, KL,
  CDKN2A and TERT.
- Expert review of each dossier, with reviewers credited by name ([how it works](docs/expert-review.md)).
- A versioned DOI for every major release.

## Work with us

- **Need a dossier on your target?** [Request one](https://github.com/KeyAIGit/longevity-target-atlas/issues/new?template=dossier-request.yml).
- **Using the atlas in a company or an investment process?** Take a
  [commercial license](https://github.com/KeyAIGit/longevity-target-atlas/issues/new?template=commercial-license.yml).
- **Work on one of these targets?** [Review its dossier](https://github.com/KeyAIGit/longevity-target-atlas/issues/new?template=expert-review.yml);
  reviewers are credited by name. Found a single error? [Send a correction](https://github.com/KeyAIGit/longevity-target-atlas/issues/new?template=correction.yml).

## License and citation

Code: [Apache-2.0](LICENSE). Atlas content (grades, verdicts, syntheses, dossiers, computed scores,
tiers and cards): [CC BY-NC 4.0](LICENSES/CC-BY-NC-4.0.txt), free for academic and non-profit use;
commercial licenses are available. Facts from HGNC, UniProt, gnomAD, GTEx, STRING, HAGR, Open Genes,
Open Targets, ChEMBL, Europe PMC, ClinicalTrials.gov and openFDA remain under their sources' terms; see
[LICENSING.md](LICENSING.md).

Cite with [`CITATION.cff`](CITATION.cff): *Longevity Target Atlas contributors. Longevity Target Atlas:
a gene-by-gene evidence atlas of aging and longevity targets, release v0.1.0.*

Not medical advice. Provided as is, without warranty.
