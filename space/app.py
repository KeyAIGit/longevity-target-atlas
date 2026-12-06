"""Longevity Target Atlas: search every human protein-coding gene for its link to aging,
read graded dossiers, and serve the same data to AI agents over MCP.

Data come from the latest GitHub release of github.com/KeyAIGit/longevity-target-atlas.
Set ATLAS_DATA_DIR to a local folder of release assets to run offline.
"""
import io
import json
import math
import os
import pathlib
import threading
import time

import gradio as gr
import pandas as pd
import requests

GH = "https://github.com/KeyAIGit/longevity-target-atlas"
RELEASE = os.environ.get("ATLAS_RELEASE_URL", f"{GH}/releases/latest/download")
LOCAL = os.environ.get("ATLAS_DATA_DIR")
HF_OWNER = "Bekzod25"
SPACE_HOST = f"https://{HF_OWNER.lower()}-longevity-target-atlas.hf.space"
REFRESH_S = 6 * 3600
TRACTABILITY = ["approved drug", "clinical", "small-molecule ligandable", "antibody-accessible",
                "druggable family", "no tractability evidence"]
SORTS = {"aging_evidence_score": False, "net_prior": False, "net_tier1_neighbors": False, "loeuf": True,
         "expr_max_tpm": False}
DIMENSIONS = [("model_organism_lifespan", "Lifespan (model organisms)"), ("human_genetics", "Human genetics"),
              ("human_interventional", "Human interventional"), ("druggability", "Druggability"),
              ("safety_at_gero_doses", "Safety at aging doses"), ("commercial", "Commercial")]
COLUMNS = ["symbol", "name", "tier", "aging_evidence_score", "net_tier1_neighbors", "net_prior", "loeuf",
           "expr_max_tissue", "tractability", "hgnc_id"]

_lock = threading.Lock()
_db = {"loaded_at": 0.0, "error": None}


def _get(name):
    if LOCAL:
        return (pathlib.Path(LOCAL) / name).read_bytes()
    r = requests.get(f"{RELEASE}/{name}", timeout=180)
    r.raise_for_status()
    return r.content


def _load():
    with _lock:
        if _db.get("genes") is not None and time.time() - _db["loaded_at"] < REFRESH_S:
            return True
        try:
            genes = pd.read_parquet(io.BytesIO(_get("genes.parquet")))
            cards = pd.read_parquet(io.BytesIO(_get("cards.parquet")))
            dark = pd.read_csv(io.BytesIO(_get("dark_genome_top100.csv")))
            scores = pd.read_parquet(io.BytesIO(_get("scores.parquet")))
            index = json.loads(_get("dossier_index.json"))
            summary = json.loads(_get("summary.json"))
        except Exception as e:  # noqa: BLE001
            _db["error"] = f"{type(e).__name__}: {e}"
            return _db.get("genes") is not None
        lookup = {}
        for r in genes.itertuples():
            for col in ("prev_symbol", "alias_symbol"):
                for a in str(getattr(r, col) or "").split("|"):
                    if a and a != "None":
                        lookup.setdefault(a.strip().upper(), r.hgnc_id)
        for r in genes.itertuples():  # approved symbols and IDs win over aliases
            lookup[r.symbol.upper()] = r.hgnc_id
            lookup[r.hgnc_id.upper()] = r.hgnc_id
            lookup[r.hgnc_id.split(":")[1]] = r.hgnc_id
            if isinstance(r.ensembl_gene_id, str):
                lookup[r.ensembl_gene_id.upper()] = r.hgnc_id
            if isinstance(r.uniprot_acc, str):
                lookup[r.uniprot_acc.upper()] = r.hgnc_id
        _db.update(genes=genes.set_index("hgnc_id", drop=False), cards=dict(zip(cards.hgnc_id, cards.card_md)),
                   dark=dark, scores=scores, index=index, summary=summary, lookup=lookup,
                   dossiers={}, loaded_at=time.time(), error=None)
        return True


def _clean(v):
    if v is None:
        return None
    if isinstance(v, float) and (math.isnan(v) or math.isinf(v)):
        return None
    if hasattr(v, "item"):
        return _clean(v.item())
    return v


def _records(df):
    return [{k: _clean(v) for k, v in row.items()} for row in df.to_dict(orient="records")]


def _resolve(gene):
    if not _load():
        raise gr.Error("The atlas data are loading or unavailable; try again in a minute. " + str(_db.get("error") or ""))
    key = (gene or "").strip().upper()
    if key.startswith("HGNC_"):
        key = "HGNC:" + key[5:]
    h = _db["lookup"].get(key)
    if not h:
        raise gr.Error(f"No human protein-coding gene matches '{gene}'. Try an HGNC symbol (MTOR), an alias "
                       "(FRAP1), an HGNC ID (HGNC:3942), an Ensembl gene ID or a UniProt accession.")
    return h


def _dossier_json(symbol):
    entry = _db["index"].get(symbol)
    if not entry:
        return None
    if symbol not in _db["dossiers"]:
        name = entry.get("file") or f"{symbol}_dossier_v{entry['version'].split('-')[0]}"
        _db["dossiers"][symbol] = json.loads(_get(f"{name}.json"))
    return _db["dossiers"][symbol]


# ---------------------------------------------------------------- MCP / API tools

def _gene(gene):
    h = _resolve(gene)
    r = _db["genes"].loc[h]
    out = {k: _clean(r.get(k)) for k in (
        "hgnc_id", "symbol", "name", "location", "tier", "aging_evidence_score", "genage_human_why",
        "opengenes_listed", "longevitymap_significant", "cellage_effect", "loeuf", "pli", "missense_z",
        "expr_max_tissue", "expr_max_tpm", "expr_median_tpm", "expr_n_tissues_ge1", "expr_tau", "net_degree_hc",
        "net_tier1_neighbors", "net_enrichment", "net_prior", "net_tier1_examples", "tractability",
        "ensembl_gene_id", "uniprot_acc", "function", "diseases")}
    out["card_markdown"] = _db["cards"].get(h)
    sc = _db["scores"][_db["scores"].hgnc_id == h]
    out["dossier"] = _records(sc)[0] if len(sc) else None
    out["source_release"] = RELEASE
    return out


def _search(tier="1", tractability="any", min_evidence_score=0.0, name_contains="", sort_by="aging_evidence_score",
            limit=25):
    if not _load():
        raise gr.Error("The atlas data are loading or unavailable; try again in a minute.")
    df = _db["genes"]
    if str(tier) in ("1", "2", "3"):
        df = df[df.tier == int(tier)]
    if tractability and tractability != "any":
        df = df[df.tractability == tractability]
    if min_evidence_score:
        df = df[df.aging_evidence_score >= float(min_evidence_score)]
    if name_contains:
        t = name_contains.strip()
        df = df[df.symbol.str.contains(t, case=False, regex=False) | df["name"].str.contains(t, case=False, regex=False)
                | df["function"].fillna("").str.contains(t, case=False, regex=False)]
    key = sort_by if sort_by in SORTS else "aging_evidence_score"
    df = df.sort_values([key, "net_prior"], ascending=[SORTS[key], False], na_position="last")
    return _records(df[COLUMNS].head(max(1, min(int(limit), 200))))


def _dark(limit=25):
    if not _load():
        raise gr.Error("The atlas data are loading or unavailable; try again in a minute.")
    cols = ["symbol", "name", "net_tier1_neighbors", "net_prior", "papers_aging", "papers_total", "loeuf",
            "expr_max_tissue", "tractability", "net_tier1_examples", "hgnc_id"]
    return _records(_db["dark"][cols].head(max(1, min(int(limit), 100))))


def _dossiers():
    if not _load():
        raise gr.Error("The atlas data are loading or unavailable; try again in a minute.")
    return _records(_db["scores"])


def _dossier(gene):
    h = _resolve(gene)
    symbol = _db["genes"].loc[h, "symbol"]
    d = _dossier_json(symbol)
    if d is None:
        raise gr.Error(f"{symbol} has no deep dossier yet (its computed card is available through get_gene). "
                       f"Request one: {GH}/issues/new?template=dossier-request.yml")
    return d



# ---------------------------------------------------------------- MCP tools (JSON in, JSON out)

def _json(obj):
    return json.dumps(obj, ensure_ascii=False, default=str)


def get_gene(gene: str) -> str:
    """Look up one human protein-coding gene in the Longevity Target Atlas.

    Returns its tier (1 = strongest curated aging evidence, 3 = none yet), aging evidence score,
    loss-of-function constraint (gnomAD LOEUF, pLI), peak tissue expression (GTEx v8), druggability
    (Open Targets tractability), network proximity to established aging genes (STRING v12), UniProt
    function, a short computed card in Markdown, and the dossier scorecard if a deep dossier exists.

    Args:
        gene: HGNC symbol (e.g. "MTOR"), previous symbol or alias (e.g. "FRAP1"), HGNC ID ("HGNC:3942"),
            Ensembl gene ID or UniProt accession.
    """
    return _json(_gene(gene))


def search_genes(tier: str = "1", tractability: str = "any", min_evidence_score: float = 0.0,
                 name_contains: str = "", sort_by: str = "aging_evidence_score", limit: int = 25) -> str:
    """Search and rank genes in the Longevity Target Atlas.

    Args:
        tier: "1", "2", "3" or "any". Tier 1 = direct mammalian, human-genetic or top-curated aging evidence.
        tractability: "any" or one of: approved drug, clinical, small-molecule ligandable,
            antibody-accessible, druggable family, no tractability evidence.
        min_evidence_score: keep genes with an aging evidence score at least this high (0 to about 10).
        name_contains: optional case-insensitive text to find in the gene symbol, name or UniProt function.
        sort_by: aging_evidence_score, net_prior (network proximity to aging genes), net_tier1_neighbors,
            loeuf (lower = more constrained) or expr_max_tpm.
        limit: number of genes to return (1 to 200).
    """
    return _json(_search(tier, tractability, min_evidence_score, name_contains, sort_by, limit))


def dark_aging_genome(limit: int = 25) -> str:
    """List the 'dark aging genome': genes with no curated aging evidence that sit among aging genes in
    the protein network (at least 3 Tier-1 partners in STRING v12) yet have at most 25 aging papers in
    Europe PMC. Ranked by network prior (-log10 p of the enrichment). Candidates few groups study.

    Args:
        limit: number of genes to return (1 to 100).
    """
    return _json(_dark(limit))


def list_dossiers() -> str:
    """List the deep gene dossiers in the atlas with their six A-D grades, verdict and confidence.
    A = strong and replicated, B = consistent but limited, C = suggestive or mixed, D = absent or contradicted."""
    return _json(_dossiers())


def get_dossier(gene: str) -> str:
    """Return the full machine-readable dossier for a gene: scorecard, verdict, every factual claim with
    its source (PMID/DOI, dataset version or URL) and verified verbatim quote, curated clinical trials and
    screened patent families. Use list_dossiers to see which genes have one.

    Args:
        gene: HGNC symbol, alias or HGNC ID of a gene with a dossier (e.g. "MTOR").
    """
    return _json(_dossier(gene))


# ---------------------------------------------------------------- UI helpers

def ui_lookup(gene):
    if not (gene or "").strip():
        return "Type a gene symbol, for example **MTOR**, **FOXO3** or **KL**."
    g = _gene(gene)
    parts = [g["card_markdown"] or f"# {g['symbol']}"]
    d = g.get("dossier")
    if d:
        rows = "\n".join(f"| {label} | **{d.get('grade_' + key) or '—'}** |" for key, label in DIMENSIONS)
        entry = _db["index"].get(g["symbol"], {})
        name = entry.get("file") or f"{g['symbol']}_dossier_v0.1"
        parts.append(
            f"\n## Dossier v{d['dossier_version']} (evidence as of {d['evidence_as_of']})\n\n"
            f"**Verdict.** {d['verdict']} Confidence: {d['confidence']}.\n\n| Dimension | Grade |\n|---|---|\n{rows}\n\n"
            f"{d['n_claims']} sourced claims · {d['quotes_verified']} of {d['quotes_checked']} quotes verified · "
            f"{d['n_trials']} curated trials · [PDF]({RELEASE}/{name}.pdf) · [JSON]({RELEASE}/{name}.json) · "
            f"[Markdown]({RELEASE}/{name}.md)")
    else:
        parts.append(f"\n_No deep dossier yet._ [Request one]({GH}/issues/new?template=dossier-request.yml)")
    return "\n".join(parts)


def ui_search(tier, tractability, min_score, text, sort_by, limit):
    return pd.DataFrame(_search(tier, tractability, min_score, text, sort_by, limit), columns=COLUMNS)


def ui_dark(limit):
    return pd.DataFrame(_dark(limit))


def ui_dossiers():
    df = pd.DataFrame(_dossiers())
    keep = ["symbol"] + [f"grade_{k}" for k, _ in DIMENSIONS] + ["verdict", "confidence", "n_claims", "evidence_as_of"]
    df = df[keep].rename(columns={f"grade_{k}": label for k, label in DIMENSIONS})
    return df


def header_md():
    ok = _load()
    if not ok:
        return ("# Longevity Target Atlas\n\nThe data release is being published. This page fills in automatically "
                "once it is out; please check back shortly.")
    s = _db["summary"]
    return (
        "# Longevity Target Atlas\n\n"
        f"Every human protein-coding gene ({s['genes']:,}), scored the same way for its link to aging and its promise "
        f"as a drug target. Tier 1: **{s['tiers']['1']:,}** genes with direct mammalian, human-genetic or top-curated "
        f"evidence · Tier 2: **{s['tiers']['2']:,}** · Tier 3: **{s['tiers']['3']:,}** · "
        f"{len(_db['scores'])} deep dossier(s) with graded, fully sourced evidence.\n\n"
        f"[Code and releases]({GH}) · [Data tables](https://huggingface.co/datasets/{HF_OWNER}/longevity-target-atlas-data) · "
        f"[Dossiers](https://huggingface.co/datasets/{HF_OWNER}/longevity-target-atlas-dossiers) · "
        f"[Request a dossier]({GH}/issues/new?template=dossier-request.yml) · "
        f"[Commercial license]({GH}/issues/new?template=commercial-license.yml)\n\n"
        f"_Release data retrieved {s['retrieved']}. Not peer-reviewed; not medical advice._")


AGENTS_MD = f"""
## Use the atlas from an AI agent

This Space is an MCP server. Point any MCP client (Claude, Cursor, VS Code and others) at

```
{SPACE_HOST}/gradio_api/mcp/
```

(SSE transport: `{SPACE_HOST}/gradio_api/mcp/sse`). Tools:

| Tool | What it does |
|---|---|
| `get_gene` | One gene: tier, evidence score, constraint, expression, druggability, network proximity, card, dossier scorecard |
| `search_genes` | Filter and rank genes by tier, tractability, evidence score, text |
| `dark_aging_genome` | Understudied genes wired to aging genes in the protein network |
| `list_dossiers` | Deep dossiers with their six grades and verdicts |
| `get_dossier` | Full machine-readable dossier: every claim with its source and verified quote |

Without MCP, read the same files directly: `{RELEASE}/genes.parquet` (and `cards.parquet`,
`dark_genome_top100.csv`, `claims.parquet`, `scores.parquet`, dossier JSON and PDF), or the Hugging Face
datasets. Content is CC BY-NC 4.0: free for academic and non-profit use; companies need a
[commercial license]({GH}/issues/new?template=commercial-license.yml).
"""


with gr.Blocks(title="Longevity Target Atlas") as demo:
    head = gr.Markdown()
    with gr.Tab("Gene lookup"):
        with gr.Row():
            q = gr.Textbox(label="Gene", placeholder="MTOR, FOXO3, KL, HGNC:3942, FRAP1 …", scale=4)
            go = gr.Button("Look up", variant="primary", scale=1)
        gr.Examples([["MTOR"], ["FOXO3"], ["KL"], ["SIRT6"], ["IGF1R"]], inputs=q)
        card = gr.Markdown()
        go.click(ui_lookup, q, card, api_visibility="private")
        q.submit(ui_lookup, q, card, api_visibility="private")
    with gr.Tab("Search and rank"):
        with gr.Row():
            tier = gr.Dropdown(["1", "2", "3", "any"], value="1", label="Tier")
            tract = gr.Dropdown(["any"] + TRACTABILITY, value="any", label="Druggability")
            sort_by = gr.Dropdown(list(SORTS), value="aging_evidence_score", label="Sort by")
        with gr.Row():
            min_score = gr.Slider(0, 10, value=0, step=0.5, label="Minimum evidence score")
            text = gr.Textbox(label="Text in symbol, name or function", placeholder="e.g. sirtuin, insulin, autophagy")
            limit = gr.Slider(5, 200, value=50, step=5, label="Rows")
        run = gr.Button("Search", variant="primary")
        table = gr.Dataframe(interactive=False, wrap=True)
        run.click(ui_search, [tier, tract, min_score, text, sort_by, limit], table, api_visibility="private")
    with gr.Tab("Dark aging genome"):
        gr.Markdown("Genes with no curated aging evidence that sit among aging genes in the protein network "
                    "and have at most 25 aging papers: candidates almost nobody works on yet.")
        dark_n = gr.Slider(10, 100, value=100, step=10, label="Rows")
        dark_tbl = gr.Dataframe(interactive=False, wrap=True)
        dark_n.change(ui_dark, dark_n, dark_tbl, api_visibility="private")
    with gr.Tab("Dossiers"):
        dos_tbl = gr.Dataframe(interactive=False, wrap=True)
        gr.Markdown("A = strong and replicated · B = consistent but limited · C = suggestive, indirect or mixed · "
                    "D = absent or contradicted. Open a dossier from the **Gene lookup** tab.")
    with gr.Tab("For AI agents"):
        gr.Markdown(AGENTS_MD)

    demo.load(header_md, None, head, api_visibility="private")
    demo.load(ui_dark, dark_n, dark_tbl, api_visibility="private")
    demo.load(ui_dossiers, None, dos_tbl, api_visibility="private")
    demo.load(ui_search, [tier, tract, min_score, text, sort_by, limit], table, api_visibility="private")

    gr.api(get_gene, api_name="get_gene")
    gr.api(search_genes, api_name="search_genes")
    gr.api(dark_aging_genome, api_name="dark_aging_genome")
    gr.api(list_dossiers, api_name="list_dossiers")
    gr.api(get_dossier, api_name="get_dossier")

if __name__ == "__main__":
    demo.launch(mcp_server=True, theme=gr.themes.Soft(primary_hue="emerald", neutral_hue="slate"))
