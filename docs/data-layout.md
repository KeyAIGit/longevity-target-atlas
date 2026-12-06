# Data layout and release plan

Tables are the source of truth; documents are rendered from them and can always be rebuilt.

## Key

HGNC ID, never the symbol (symbols get renamed: MTOR used to be FRAP1).
Per-gene paths shard by `floor(hgnc_number / 100)`, zero-padded: `by-hgnc/039/HGNC_3942/`.

## Where things live

| Place | Contents | Access |
|---|---|---|
| GitHub `KeyAIGit/longevity-target-atlas` | Code, schema, grading protocol, dossier packs and their curated inputs, small tables | Public |
| GitHub releases | Every file of a release: `genes`, `cards`, evidence tables, dossiers (PDF, JSON, Markdown), checksums | Public; the canonical download |
| Hugging Face dataset `Bekzod25/longevity-target-atlas-data` | Parquet tables: genes, cards, tier lists, claims, experiments, trials, sources, patents, scores | Public mirror |
| Hugging Face dataset `Bekzod25/longevity-target-atlas-dossiers` | Per gene: `dossier.pdf`, `dossier.json`, `dossier.md`; `index.parquet` maps symbol → HGNC → path | Public mirror |
| Website `keyaigit.github.io/longevity-target-atlas` (`site/`) | Gene search, computed cards, Tier-1 and dark-genome tables, dossier scorecards; rebuilt from each release | Public |
| MCP server `atlas_mcp/` (`longevity-atlas-mcp`) | Tools for AI agents over the latest release; runs with `uvx` from this repository | Public |
| Hugging Face Space (`space/`) | Search UI and hosted MCP endpoint; a Gradio Space needs a PRO account to host | Ready to deploy |
| Object storage | Raw source dumps, literature cache, drafts and logs, including data that may not be redistributed | Private |
| Zenodo | DOI snapshot per major release | Public (planned) |

## Release flow

`scripts/release.sh` rebuilds everything from public sources into `dist/`; the
[Release workflow](../.github/workflows/release.yml) runs it on GitHub Actions, attaches `dist/assets/`
to a GitHub release and, when the `HF_TOKEN` secret is set, mirrors `dist/hf-data/`,
`dist/hf-dossiers/` and `space/` to Hugging Face. The [Mirror to Hugging Face](../.github/workflows/hf-mirror.yml)
workflow republishes an existing release build there without rebuilding. A monthly run refreshes the backbone as
the sources update. Curated dossier content is versioned in git: a rebuild re-checks every claim and quote against
the day's sources and reports any difference instead of shipping it.

## Limits that shape the layout

- Hugging Face: < 100k files per repository, < 10k entries per folder, commits batched.
- GitHub: repository < 1 GB, files < 100 MB, so code and small tables only; release assets carry the rest.
- Zenodo: 50 GB and 100 files per record.

## Volume (estimate from the MTOR pilot)

About 25 KB per PDF page and 600 B per claim record. The full atlas would be about 500k pages and 1M
claims: roughly 21 GB public (PDF 12.5 GB, embeddings 4 GB, figures 2.5 GB, Markdown 1.5 GB, tables
< 1 GB) and a raw cache of 50–300 GB kept private.

## Versioning

Release = tag (`v0.1.0`, `v0.2.0`, …); monthly data refreshes are tagged `data-YYYY-MM-DD`. Each gene
record carries its own version and changelog. Claim IDs are stable within a gene (`MTOR-E07`).
