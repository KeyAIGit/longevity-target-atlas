"""Assemble a release from the backbone build and the gene dossiers.

Usage: python engine/build_release.py [--backbone build/backbone] [--out dist] [--tag v0.1.0]

Writes
  dist/assets/        flat files attached to the GitHub release (the canonical download)
  dist/hf-data/       mirror for the Hugging Face dataset <owner>/longevity-target-atlas-data
  dist/hf-dossiers/   mirror for the Hugging Face dataset <owner>/longevity-target-atlas-dossiers
  dist/RELEASE_NOTES.md
and refreshes the small tables kept in the repository (data/backbone/).
"""
import argparse, datetime, hashlib, json, pathlib, re, shutil
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parent.parent
GH = "https://github.com/KeyAIGit/longevity-target-atlas"
HF_OWNER = "Bekzod25"
DIMENSIONS = ["model_organism_lifespan", "human_genetics", "human_interventional", "druggability",
              "safety_at_gero_doses", "commercial"]
DIM_LABELS = {"model_organism_lifespan": "Lifespan (model organisms)", "human_genetics": "Human genetics",
              "human_interventional": "Human interventional", "druggability": "Druggability",
              "safety_at_gero_doses": "Safety at aging doses", "commercial": "Commercial"}


def shard(hgnc_id):
    n = int(hgnc_id.split(":")[1])
    return f"by-hgnc/{n // 100:03d}/HGNC_{n}/"


def slug(t):
    return re.sub(r"[^a-z0-9]+", "-", (t or "").lower()).strip("-")[:80]


def source_key(s):
    if s.get("type") == "article":
        return s.get("key") or (f"pmid-{s['pmid']}" if s.get("pmid") else slug(s.get("doi")))
    return slug(s.get("name") or s.get("url"))


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fill(template, values):
    out = template
    for k, v in values.items():
        out = out.replace("{{" + k + "}}", str(v))
    left = re.findall(r"\{\{[A-Z0-9_]+\}\}", out)
    assert not left, f"unfilled placeholders: {left}"
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--backbone", default="build/backbone")
    ap.add_argument("--out", default="dist")
    ap.add_argument("--tag", default="v0.1.0")
    a = ap.parse_args()
    bb, out = ROOT / a.backbone, ROOT / a.out
    if out.exists():
        shutil.rmtree(out)
    assets, hfd, hfo = out / "assets", out / "hf-data", out / "hf-dossiers"
    for p in (assets, hfd / "backbone", hfd / "evidence", hfo):
        p.mkdir(parents=True)
    summary = json.loads((bb / "summary.json").read_text())

    # ---------- backbone ----------
    genes = pd.read_parquet(bb / "genes.parquet")
    assert "opengenes_confidence" not in genes.columns, "Open Genes confidence must not be redistributed"
    tier1 = pd.read_csv(bb / "tier1.csv")
    cand = pd.read_csv(bb / "dark_genome_candidates.csv")
    assert "papers_aging" in cand.columns, "run engine/aging_literature.py before the release"
    dark = cand[cand.understudied_in_aging].sort_values("net_prior", ascending=False).head(100)
    for name, src in (("genes.parquet", bb / "genes.parquet"), ("cards.parquet", bb / "cards.parquet"),
                      ("tier1.csv", bb / "tier1.csv"), ("summary.json", bb / "summary.json")):
        shutil.copy(src, assets / name)
        shutil.copy(src, hfd / "backbone" / name)
    dark.to_csv(assets / "dark_genome_top100.csv", index=False)
    dark.to_csv(hfd / "backbone" / "dark_genome_top100.csv", index=False)
    small = ROOT / "data" / "backbone"
    small.mkdir(parents=True, exist_ok=True)
    for name in ("tier1.csv", "summary.json", "dark_genome_top100.csv"):
        shutil.copy(assets / name, small / name)

    # ---------- dossiers ----------
    dossiers = sorted(ROOT.glob("genes/*/build/*_dossier_v*.json"))
    claims, sources, trials, patents, scores, index = [], {}, [], [], [], []
    for jp in dossiers:
        d = json.loads(jp.read_text())
        g, sc = d["gene"], d["scorecard"]
        sym, hg = g["symbol"], g["hgnc"]
        stem = jp.stem  # e.g. MTOR_dossier_v0.1
        pdf = jp.with_suffix(".pdf")
        assert pdf.exists(), f"missing {pdf}: run the gene pack's build_pdf.py"
        md = jp.with_suffix(".md")
        assert md.exists(), f"missing {md}: run engine/render_dossier_md.py"
        folder = hfo / shard(hg)
        folder.mkdir(parents=True)
        for ext, f in ((".json", jp), (".pdf", pdf), (".md", md)):
            shutil.copy(f, assets / f"{stem}{ext}")
            shutil.copy(f, folder / f"dossier{ext}")
        n_q = sum(1 for c in d["claims"] if c.get("quote"))
        n_qv = sum(1 for c in d["claims"] if c.get("quote_verified") is True)
        assert n_q == n_qv, f"{sym}: {n_q - n_qv} quotes not verified"
        for c in d["claims"]:
            s = c["source"]
            k = source_key(s)
            sources.setdefault(k, {"source_key": k, "type": s.get("type"), "citation": s.get("citation") or s.get("name"),
                                   "title": s.get("title"), "pmid": s.get("pmid"), "doi": s.get("doi"), "url": s.get("url"),
                                   "version": s.get("version"), "accessed": s.get("accessed"), "date": s.get("date"),
                                   "curated_by": s.get("curated_by")})
            claims.append({
                "claim_id": c["id"], "symbol": sym, "hgnc_id": hg, "dossier_version": d["version"], "section": c["section"],
                "statement": c["statement"], "source_key": k, "quote": c.get("quote"), "quote_verified": c.get("quote_verified"),
                "quote_location": c.get("quote_location"), "species": c.get("species"), "intervention": c.get("intervention"),
                "direction": c.get("direction"), "evidence_grade": c.get("grade"), "status": c.get("status"), "nct": c.get("nct"),
                "note": c.get("note"),
                "effect_json": json.dumps(c["effect"], ensure_ascii=False) if c.get("effect") else None,
                "metric_json": json.dumps(c["metric"], ensure_ascii=False) if c.get("metric") else None,
            })
        for t in d.get("trials", []):
            trials.append({"symbol": sym, "hgnc_id": hg, "nct": t["nct"], "title": t["title"], "status": t["status"],
                           "status_note": t.get("status_note"), "phase": t.get("phase"), "start": t.get("start"),
                           "sponsor": t.get("sponsor"), "enrollment": t.get("n"), "primary_outcome": t.get("primary"),
                           "interventions": "; ".join(dict.fromkeys(t.get("interventions") or [])),
                           "results_posted": t.get("results")})
        for p in d.get("patent_families_screened", []):
            patents.append({"symbol": sym, "hgnc_id": hg, **p})
        row = {"symbol": sym, "hgnc_id": hg, "dossier_version": d["version"], "evidence_as_of": d["generated"]}
        for k in DIMENSIONS:
            row[f"grade_{k}"] = (sc.get(k) or {}).get("grade")
        row["safety_note"] = (sc.get("safety_at_gero_doses") or {}).get("note")
        row.update({"verdict": sc["verdict"], "confidence": sc["confidence"], "n_claims": len(d["claims"]),
                    "quotes_checked": n_q, "quotes_verified": n_qv, "n_trials": len(d.get("trials", []))})
        scores.append(row)
        index.append({"symbol": sym, "hgnc_id": hg, "name": g.get("name"), "path": shard(hg), "file": stem,
                      "dossier_version": d["version"],
                      "evidence_as_of": d["generated"],
                      "json_url": f"https://huggingface.co/datasets/{HF_OWNER}/longevity-target-atlas-dossiers/resolve/main/{shard(hg)}dossier.json",
                      "pdf_url": f"https://huggingface.co/datasets/{HF_OWNER}/longevity-target-atlas-dossiers/resolve/main/{shard(hg)}dossier.pdf",
                      "release_json_url": f"{GH}/releases/download/{a.tag}/{stem}.json",
                      "release_pdf_url": f"{GH}/releases/download/{a.tag}/{stem}.pdf"})

    cl = pd.DataFrame(claims)
    tables = {
        "claims": cl,
        "sources": pd.DataFrame(sorted(sources.values(), key=lambda s: s["source_key"])),
        "experiments": cl[cl.species.notna()][["claim_id", "symbol", "hgnc_id", "species", "intervention", "direction",
                                                 "evidence_grade", "effect_json", "statement", "source_key"]],
        "trials": pd.DataFrame(trials),
        "patents": pd.DataFrame(patents),
        "scores": pd.DataFrame(scores),
    }
    for name, df in tables.items():
        df.to_parquet(assets / f"{name}.parquet", index=False)
        df.to_parquet(hfd / "evidence" / f"{name}.parquet", index=False)
    idx = pd.DataFrame(index)
    idx.to_parquet(hfo / "index.parquet", index=False)
    idx.to_parquet(assets / "dossier_index.parquet", index=False)
    idx_json = {r.symbol: {"hgnc": r.hgnc_id, "path": r.path, "version": r.dossier_version, "file": r.file}
                for r in idx.itertuples()}
    (hfo / "index.json").write_text(json.dumps(idx_json, indent=1))
    (assets / "dossier_index.json").write_text(json.dumps(idx_json, indent=1))

    # ---------- licences ----------
    for dst in (hfd, hfo):
        shutil.copy(ROOT / "LICENSES" / "CC-BY-NC-4.0.txt", dst / "LICENSE")
        shutil.copy(ROOT / "LICENSING.md", dst / "LICENSING.md")
        shutil.copy(ROOT / "CITATION.cff", dst / "CITATION.cff")

    # ---------- cards and notes ----------
    sc = pd.DataFrame(scores)
    dossier_rows = "\n".join(
        f"| [{r.symbol}]({r.hgnc_id and 'https://www.genenames.org/data/gene-symbol-report/#!/hgnc_id/' + r.hgnc_id}) | "
        + " | ".join(str(getattr(r, f'grade_{k}')) for k in DIMENSIONS) + f" | {r.verdict} |"
        for r in sc.itertuples())
    dark_top = "\n".join(f"| {r.symbol} | {r['name']} | {r.net_tier1_neighbors} | {r.net_prior} | {int(r.papers_aging)} |"
                         for _, r in dark.head(10).iterrows())
    tier1_top = ", ".join(tier1.symbol.head(12))
    tc = summary["tractability_counts"]
    values = {
        "TAG": a.tag, "DATE": datetime.date.today().isoformat(), "RETRIEVED": summary["retrieved"], "HF_OWNER": HF_OWNER,
        "GH": GH, "GENES": f"{summary['genes']:,}", "TIER1": f"{summary['tiers']['1']:,}", "TIER2": f"{summary['tiers']['2']:,}",
        "TIER3": f"{summary['tiers']['3']:,}", "WITH_UNIPROT": f"{summary['with_uniprot']:,}",
        "WITH_GNOMAD": f"{summary['with_gnomad']:,}", "WITH_GTEX": f"{summary['with_gtex']:,}",
        "IN_STRING": f"{summary['in_string_hc']:,}", "WITH_TRACT": f"{summary['with_tractability']:,}",
        "APPROVED": f"{tc.get('approved drug', 0):,}", "CLINICAL": f"{tc.get('clinical', 0):,}",
        "N_DOSSIERS": len(scores), "N_CLAIMS": len(cl), "N_QUOTES": int(sc.quotes_verified.sum()),
        "N_TRIALS": len(trials), "N_SOURCES": len(sources), "N_EXPERIMENTS": len(tables["experiments"]),
        "N_PATENTS": len(patents), "N_DARK": len(dark), "DOSSIER_ROWS": dossier_rows, "DARK_TOP10": dark_top,
        "TIER1_TOP": tier1_top, "N_CARDS": f"{summary['genes']:,}",
    }
    tpl = ROOT / "release"
    (hfd / "README.md").write_text(fill((tpl / "hf-data.README.md").read_text(), values))
    (hfo / "README.md").write_text(fill((tpl / "hf-dossiers.README.md").read_text(), values))
    (out / "RELEASE_NOTES.md").write_text(fill((tpl / "RELEASE_NOTES.md").read_text(), values))

    # ---------- checksums ----------
    lines = [f"{sha256(p)}  {p.name}" for p in sorted(assets.iterdir()) if p.is_file()]
    (assets / "SHA256SUMS.txt").write_text("\n".join(lines) + "\n")
    print(json.dumps({k: values[k] for k in ("TAG", "GENES", "TIER1", "TIER2", "TIER3", "N_DOSSIERS", "N_CLAIMS",
                                             "N_QUOTES", "N_TRIALS", "N_SOURCES", "N_EXPERIMENTS", "N_DARK")}, indent=1))
    print("assets:", sorted(p.name for p in assets.iterdir()))


if __name__ == "__main__":
    main()
