"""Build the atlas backbone: one row per human protein-coding gene with computed evidence,
tiers, a network prior, and a short computed card.

Usage: python engine/build_backbone.py RAW_DIR OUT_DIR
Inputs come from engine/fetch_backbone_sources.py. Outputs: genes.parquet, genes.csv,
cards.parquet, dark_genome_candidates.csv, tier1.csv, summary.json.

Open Genes publishes no data licence, so its per-gene confidence level is used only as an
input to the evidence score and is not written to any output; outputs record only whether a
gene is listed in Open Genes (`opengenes_listed`).
"""
import csv, gzip, json, math, re, sys, time, pathlib, collections
import numpy as np
import pandas as pd
import requests
from scipy.stats import hypergeom

RAW, OUT = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)
RETRIEVED = time.strftime("%Y-%m-%d")

# ---------- 1. HGNC protein-coding genes ----------
hg = pd.read_csv(RAW / "hgnc_complete_set.txt", sep="\t", dtype=str, low_memory=False)
g = hg[(hg.locus_group == "protein-coding gene") & (hg.status == "Approved")].copy()
g = g[["hgnc_id", "symbol", "name", "location", "alias_symbol", "prev_symbol", "entrez_id",
       "ensembl_gene_id", "uniprot_ids", "omim_id", "mane_select", "gene_group"]].reset_index(drop=True)
g["hgnc_num"] = g.hgnc_id.str.replace("HGNC:", "", regex=False).astype(int)
sym2hgnc = dict(zip(g.symbol, g.hgnc_id))
alias2hgnc = {}
for _, r in g.iterrows():
    for col in ("prev_symbol", "alias_symbol"):
        if isinstance(r[col], str):
            for a in r[col].split("|"):
                alias2hgnc.setdefault(a.strip(), r.hgnc_id)

def resolve(sym):
    if not isinstance(sym, str):
        return None
    s = sym.strip()
    return sym2hgnc.get(s) or alias2hgnc.get(s)

ens2hgnc = {e: h for e, h in zip(g.ensembl_gene_id, g.hgnc_id) if isinstance(e, str)}
print("protein-coding genes:", len(g))

# ---------- 2. gnomAD v2.1.1 constraint ----------
gn = pd.read_csv(RAW / "gnomad_v2.1.1_lof_by_gene.txt.gz", sep="\t", compression="gzip",
                 usecols=["gene", "gene_id", "obs_lof", "exp_lof", "oe_lof", "oe_lof_upper", "pLI", "mis_z", "oe_mis"])
gn["hgnc_id"] = gn.gene_id.map(ens2hgnc).fillna(gn.gene.map(resolve))
gn = gn.dropna(subset=["hgnc_id"]).drop_duplicates("hgnc_id")
gn = gn.rename(columns={"oe_lof_upper": "loeuf", "pLI": "pli", "obs_lof": "lof_obs", "exp_lof": "lof_exp",
                        "oe_lof": "lof_oe", "mis_z": "missense_z", "oe_mis": "missense_oe"})
g = g.merge(gn[["hgnc_id", "lof_obs", "lof_exp", "lof_oe", "loeuf", "pli", "missense_z", "missense_oe"]], on="hgnc_id", how="left")

# ---------- 3. GTEx v8 median TPM ----------
gt = pd.read_csv(RAW / "gtex_v8_median_tpm.gct.gz", sep="\t", skiprows=2, compression="gzip")
gt["ens"] = gt.Name.str.split(".").str[0]
tissues = [c for c in gt.columns if c not in ("Name", "Description", "ens")]
gt["hgnc_id"] = gt.ens.map(ens2hgnc).fillna(gt.Description.map(resolve))
gt = gt.dropna(subset=["hgnc_id"]).drop_duplicates("hgnc_id")
M = gt[tissues].to_numpy(dtype=float)
L = np.log2(M + 1)
mx = L.max(axis=1, keepdims=True)
tau = np.where(mx[:, 0] > 0, (1 - L / np.where(mx == 0, 1, mx)).sum(axis=1) / (L.shape[1] - 1), np.nan)
expr = pd.DataFrame({
    "hgnc_id": gt.hgnc_id.values,
    "expr_max_tissue": np.array(tissues)[M.argmax(axis=1)],
    "expr_max_tpm": M.max(axis=1).round(2),
    "expr_median_tpm": np.median(M, axis=1).round(2),
    "expr_n_tissues_ge1": (M >= 1).sum(axis=1),
    "expr_tau": np.round(tau, 3),
})
g = g.merge(expr, on="hgnc_id", how="left")

# ---------- 4. UniProt Swiss-Prot human ----------
def clean_txt(t):
    t = re.sub(r"\{ECO:[^}]*\}", "", t)
    t = re.sub(r"\((?:PubMed|Ref\.)[^)]*\)", "", t)
    t = re.sub(r"\s+", " ", t).strip()
    return re.sub(r"\s+([.,;])", r"\1", t)

up_rows = []
with gzip.open(RAW / "uniprot_sprot_human.dat.gz", "rt", encoding="utf-8", errors="replace") as f:
    ent = {"cc": [], "hgnc": [], "pdb": 0}
    for line in f:
        tag = line[:2]
        if tag == "AC" and "acc" not in ent:
            ent["acc"] = line[5:].split(";")[0].strip()
        elif tag == "DR":
            if line.startswith("DR   HGNC;"):
                ent["hgnc"].append(line.split(";")[1].strip())
            elif line.startswith("DR   PDB;"):
                ent["pdb"] += 1
        elif tag == "CC":
            ent["cc"].append(line[5:].rstrip("\n"))
        elif tag == "SQ":
            m = re.search(r"SEQUENCE\s+(\d+) AA", line)
            ent["length"] = int(m.group(1)) if m else None
        elif tag == "//":
            blocks, cur = [], None
            for c in ent["cc"]:
                if c.startswith("-!- "):
                    cur = [c[4:]]
                    blocks.append(cur)
                elif cur is not None and c.startswith("    "):
                    cur.append(c.strip())
            func = " ".join(" ".join(b) for b in blocks if b[0].startswith("FUNCTION:")).replace("FUNCTION: ", "")
            dis = []
            for b in blocks:
                if b[0].startswith("DISEASE:"):
                    m = re.match(r"DISEASE:\s*(.+?)(?:\s*\[MIM:\d+\])", " ".join(b))
                    if m:
                        dis.append(re.sub(r"\s*\([A-Z0-9-]+\)$", "", m.group(1)).strip())
            for h in ent["hgnc"]:
                up_rows.append({"hgnc_id": h, "uniprot_acc": ent.get("acc"), "protein_length": ent.get("length"),
                                "pdb_structures": ent["pdb"], "function": clean_txt(func) if func else None,
                                "diseases": "; ".join(dict.fromkeys(dis)) if dis else None})
            ent = {"cc": [], "hgnc": [], "pdb": 0}
up = pd.DataFrame(up_rows).drop_duplicates("hgnc_id")
g = g.merge(up, on="hgnc_id", how="left")
print("uniprot matched:", g.uniprot_acc.notna().sum())

# ---------- 5. Aging databases ----------
gh = pd.read_csv(RAW / "genage_human" / "genage_human.csv", dtype=str)
gh["hgnc_id"] = gh.symbol.map(resolve)
genage = gh.dropna(subset=["hgnc_id"]).groupby("hgnc_id")["why"].first().to_dict()

lm = list(csv.DictReader(open(RAW / "longevitymap" / "longevity.csv", encoding="utf-8", errors="replace")))
lm_sig, lm_ns = collections.Counter(), collections.Counter()
for r in lm:
    genes = {resolve(x) for x in (r.get("Gene(s)") or "").split(",")} - {None}
    for h in genes:
        (lm_sig if r.get("Association") == "significant" else lm_ns)[h] += 1

ca = list(csv.DictReader(open(RAW / "cellage" / "cellage3.tsv", encoding="utf-8", errors="replace"), delimiter="\t"))
cellage = collections.defaultdict(set)
for r in ca:
    h = resolve(r["Gene symbol"])
    if h:
        cellage[h].add(r["Senescence Effect"])

og = json.load(open(RAW / "opengenes_genes.json"))
ogconf = {}
for x in og:
    h = (ens2hgnc.get(x.get("ensembl") or "") or resolve(x.get("symbol")))
    if h:
        ogconf[h] = (x.get("confidenceLevel") or {}).get("name")

g["genage_human_why"] = g.hgnc_id.map(genage)
g["opengenes_confidence"] = g.hgnc_id.map(ogconf)
g["longevitymap_significant"] = g.hgnc_id.map(lm_sig).fillna(0).astype(int)
g["longevitymap_nonsignificant"] = g.hgnc_id.map(lm_ns).fillna(0).astype(int)
g["cellage_effect"] = g.hgnc_id.map(lambda h: "/".join(sorted(cellage[h])) if h in cellage else None)

TIER1_MIN = 3.5  # calibrated so Tier 1 holds genes with direct mammalian, human-genetic or top-curated evidence
OGW = {"highest": 4, "high": 3, "moderate": 2, "low": 1, "lowest": 0.5}
def score(r):
    s = 0.0
    why = set(r.genage_human_why.split(",")) if isinstance(r.genage_human_why, str) else set()
    if isinstance(r.genage_human_why, str):
        s += 0.5 + 3 * bool(why & {"human", "human_link"}) + 2 * ("mammal" in why) + 1 * ("model" in why) \
            + 0.5 * ("cell" in why) + 0.5 * bool(why & {"functional", "upstream", "downstream"})
    s += OGW.get(r.opengenes_confidence, 0)
    s += 1.0 * (r.longevitymap_significant > 0)
    s += 0.5 * isinstance(r.cellage_effect, str)
    return round(s, 2)
g["aging_evidence_score"] = g.apply(score, axis=1)
g["tier"] = np.where(g.aging_evidence_score >= TIER1_MIN, 1, np.where(g.aging_evidence_score > 0, 2, 3))

# ---------- 6. STRING network prior ----------
info = pd.read_csv(RAW / "string_info.txt.gz", sep="\t", compression="gzip")
info.columns = [c.lstrip("#") for c in info.columns]
pid2h = {p: resolve(n) for p, n in zip(info.string_protein_id, info.preferred_name)}
adj = collections.defaultdict(set)
with gzip.open(RAW / "string_links.txt.gz", "rt") as f:
    next(f)
    for line in f:
        a, b, sc = line.split()
        if int(sc) >= 700:
            ha, hb = pid2h.get(a), pid2h.get(b)
            if ha and hb and ha != hb:
                adj[ha].add(hb)
N = len(adj)
seed = set(g.loc[g.tier == 1, "hgnc_id"]) & set(adj)
K = len(seed)
deg, nseed, pval, enr, top_nb = {}, {}, {}, {}, {}
for h, nb in adj.items():
    k = len(nb)
    s_nb = nb & seed
    m = len(s_nb) - (0)  # neighbours that are Tier-1 seeds
    K_eff = K - (1 if h in seed else 0)
    deg[h], nseed[h] = k, m
    pval[h] = hypergeom.sf(m - 1, N - 1, K_eff, k) if m > 0 else 1.0
    enr[h] = (m / k) / (K_eff / (N - 1)) if k else 0.0
    top_nb[h] = ",".join(sorted(g.set_index("hgnc_id").loc[list(s_nb), "symbol"])[:8]) if s_nb else ""
g["net_degree_hc"] = g.hgnc_id.map(deg).fillna(0).astype(int)
g["net_tier1_neighbors"] = g.hgnc_id.map(nseed).fillna(0).astype(int)
g["net_enrichment"] = g.hgnc_id.map(enr).fillna(0).round(2)
g["net_p"] = g.hgnc_id.map(pval).fillna(1.0)
g["net_prior"] = (-np.log10(g.net_p.clip(lower=1e-300))).round(2)
g["net_tier1_examples"] = g.hgnc_id.map(top_nb).fillna("")
print(f"STRING (score>=700): {N} genes, seeds {K}")

# ---------- 7. Open Targets tractability ----------
ot_cache = RAW / "opentargets_tractability.json"
if ot_cache.exists():
    ot = json.loads(ot_cache.read_text())
else:
    ot, ids = {}, [e for e in g.ensembl_gene_id.dropna().unique()]
    q = "query t($ids:[String!]!){ targets(ensemblIds:$ids){ id tractability{label modality value} } }"
    for i in range(0, len(ids), 200):
        for attempt in range(5):
            try:
                r = requests.post("https://api.platform.opentargets.org/api/v4/graphql",
                                  json={"query": q, "variables": {"ids": ids[i:i + 200]}}, timeout=120)
                r.raise_for_status()
                for t in r.json()["data"]["targets"]:
                    ot[t["id"]] = [x for x in (t["tractability"] or []) if x["value"]]
                break
            except Exception as e:  # noqa: BLE001
                time.sleep(10 * (attempt + 1))
    ot_cache.write_text(json.dumps(ot))

def bucket(e):
    labs = {(x["modality"], x["label"]) for x in ot.get(e, [])}
    if any(l == "Approved Drug" for _, l in labs):
        return "approved drug"
    if any(l in ("Advanced Clinical", "Phase 1 Clinical") for _, l in labs):
        return "clinical"
    if ("SM", "High-Quality Ligand") in labs or ("SM", "High-Quality Pocket") in labs or ("SM", "Structure with Ligand") in labs:
        return "small-molecule ligandable"
    if any(m == "AB" for m, _ in labs):
        return "antibody-accessible"
    if any(m == "SM" for m, _ in labs):
        return "druggable family"
    return "no tractability evidence" if e in ot else None
g["tractability"] = g.ensembl_gene_id.map(bucket)

# ---------- 8. Computed cards ----------
def first_sentences(t, n=2):
    if not isinstance(t, str):
        return None
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z])", t)
    return " ".join(parts[:n])

def loeuf_read(x):
    if pd.isna(x):
        return "not available"
    if x < 0.35:
        return f"LOEUF {x:.2f}: strongly intolerant of loss of function"
    if x < 0.6:
        return f"LOEUF {x:.2f}: moderately intolerant"
    return f"LOEUF {x:.2f}: tolerant of loss of function"

def card(r):
    ev = []
    if isinstance(r.genage_human_why, str):
        ev.append(f"GenAge human (evidence: {r.genage_human_why.replace(',', ', ')})")
    if isinstance(r.opengenes_confidence, str):
        ev.append("listed in Open Genes")
    if r.longevitymap_significant:
        ev.append(f"LongevityMap: {r.longevitymap_significant} significant association(s)")
    if isinstance(r.cellage_effect, str):
        ev.append(f"CellAge: senescence {r.cellage_effect.lower()}")
    ev_txt = "; ".join(ev) if ev else "none in GenAge, Open Genes, LongevityMap or CellAge"
    net = (f"{r.net_degree_hc} high-confidence STRING partners; {r.net_tier1_neighbors} are Tier-1 aging genes "
           f"(enrichment {r.net_enrichment}x, -log10 p = {r.net_prior})"
           + (f"; e.g. {r.net_tier1_examples.replace(',', ', ')}" if r.net_tier1_examples else "")) if r.net_degree_hc else "not in the STRING high-confidence network"
    exp = (f"highest in {r.expr_max_tissue.replace('_', ' ')} ({r.expr_max_tpm} TPM); median {r.expr_median_tpm} TPM; "
           f"expressed (>=1 TPM) in {int(r.expr_n_tissues_ge1)}/54 tissues; specificity tau {r.expr_tau}") if isinstance(r.expr_max_tissue, str) else "not in GTEx v8"
    lines = [
        f"# {r.symbol} — {r['name']}",
        f"{r.hgnc_id} · Ensembl {r.ensembl_gene_id} · UniProt {r.uniprot_acc or '—'} · {r.location} · Tier {r.tier} computed card",
        f"**Function (UniProt).** {first_sentences(r.function) or 'No curated function in Swiss-Prot.'}",
        f"**Aging evidence.** {ev_txt}. Evidence score {r.aging_evidence_score}.",
        f"**Network prior.** {net}.",
        f"**Constraint (gnomAD v2.1.1).** {loeuf_read(r.loeuf)}" + (f"; pLI {r.pli:.2f}" if pd.notna(r.pli) else "") + ".",
        f"**Expression (GTEx v8).** {exp}.",
        f"**Tractability (Open Targets).** {r.tractability or 'not available'}.",
    ]
    if isinstance(r.diseases, str):
        lines.append(f"**Disease links (UniProt).** {r.diseases}.")
    lines.append(f"_Sources: HGNC, UniProt, gnomAD v2.1.1, GTEx v8, STRING v12, HAGR, Open Genes, Open Targets; retrieved {RETRIEVED}._")
    return "\n\n".join(lines)  # one paragraph per field when rendered as Markdown

g["card_md"] = g.apply(card, axis=1)

# ---------- 9. Outputs ----------
g = g.sort_values(["tier", "aging_evidence_score", "net_prior"], ascending=[True, False, False]).reset_index(drop=True)
g["opengenes_listed"] = g.opengenes_confidence.notna()
g = g.drop(columns=["opengenes_confidence"])  # no data licence published by Open Genes: not redistributed
g.drop(columns=["card_md"]).to_parquet(OUT / "genes.parquet", index=False)
keep = ["hgnc_id", "symbol", "name", "tier", "aging_evidence_score", "genage_human_why", "opengenes_listed",
        "longevitymap_significant", "cellage_effect", "net_degree_hc", "net_tier1_neighbors", "net_enrichment", "net_prior",
        "loeuf", "pli", "expr_max_tissue", "expr_max_tpm", "tractability", "ensembl_gene_id", "uniprot_acc"]
g[keep].to_csv(OUT / "genes.csv", index=False)
g[["hgnc_id", "symbol", "tier", "card_md"]].to_parquet(OUT / "cards.parquet", index=False)
g[g.tier == 1][keep].to_csv(OUT / "tier1.csv", index=False)
dark = g[(g.tier == 3) & (g.net_degree_hc >= 10) & (g.net_enrichment >= 3)].sort_values("net_prior", ascending=False)
dark.head(500)[keep + ["net_tier1_examples"]].to_csv(OUT / "dark_genome_candidates.csv", index=False)
summary = {
    "retrieved": RETRIEVED, "genes": int(len(g)), "tiers": {int(k): int(v) for k, v in g.tier.value_counts().sort_index().items()},
    "with_uniprot": int(g.uniprot_acc.notna().sum()), "with_gnomad": int(g.loeuf.notna().sum()),
    "with_gtex": int(g.expr_max_tissue.notna().sum()), "in_string_hc": int((g.net_degree_hc > 0).sum()),
    "with_tractability": int(g.tractability.notna().sum()),
    "tractability_counts": {k: int(v) for k, v in g.tractability.value_counts().items()},
    "dark_candidates_p_lt_1e-6": int(((g.tier == 3) & (g.net_p < 1e-6) & (g.net_degree_hc >= 10)).sum()),
    "string_genes": N, "tier1_seeds_in_network": K,
}
(OUT / "summary.json").write_text(json.dumps(summary, indent=1))
print(json.dumps(summary, indent=1))
