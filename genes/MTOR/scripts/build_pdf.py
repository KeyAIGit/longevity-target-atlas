"""Assemble the MTOR dossier HTML (citations, figures, tables) and print it to PDF with Chromium."""
import json, re, html, pathlib
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
D, F, B = ROOT / "data", ROOT / "fig", ROOT / "build"
B.mkdir(exist_ok=True)
tpl = (ROOT / "scripts" / "dossier_template.html").read_text()
L = json.load(open(D / "literature.json"))
J = json.load(open(B / "MTOR_dossier_v0.1.json"))

EXTRA = {
 "uniprot": "UniProt Consortium. UniProtKB entry P42345 (MTOR_HUMAN): function, subunit, disease and cross-references. https://www.uniprot.org/uniprotkb/P42345. Accessed 4 Nov 2026.",
 "ncbigene": "NCBI Gene 2475 (MTOR). https://www.ncbi.nlm.nih.gov/gene/2475. Accessed 4 Nov 2026.",
 "gnomad": "gnomAD browser API, MTOR (ENSG00000198793) constraint metrics, GRCh38. https://gnomad.broadinstitute.org/gene/ENSG00000198793. Accessed 4 Nov 2026.",
 "gtex": "GTEx Portal API v2, median gene expression for MTOR across 54 tissues (GTEx v8). https://gtexportal.org/home/gene/MTOR. Accessed 4 Nov 2026.",
 "opengenes": "Open Genes, gene record MTOR (lifespan experiments, age-related changes, confidence level), via API. https://open-genes.com/api/gene/MTOR. Accessed 4 Nov 2026. Database: Rafikova E, et al. Nucleic Acids Res 2024.",
 "drugage": "DrugAge database, Human Ageing Genomic Resources, release 29 Nov 2024: all rapamycin, everolimus and Torin 1 lifespan records (43). https://genomics.senescence.info/drugs/. Database: de Magalhães JP, et al. Nucleic Acids Res 2024.",
 "genage": "GenAge human and model-organism datasets, Human Ageing Genomic Resources. https://genomics.senescence.info/genes/. Accessed 4 Nov 2026.",
 "longevitymap": "LongevityMap, Human Ageing Genomic Resources: entries G461, G508 and G541 (studies covering MTOR). https://genomics.senescence.info/longevity/. Accessed 4 Nov 2026.",
 "chembl": "ChEMBL API: mechanisms for target CHEMBL2842 (MTOR); molecules CHEMBL413 (sirolimus), CHEMBL1201182 (temsirolimus), CHEMBL1908360 (everolimus). https://www.ebi.ac.uk/chembl/. Accessed 4 Nov 2026.",
 "opentargets": "Open Targets Platform API, target ENSG00000198793: tractability and drug and clinical candidates. https://platform.opentargets.org/target/ENSG00000198793. Accessed 4 Nov 2026.",
 "ctgov": "ClinicalTrials.gov API v2: interventions sirolimus, rapamycin, everolimus, dactolisib, RTB101, BEZ235 or RAD001 crossed with aging terms; 119 records screened, 37 curated (Appendix C). Accessed 4 Nov 2026.",
 "fdalabel": "Sirolimus prescribing information (openFDA drug label, effective 30 Apr 2024). https://api.fda.gov/drug/label.json.",
 "fdalabel_eve": "Afinitor and Afinitor Disperz (everolimus) prescribing information (openFDA drug label, effective 1 Jun 2026). https://api.fda.gov/drug/label.json.",
 "mtoratlas": "Barton O. Oliver's mTOR Atlas: evidence-graded database of the mTOR pathway (home and drug-pipeline pages). https://mtor-atlas.org. Accessed 4 Nov 2026.",
 "triad": "Texas A&M University. Dog Aging Project receives $7 million NIH grant to expand clinical trial of anti-aging drug. 6 Jan 2025. https://stories.tamu.edu/news/2025/01/06/dog-aging-project-nih-grant-to-expand-trial-of-anti-aging-drug/",
 "marmoset": "Texas Public Radio, The Petrie Dish. Anti-aging drug shows promise in marmosets (interview with A. Salmon, UT Health San Antonio). 30 Mar 2025. https://www.tpr.org/podcast/petrie-dish/2025-03-30/science-medicine-anti-aging-drug-shows-promise-in-marmosets",
 "aeovian": "Aeovian Pharmaceuticals. Oversubscribed $55 million Series B to advance AV078 (press release, Business Wire). Dec 2025. https://www.businesswire.com/news/home/20251216261885/en/",
 "cambrian": "Cambrian Biopharma. Licensing agreement to develop selective mTOR inhibitors (Novartis; Tornado Therapeutics). PR Newswire, 16 Feb 2022. https://www.prnewswire.com/news-releases/cambrian-biopharma-announces-licensing-agreement-to-develop-selective-mtor-inhibitors-301483200.html",
 "restorbio_stop": "Clinical Trials Arena. resTORbio stops RTB101 development. 18 Nov 2019. https://www.clinicaltrialsarena.com/news/restorbio-stops-rtb101-development/",
 "adicet": "Lifespan.io. resTORbio / Adicet Bio, Inc. (organization profile). https://lifespan.io/organizations/restorbio-adicet-bio-inc/. Accessed 4 Nov 2026.",
 "spn820": "Fierce Biotech. Options shrink for Supernus depression drug candidate after key trial failure (SPN-820). 2025. https://www.fiercebiotech.com/biotech/options-shrink-supernus-depression-drug-candidate-after-failure-improve-symptoms-phase-2b",
 "compounded": "Harinath G, Lee V, Nyquist A, et al. The bioavailability of compounded and generic rapamycin in normative aging individuals. medRxiv 2024.08.12.24311432 (preprint; not peer-reviewed; AgelessRx-sponsored).",
 "vibrant": "NewYork-Presbyterian. Pilot study evaluates weekly pill to slow ovarian aging, delay menopause (VIBRANT, NCT05836025). 23 May 2023. https://www.nyp.org/advances/article/womens-health/pilot-study-evaluates-weekly-pill-to-slow-ovarian-aging-delay-menopause",
 "patents": "Google Patents searches via SerpAPI (4 queries, priority from 2010), 4 Nov 2026: TW I679976B; US 12,187,746 B2; CN 112771054 B; US 2024/0131012 A1; US 2018/0258100 A1; US 2021/0052735 A1.",
}

JMAP = {"Science (New York, N.Y.)": "Science", "Nature aging": "Nature Aging", "Aging cell": "Aging Cell",
        "The lancet. Healthy longevity": "Lancet Healthy Longevity", "Current biology : CB": "Current Biology",
        "Genes & development": "Genes & Development", "Cell reports": "Cell Reports", "Cell metabolism": "Cell Metabolism",
        "Science translational medicine": "Science Translational Medicine", "Nature communications": "Nature Communications",
        "Experimental gerontology": "Experimental Gerontology", "The New England journal of medicine": "New England Journal of Medicine",
        "Investigative ophthalmology & visual science": "Investigative Ophthalmology & Visual Science",
        "The Journal of nutrition": "Journal of Nutrition", "Development (Cambridge, England)": "Development",
        "Cell cycle (Georgetown, Tex.)": "Cell Cycle", "Science signaling": "Science Signaling", "PloS one": "PLoS One",
        "Nucleic acids research": "Nucleic Acids Research", "Health science reports": "Health Science Reports",
        "Pathobiology of aging & age related diseases": "Pathobiology of Aging & Age-Related Diseases",
        "The Lancet. Rheumatology": "Lancet Rheumatology"}
def art_ref(k):
    p = L[k]
    au = [a.strip() for a in (p.get("authors") or "").rstrip(".").split(",") if a.strip()]
    au_s = ", ".join(au[:3]) + (", et al." if len(au) > 3 else ".")
    title = re.sub(r"<[^>]+>", "", p.get("title") or "").rstrip(".")
    j = p.get("journal") or ""
    if j.startswith("The journals of gerontology"):
        j = "J Gerontol A Biol Sci Med Sci"
    j = JMAP.get(j, j)
    if k == "sks2013":
        return "Smith-Kingsmore syndrome. GeneReviews® (University of Washington, Seattle). PMID 41264764."
    bits = [f"{au_s} {html.escape(title)}. <i>{html.escape(j)}</i> {p.get('year')}."]
    if p.get("pmid"):
        bits.append(f"PMID {p['pmid']}.")
    if p.get("doi"):
        bits.append(f"doi:{p['doi']}")
    return " ".join(bits)

order = []
def cite(m):
    keys = [k.strip() for k in m.group(1).split(",")]
    nums = []
    for k in keys:
        if k not in L and k not in EXTRA:
            raise KeyError(f"unknown citation key {k}")
        if k not in order:
            order.append(k)
        nums.append(order.index(k) + 1)
    nums = sorted(set(nums))
    out, i = [], 0
    while i < len(nums):
        j = i
        while j + 1 < len(nums) and nums[j + 1] == nums[j] + 1:
            j += 1
        out.append(f"{nums[i]}–{nums[j]}" if j - i >= 2 else ",".join(str(n) for n in nums[i:j + 1]))
        i = j + 1
    return ",".join(out)

body = re.sub(r"\[\[([^\]]+)\]\]", cite, tpl)

# trial stats
trials = J["trials"]
for t in trials:
    if t["nct"] == "NCT03373903":
        t["status"] = "COMPLETED"
def bucket(s):
    return "Completed" if s == "COMPLETED" else ("Stopped" if s in ("TERMINATED", "WITHDRAWN") else "Ongoing")
nc = sum(bucket(t["status"]) == "Completed" for t in trials)
ns = sum(bucket(t["status"]) == "Stopped" for t in trials)
no = len(trials) - nc - ns
nres = sum(1 for t in trials if bucket(t["status"]) == "Completed" and t.get("results"))
rows = []
for t in sorted(trials, key=lambda t: t["start"] or ""):
    st = t["status"].replace("_", " ").lower().capitalize()
    rows.append(f"<tr><td class='num-col'>{html.escape((t['start'] or '')[:7])}</td><td class='num-col'>{t['nct']}</td><td>{html.escape(t['phase'])}</td>"
                f"<td>{html.escape(st)}</td><td class='num-col'>{t['n'] if t['n'] is not None else '—'}</td>"
                f"<td>{html.escape(t['title'])} <span style='color:#898781'>({html.escape(t['sponsor'])})</span></td></tr>")

claims = J["claims"]
nq = sum(1 for c in claims if c.get("quote"))
nqv = sum(1 for c in claims if c.get("quote_verified") is True)
assert nq == nqv, (nq, nqv)

def img(name):
    return f'<img src="../fig/{name}" alt="">'
pathway = (ROOT / "scripts" / "pathway.svg").read_text()
repl = {
    "{{N_TRIALS}}": str(len(trials)), "{{N_COMPLETED}}": str(nc), "{{N_ONGOING}}": str(no), "{{N_STOPPED}}": str(ns),
    "{{N_RESULTS}}": str(nres), "{{N_CLAIMS}}": str(len(claims)), "{{N_QUOTES}}": str(nq),
    "{{TRIAL_ROWS}}": "\n".join(rows), "{{PATHWAY_SVG}}": pathway,
    "{{FIG2}}": img("fig2_lifespan.svg"), "{{FIG3}}": img("fig3_itp_dose.svg"), "{{FIG4}}": img("fig4_gtex.svg"),
    "{{FIG5}}": img("fig5_protector.svg"), "{{FIG6}}": img("fig6_trials.svg"),
}
refs = []
for i, k in enumerate(order, 1):
    txt = art_ref(k) if k in L else html.escape(EXTRA[k])
    refs.append(f"<p><span class='n'>{i}</span>{txt}</p>")
repl["{{REFERENCES}}"] = "\n".join(refs)
for a, b in repl.items():
    body = body.replace(a, b)
left = re.findall(r"\{\{[A-Z0-9_]+\}\}|\[\[[^\]]+\]\]", body)
assert not left, left
out_html = B / "MTOR_dossier_v0.1.html"
out_html.write_text(body)
print(f"refs={len(order)} trials={len(trials)} completed={nc} ongoing={no} stopped={ns} results_posted={nres} claims={len(claims)} quotes={nq}")

foot = ("<div style='font-family:Inter,sans-serif;font-size:7px;color:#898781;width:100%;padding:0 16mm;display:flex;justify-content:space-between'>"
        "<span>MTOR · Longevity Target Atlas · gene dossier pilot v0.1 · expert review pending · CC BY-NC 4.0</span>"
        "<span><span class='pageNumber'></span> / <span class='totalPages'></span></span></div>")
with sync_playwright() as p:
    br = p.chromium.launch()
    pg = br.new_page()
    pg.goto(out_html.as_uri(), wait_until="networkidle")
    pg.pdf(path=str(B / "MTOR_dossier_v0.1.pdf"), format="Letter", print_background=True,
           display_header_footer=True, header_template="<div></div>", footer_template=foot,
           margin={"top": "15mm", "bottom": "16mm", "left": "16mm", "right": "16mm"})
    br.close()
print("pdf written")
