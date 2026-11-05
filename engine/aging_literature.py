"""Add literature-attention counts (Europe PMC) to network candidates and rank the 'dark aging genome':
genes strongly linked to Tier-1 aging genes in STRING but rarely studied in aging.

Usage: python engine/aging_literature.py OUT_DIR [N_CANDIDATES]
Reads OUT_DIR/genes.parquet; writes OUT_DIR/literature_counts.parquet and OUT_DIR/dark_genome_candidates.csv.
"""
import sys, time, json, math, pathlib
from concurrent.futures import ThreadPoolExecutor
import pandas as pd
import requests

OUT = pathlib.Path(sys.argv[1])
NCAND = int(sys.argv[2]) if len(sys.argv) > 2 else 800
g = pd.read_parquet(OUT / "genes.parquet")
AGING = '(aging OR ageing OR longevity OR lifespan OR "life span" OR senescence)'
S = requests.Session()
S.headers["User-Agent"] = "longevity-target-atlas/0.1 (research)"

def hits(q):
    for attempt in range(5):
        try:
            r = S.get("https://www.ebi.ac.uk/europepmc/webservices/rest/search",
                      params={"query": q, "format": "json", "pageSize": 1, "resultType": "idlist"}, timeout=60)
            r.raise_for_status()
            return int(r.json().get("hitCount", 0))
        except Exception:  # noqa: BLE001
            time.sleep(3 * (attempt + 1))
    return None

def gene_query(r):
    name = r["name"].replace('"', "")
    return f'(TITLE_ABS:"{r.symbol}" OR TITLE_ABS:"{name}")'

cand = g[(g.tier == 3) & (g.net_degree_hc >= 5) & (g.net_tier1_neighbors >= 3)].sort_values("net_prior", ascending=False).head(NCAND)
cache_p = OUT / "literature_counts.parquet"
cache = pd.read_parquet(cache_p) if cache_p.exists() else pd.DataFrame(columns=["hgnc_id", "papers_total", "papers_aging"])
todo = cand[~cand.hgnc_id.isin(cache.hgnc_id)]

def work(r):
    q = gene_query(r)
    return {"hgnc_id": r.hgnc_id, "papers_total": hits(q), "papers_aging": hits(f"{q} AND {AGING}")}

rows = []
with ThreadPoolExecutor(max_workers=6) as ex:
    for i, res in enumerate(ex.map(work, [r for _, r in todo.iterrows()])):
        rows.append(res)
        if (i + 1) % 100 == 0:
            print("counted", i + 1, "of", len(todo), flush=True)
lit = pd.concat([cache, pd.DataFrame(rows)], ignore_index=True).drop_duplicates("hgnc_id", keep="last")
lit.to_parquet(cache_p, index=False)

d = cand.merge(lit, on="hgnc_id", how="left")
# dark score: network evidence discounted by existing aging literature
d["dark_score"] = (d.net_prior / (1 + d.papers_aging.fillna(0).map(lambda x: math.log10(1 + x)))).round(2)
d["understudied_in_aging"] = d.papers_aging.fillna(0) <= 25
cols = ["hgnc_id", "symbol", "name", "net_degree_hc", "net_tier1_neighbors", "net_enrichment", "net_prior", "papers_total",
        "papers_aging", "dark_score", "understudied_in_aging", "loeuf", "expr_max_tissue", "tractability", "net_tier1_examples"]
d.sort_values("dark_score", ascending=False)[cols].to_csv(OUT / "dark_genome_candidates.csv", index=False)
print(d.sort_values("dark_score", ascending=False)[["symbol", "net_prior", "papers_aging", "papers_total", "dark_score"]].head(20).to_string(index=False))
print("understudied (<=25 aging papers) among candidates:", int(d.understudied_in_aging.sum()), "of", len(d))
