"""Longevity Target Atlas as an MCP server for AI agents (stdio).

Run:  uvx --from git+https://github.com/KeyAIGit/longevity-target-atlas longevity-atlas-mcp
Data: the latest GitHub release of KeyAIGit/longevity-target-atlas, downloaded on first use and
cached in memory. Set ATLAS_DATA_DIR to a folder of release assets to work offline.
"""
import io
import json
import math
import os
import pathlib
import threading
import time

import pandas as pd
import requests
from mcp.server.fastmcp import FastMCP

GH = "https://github.com/KeyAIGit/longevity-target-atlas"
RELEASE = os.environ.get("ATLAS_RELEASE_URL", f"{GH}/releases/latest/download")
LOCAL = os.environ.get("ATLAS_DATA_DIR")
REFRESH_S = 24 * 3600
SORTS = {"aging_evidence_score": False, "net_prior": False, "net_tier1_neighbors": False, "loeuf": True,
         "expr_max_tpm": False}
COLUMNS = ["symbol", "name", "tier", "aging_evidence_score", "net_tier1_neighbors", "net_prior", "loeuf",
           "expr_max_tissue", "tractability", "hgnc_id"]
GENE_FIELDS = ["hgnc_id", "symbol", "name", "location", "tier", "aging_evidence_score", "genage_human_why",
               "opengenes_listed", "longevitymap_significant", "cellage_effect", "loeuf", "pli", "missense_z",
               "expr_max_tissue", "expr_max_tpm", "expr_median_tpm", "expr_n_tissues_ge1", "expr_tau",
               "net_degree_hc", "net_tier1_neighbors", "net_enrichment", "net_prior", "net_tier1_examples",
               "tractability", "ensembl_gene_id", "uniprot_acc", "function", "diseases"]

mcp = FastMCP("longevity-target-atlas")
_lock = threading.Lock()
_db = {"loaded_at": 0.0}


def _get(name):
    if LOCAL:
        return (pathlib.Path(LOCAL) / name).read_bytes()
    r = requests.get(f"{RELEASE}/{name}", timeout=180)
    r.raise_for_status()
    return r.content


def _load():
    with _lock:
        if _db.get("genes") is not None and time.time() - _db["loaded_at"] < REFRESH_S:
            return
        genes = pd.read_parquet(io.BytesIO(_get("genes.parquet")))
        cards = pd.read_parquet(io.BytesIO(_get("cards.parquet")))
        lookup = {}
        for r in genes.itertuples():
            for col in ("prev_symbol", "alias_symbol"):
                for a in str(getattr(r, col) or "").split("|"):
                    if a and a != "None":
                        lookup.setdefault(a.strip().upper(), r.hgnc_id)
        for r in genes.itertuples():  # approved symbols and IDs win over aliases
            for k in (r.symbol, r.hgnc_id, r.hgnc_id.split(":")[1], r.ensembl_gene_id, r.uniprot_acc):
                if isinstance(k, str) and k:
                    lookup[k.upper()] = r.hgnc_id
        _db.update(genes=genes.set_index("hgnc_id", drop=False), cards=dict(zip(cards.hgnc_id, cards.card_md)),
                   dark=pd.read_csv(io.BytesIO(_get("dark_genome_top100.csv"))),
                   scores=pd.read_parquet(io.BytesIO(_get("scores.parquet"))),
                   index=json.loads(_get("dossier_index.json")), lookup=lookup, dossiers={},
                   loaded_at=time.time())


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
    _load()
    key = (gene or "").strip().upper()
    if key.startswith("HGNC_"):
        key = "HGNC:" + key[5:]
    h = _db["lookup"].get(key)
    if not h:
        raise ValueError(f"No human protein-coding gene matches '{gene}'. Use an HGNC symbol (MTOR), an alias "
                         "(FRAP1), an HGNC ID (HGNC:3942), an Ensembl gene ID or a UniProt accession.")
    return h


@mcp.tool()
def get_gene(gene: str) -> dict:
    """Look up one human protein-coding gene in the Longevity Target Atlas.

    Returns its tier (1 = strongest curated aging evidence, 3 = none yet), aging evidence score,
    loss-of-function constraint (gnomAD LOEUF, pLI), peak tissue expression (GTEx v8), druggability
    (Open Targets tractability), network proximity to established aging genes (STRING v12), UniProt
    function, a short computed card in Markdown, and the dossier scorecard if a deep dossier exists.

    Args:
        gene: HGNC symbol (e.g. "MTOR"), previous symbol or alias (e.g. "FRAP1"), HGNC ID ("HGNC:3942"),
            Ensembl gene ID or UniProt accession.
    """
    h = _resolve(gene)
    r = _db["genes"].loc[h]
    out = {k: _clean(r.get(k)) for k in GENE_FIELDS}
    out["card_markdown"] = _db["cards"].get(h)
    sc = _db["scores"][_db["scores"].hgnc_id == h]
    out["dossier"] = _records(sc)[0] if len(sc) else None
    out["source_release"] = RELEASE
    return out


@mcp.tool()
def search_genes(tier: int | str = "1", tractability: str = "any", min_evidence_score: float = 0.0,
                 name_contains: str = "", sort_by: str = "aging_evidence_score", limit: int = 25) -> list:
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
    _load()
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


@mcp.tool()
def dark_aging_genome(limit: int = 25) -> list:
    """List the 'dark aging genome': genes with no curated aging evidence that sit among aging genes in
    the protein network (at least 3 Tier-1 partners in STRING v12) yet have at most 25 aging papers in
    Europe PMC, ranked by network prior (-log10 p of the enrichment). Candidates few groups study.

    Args:
        limit: number of genes to return (1 to 100).
    """
    _load()
    cols = ["symbol", "name", "net_tier1_neighbors", "net_prior", "papers_aging", "papers_total", "loeuf",
            "expr_max_tissue", "tractability", "net_tier1_examples", "hgnc_id"]
    return _records(_db["dark"][cols].head(max(1, min(int(limit), 100))))


@mcp.tool()
def list_dossiers() -> list:
    """List the deep gene dossiers with their six A-D grades, verdict and confidence.
    A = strong and replicated, B = consistent but limited, C = suggestive or mixed, D = absent or contradicted."""
    _load()
    return _records(_db["scores"])


@mcp.tool()
def get_dossier(gene: str) -> dict:
    """Return the full machine-readable dossier for a gene: scorecard, verdict, every factual claim with
    its source (PMID/DOI, dataset version or URL) and verified verbatim quote, curated clinical trials and
    screened patent families. Use list_dossiers to see which genes have one.

    Args:
        gene: HGNC symbol, alias or HGNC ID of a gene with a dossier (e.g. "MTOR").
    """
    h = _resolve(gene)
    symbol = _db["genes"].loc[h, "symbol"]
    entry = _db["index"].get(symbol)
    if not entry:
        raise ValueError(f"{symbol} has no deep dossier yet; get_gene returns its computed card. "
                         f"Request one: {GH}/issues/new?template=dossier-request.yml")
    if symbol not in _db["dossiers"]:
        _db["dossiers"][symbol] = json.loads(_get(f"{entry['file']}.json"))
    return _db["dossiers"][symbol]


def main():
    mcp.run()


if __name__ == "__main__":
    main()
