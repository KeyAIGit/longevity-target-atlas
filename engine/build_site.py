"""Build the static atlas website (GitHub Pages) from a folder of release assets.

Usage: python engine/build_site.py RELEASE_DIR OUT_DIR
The site is site/index.html plus compact JSON: the gene index, cards sharded by HGNC block,
the dark aging genome and the dossier scorecards. Dossier files stay on the GitHub release.
"""
import json, pathlib, shutil, sys
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC, OUT = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
if OUT.exists():
    shutil.rmtree(OUT)
(OUT / "data" / "cards").mkdir(parents=True)


def clean(v):
    if v is None:
        return None
    if isinstance(v, float) and v != v:
        return None
    return v.item() if hasattr(v, "item") else v


g = pd.read_parquet(SRC / "genes.parquet")
aliases = (g.alias_symbol.fillna("") + "|" + g.prev_symbol.fillna("")).str.strip("|")
cols = ["hgnc_id", "symbol", "name", "tier", "aging_evidence_score", "net_tier1_neighbors", "net_prior", "loeuf",
        "expr_max_tissue", "tractability"]
rows = [[clean(v) for v in r] + [a] for r, a in zip(g[cols].itertuples(index=False), aliases)]
(OUT / "data" / "genes.json").write_text(json.dumps({"cols": cols + ["aliases"], "rows": rows}, separators=(",", ":")))

cards = pd.read_parquet(SRC / "cards.parquet")
cards["block"] = cards.hgnc_id.str.split(":").str[1].astype(int) // 100
for block, part in cards.groupby("block"):
    (OUT / "data" / "cards" / f"{block:03d}.json").write_text(
        json.dumps(dict(zip(part.hgnc_id, part.card_md)), separators=(",", ":"), ensure_ascii=False))

dark = pd.read_csv(SRC / "dark_genome_top100.csv")
dcols = ["symbol", "name", "net_tier1_neighbors", "net_prior", "papers_aging", "papers_total", "tractability", "hgnc_id"]
(OUT / "data" / "dark.json").write_text(json.dumps([{k: clean(v) for k, v in r.items()} for r in dark[dcols].to_dict("records")]))

scores = pd.read_parquet(SRC / "scores.parquet")
index = json.loads((SRC / "dossier_index.json").read_text())
dossiers = []
for r in scores.to_dict("records"):
    r = {k: clean(v) for k, v in r.items()}
    r["file"] = index.get(r["symbol"], {}).get("file")
    dossiers.append(r)
(OUT / "data" / "dossiers.json").write_text(json.dumps(dossiers))
shutil.copy(SRC / "summary.json", OUT / "data" / "summary.json")
shutil.copy(ROOT / "site" / "index.html", OUT / "index.html")
(OUT / ".nojekyll").write_text("")
print(f"site: {len(rows)} genes, {cards.block.nunique()} card shards, {len(dark)} dark genes, {len(dossiers)} dossiers")
