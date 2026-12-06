---
license: cc-by-nc-4.0
pretty_name: Longevity Target Atlas — gene dossiers
language:
- en
tags:
- biology
- genomics
- aging
- longevity
- geroscience
- drug-discovery
configs:
- config_name: index
  data_files: index.parquet
  default: true
---

# Longevity Target Atlas — gene dossiers

[Browse the atlas](https://keyaigit.github.io/longevity-target-atlas/) · [Code and method]({{GH}})

Decision-grade dossiers on aging and longevity targets: what the evidence says, how strong it is,
what has been tried in people, what is safe at the doses that matter for aging, and whether a drug
program makes sense. One folder per human gene, keyed by HGNC ID:

- `dossier.pdf` — the report for people;
- `dossier.json` — its machine-readable twin: every factual statement is a claim record naming its
  source (PMID/DOI, dataset version or URL with access date);
- `dossier.md` — the same content in Markdown.

**Release {{TAG}}** · {{N_DOSSIERS}} dossier(s) · {{N_CLAIMS}} claims · {{N_QUOTES}} verbatim quotes,
all checked automatically against the source · not peer-reviewed; expert review pending · not medical
advice.

| Gene | Lifespan (model organisms) | Human genetics | Human interventional | Druggability | Safety at aging doses | Commercial | Verdict |
|---|---|---|---|---|---|---|---|
{{DOSSIER_ROWS}}

A = strong and replicated · B = consistent but limited · C = suggestive, indirect or mixed · D = absent
or contradicted.

## Read a dossier

```python
import json
from huggingface_hub import hf_hub_download

repo = "{{HF_OWNER}}/longevity-target-atlas-dossiers"
index = json.load(open(hf_hub_download(repo, "index.json", repo_type="dataset")))
entry = index["MTOR"]  # {"hgnc": "HGNC:3942", "path": "by-hgnc/039/HGNC_3942/", "version": "0.1-pilot"}
dossier = json.load(open(hf_hub_download(repo, entry["path"] + "dossier.json", repo_type="dataset")))
print(dossier["scorecard"]["verdict"])
```

Folders shard by `floor(hgnc_number / 100)`: MTOR (HGNC:3942) lives in `by-hgnc/039/HGNC_3942/`.
The key is the HGNC ID, never the symbol, because symbols get renamed (MTOR used to be FRAP1).

AI agents can read the same dossiers through the atlas MCP server
(`uvx --from git+{{GH}} longevity-atlas-mcp`; setup in the [README]({{GH}}#for-ai-agents)). Tables for every
gene are in [`{{HF_OWNER}}/longevity-target-atlas-data`](https://huggingface.co/datasets/{{HF_OWNER}}/longevity-target-atlas-data).

## Request a dossier

Need one on your target? Open a [dossier request]({{GH}}/issues/new?template=dossier-request.yml).
Researchers who [review a dossier]({{GH}}/issues/new?template=expert-review.yml) are credited in it by name;
single errors go through the [correction form]({{GH}}/issues/new?template=correction.yml).

## License

Atlas content: CC BY-NC 4.0, free for academic and non-profit use; companies and investors need a
[commercial license]({{GH}}/issues/new?template=commercial-license.yml). Quotes and third-party facts
stay under their sources' terms; see `LICENSING.md`.
