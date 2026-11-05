# Data layout and storage plan (v0.1)

Tables are the source of truth; documents are rendered from them and can always be rebuilt.

## Key

HGNC ID, never the symbol (symbols get renamed: MTOR used to be FRAP1).
Paths shard by `floor(hgnc_number / 100)`, zero-padded: `by-hgnc/039/HGNC_3942/`.

## Where things live

| Place | Contents | Access |
|---|---|---|
| GitHub `longevity-target-atlas` | Code, schema, grading protocol, gene packs, small tables | Private |
| Hugging Face dataset `…-data` | Parquet tables: genes, cards, claims, sources, experiments, trials, compounds, edges, scores | Private until release, then CC BY-NC |
| Hugging Face dataset `…-dossiers` | Per gene: `dossier.pdf`, `dossier.json`, `dossier.md`; `index.parquet` maps symbol → HGNC → path | Private until release |
| Hugging Face Space (later) | Search UI and MCP endpoint for agents | Public at release |
| Object storage (HF bucket or R2) | Raw source dumps, literature cache, drafts, logs; holds non-redistributable data | Private |
| Zenodo (at release) | DOI snapshot per major release, packed into ≤100 archives | Public |

## Limits that shape the layout

- Hugging Face: <100k files per repo, <10k entries per folder, batch commits (UX degrades after a few thousand commits).
- GitHub: keep repo <1 GB, files <100 MB — code and small tables only.
- Zenodo: 50 GB and 100 files per record.

## Volume (estimate from the MTOR pilot)

~25 KB per PDF page, ~600 B per claim record. Full atlas ≈ 500k pages, ≈ 1M claims → ≈ 21 GB public
(PDF 12.5 GB, embeddings 4 GB, figures 2.5 GB, Markdown 1.5 GB, tables <1 GB); raw cache 50–300 GB private.

## Versioning

Release = tag (`v0.1`, `v0.2`, …). Each gene record carries its own version and changelog.
Monthly batch updates. Claim IDs are stable within a gene (`MTOR-E07`).
