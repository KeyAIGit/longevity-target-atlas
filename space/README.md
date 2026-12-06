---
title: Longevity Target Atlas
emoji: 🧬
colorFrom: green
colorTo: blue
sdk: gradio
sdk_version: 6.33.0
python_version: "3.12"
app_file: app.py
pinned: true
license: apache-2.0
short_description: Aging & longevity target atlas with an MCP server
tags:
  - mcp-server
  - biology
  - genomics
  - aging
  - longevity
  - drug-discovery
---

# Longevity Target Atlas

Search every human protein-coding gene for its link to aging and its promise as a drug target, read
graded dossiers, and give AI agents the same data over MCP.

MCP endpoint: `https://bekzod25-longevity-target-atlas.hf.space/gradio_api/mcp/`
(SSE: `https://bekzod25-longevity-target-atlas.hf.space/gradio_api/mcp/sse`). Tools: `get_gene`,
`search_genes`, `dark_aging_genome`, `list_dossiers`, `get_dossier`.

Data: the latest release of [KeyAIGit/longevity-target-atlas](https://github.com/KeyAIGit/longevity-target-atlas),
mirrored in [longevity-target-atlas-data](https://huggingface.co/datasets/Bekzod25/longevity-target-atlas-data) and
[longevity-target-atlas-dossiers](https://huggingface.co/datasets/Bekzod25/longevity-target-atlas-dossiers).
App code: Apache-2.0. Atlas content: CC BY-NC 4.0, commercial licenses available. Not medical advice.
