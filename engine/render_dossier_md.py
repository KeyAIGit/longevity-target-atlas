"""Render a gene dossier's JSON twin as Markdown (dossier.md).

Usage: python engine/render_dossier_md.py DOSSIER_JSON OUT_MD
Everything in the Markdown comes from the JSON, so the two never disagree.
"""
import json, sys, pathlib

SECTIONS = [
    ("passport", "Passport"),
    ("evidence", "Lifespan evidence in model organisms"),
    ("genetics", "Human genetics"),
    ("modulation", "Modulation and drug landscape"),
    ("safety", "Safety"),
    ("clinical", "What has been tried in humans"),
    ("experiments", "Next experiments"),
    ("clinic", "Path to the clinic"),
    ("market", "Market"),
]
DIMENSIONS = [
    ("model_organism_lifespan", "Lifespan evidence in model organisms"),
    ("human_genetics", "Human genetic support"),
    ("human_interventional", "Human interventional evidence"),
    ("druggability", "Druggability"),
    ("safety_at_gero_doses", "Safety at the doses that matter for aging"),
    ("commercial", "Commercial attractiveness"),
]


def md_escape(t):
    return (t or "").replace("|", "\\|").replace("\n", " ")


def source_md(s):
    t = s.get("type")
    if t == "article":
        bits = [f"{s.get('citation', '')}. *{(s.get('title') or '').rstrip('.')}*."]
        if s.get("pmid"):
            bits.append(f"PMID [{s['pmid']}](https://pubmed.ncbi.nlm.nih.gov/{s['pmid']}/)")
        if s.get("doi"):
            bits.append(f"doi:[{s['doi']}](https://doi.org/{s['doi']})")
        if s.get("curated_by"):
            bits.append(f"(curated by {s['curated_by']})")
        return " ".join(bits)
    if t == "dataset":
        v = f", {s['version']}" if s.get("version") else ""
        return f"{s.get('name')}{v} — <{s.get('url')}> (accessed {s.get('accessed')})"
    if t == "web":
        d = f", {s['date']}" if s.get("date") else ""
        return f"{s.get('name')}{d} — <{s.get('url')}> (accessed {s.get('accessed')})"
    return json.dumps(s, ensure_ascii=False)


def claim_md(c):
    lines = [f"- **{c['id']}** {c['statement']}"]
    facts = []
    for k, label in (("species", "Species"), ("intervention", "Intervention"), ("grade", "Evidence grade"),
                     ("status", "Status"), ("nct", "Trial")):
        if c.get(k):
            facts.append(f"{label}: {c[k]}")
    if facts:
        lines.append("  " + " · ".join(facts))
    lines.append(f"  Source: {source_md(c['source'])}")
    if c.get("quote"):
        mark = "verified" if c.get("quote_verified") else "NOT verified"
        lines.append(f"  Quote ({mark}, {c.get('quote_location', 'source')}): “{c['quote']}”")
    if c.get("note"):
        lines.append(f"  Note: {c['note']}")
    return "  \n".join(lines)  # two trailing spaces: hard line breaks inside the list item


def render(d):
    g, sc = d["gene"], d["scorecard"]
    out = [
        f"# {g['symbol']} — {g.get('name', '')}",
        "",
        f"Longevity Target Atlas · gene dossier {d['version']} · evidence as of {d['generated']} · "
        "not peer-reviewed, expert review pending · not medical advice",
        "",
        " · ".join(x for x in [
            g.get("hgnc"), f"NCBI Gene {g['ncbi_gene']}" if g.get("ncbi_gene") else None,
            f"Ensembl {g['ensembl']}" if g.get("ensembl") else None,
            f"UniProt {g['uniprot']}" if g.get("uniprot") else None,
            f"OMIM {g['omim']}" if g.get("omim") else None, g.get("locus"),
            f"{g['grch38']} (GRCh38)" if g.get("grch38") else None,
            f"Pharos {g['pharos_tdl']}" if g.get("pharos_tdl") else None] if x),
    ]
    if g.get("aliases"):
        out += ["", "Aliases: " + ", ".join(g["aliases"])]
    out += ["", "## Verdict", "", f"{sc['verdict']} Confidence: {sc['confidence']}.", "",
            "## Scorecard", "", "| Dimension | Grade | Note |", "|---|---|---|"]
    for key, label in DIMENSIONS:
        v = sc.get(key) or {}
        out.append(f"| {label} | **{v.get('grade', '—')}** | {md_escape(v.get('note', ''))} |")
    out += ["", "A = strong and replicated · B = consistent but limited · C = suggestive, indirect or mixed · "
            "D = absent or contradicted.", ""]

    claims = d.get("claims", [])
    for key, label in SECTIONS:
        cs = [c for c in claims if c["section"] == key]
        if cs:
            out += [f"## {label}", ""] + [claim_md(c) for c in cs] + [""]

    trials = d.get("trials") or []
    if trials:
        out += [f"## Clinical registry: {len(trials)} curated trials", "",
                "| Start | NCT | Phase | Status | N | Title (sponsor) |", "|---|---|---|---|---|---|"]
        for t in sorted(trials, key=lambda t: t.get("start") or ""):
            st = t["status"].replace("_", " ").lower()
            if t.get("status_note"):
                st += f" ({t['status_note']})"
            n = t["n"] if t.get("n") is not None else "—"
            out.append(f"| {(t.get('start') or '')[:7]} | [{t['nct']}](https://clinicaltrials.gov/study/{t['nct']}) | "
                       f"{t.get('phase', '')} | {md_escape(st)} | {n} | {md_escape(t['title'])} ({md_escape(t.get('sponsor', ''))}) |")
        out.append("")

    pats = d.get("patent_families_screened") or []
    if pats:
        out += ["## Patent families screened", "", "| Publication | Assignee | Priority | Title |", "|---|---|---|---|"]
        for p in pats:
            out.append(f"| [{p['publication']}](https://patents.google.com/patent/{p['publication']}) | "
                       f"{md_escape(p['assignee'])} | {p['priority']} | {md_escape(p['title'])} |")
        out.append("")

    v = d.get("verification") or {}
    if v:
        out += ["## Verification", "",
                f"{v.get('quotes_verified')} of {v.get('quotes_checked')} verbatim quotes verified ({v.get('method')}). "
                f"{len(claims)} claims in total; every claim names its source.", ""]
    out += ["## License", "", d.get("license", ""), "",
            "Machine-readable twin: `dossier.json` (schema `" + d["schema"] + "`)."]
    return "\n".join(out).rstrip() + "\n"


if __name__ == "__main__":
    src, dst = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
    dst.write_text(render(json.load(open(src, encoding="utf-8"))), encoding="utf-8")
    print("wrote", dst)
