"""Machine-readable evidence records for the MTOR dossier, with automated verbatim-quote checks."""
import json, re, csv, pathlib, datetime

ROOT = pathlib.Path(__file__).resolve().parent.parent
D = ROOT / "data"
L = json.load(open(D / "literature.json"))
TODAY = "2026-11-04"

def norm(t):
    t = re.sub(r"</?(sup|sub|i|b|em|strong|italic|bold)>", "", t or "")
    t = re.sub(r"<[^>]+>", " ", t)
    t = t.replace(" ", " ").replace("\xa0", " ")
    return re.sub(r"\s+", " ", t).strip()

FULLTEXT = {
    "pearl2025": norm(open(D / "pearl_full.xml", encoding="utf-8", errors="replace").read()),
    "kaeberlein2023": norm(open(D / "kaeberlein2023_full.xml", encoding="utf-8", errors="replace").read()),
    "mr_druggable": norm(open(D / "mr_druggable.xml", encoding="utf-8", errors="replace").read()),
}
LABEL = json.load(open(D / "fda_label_sirolimus.json"))["results"][0]
LABEL_TXT = norm(" ".join(sum([v for k, v in LABEL.items() if isinstance(v, list) and v and isinstance(v[0], str)], [])))

def src(key):
    p = L[key]
    return {"type": "article", "key": key, "pmid": p.get("pmid"), "doi": p.get("doi"),
            "citation": f"{(p.get('authors') or '').split(',')[0]} et al. {p.get('year')}, {p.get('journal')}",
            "title": p.get("title")}

def web(name, url, date=None):
    return {"type": "web", "name": name, "url": url, "accessed": TODAY, "date": date}

def data(name, url, version=None):
    return {"type": "dataset", "name": name, "url": url, "version": version, "accessed": TODAY}

C = []
def claim(cid, section, statement, source, quote=None, **kw):
    rec = {"id": f"MTOR-{cid}", "section": section, "statement": statement, "source": source}
    rec.update(kw)
    if quote:
        rec["quote"] = quote
    C.append(rec)

# ---- 1 Passport ----
claim("P01", "passport", "MTOR is a 2,549-aa (288.9 kDa) serine/threonine kinase of the PI3/PI4-kinase family; HGNC:3942, NCBI Gene 2475, Ensembl ENSG00000198793, UniProt P42345, MANE Select ENST00000361445.9 / NM_004958.4.",
      data("UniProtKB P42345", "https://rest.uniprot.org/uniprotkb/P42345"))
claim("P02", "passport", "MTOR directly or indirectly regulates the phosphorylation of at least 800 proteins and functions within two complexes, mTORC1 and mTORC2.",
      data("UniProtKB P42345", "https://rest.uniprot.org/uniprotkb/P42345"),
      quote="MTOR directly or indirectly regulates the phosphorylation of at least 800 proteins", verify_in="uniprot")
claim("P03", "passport", "MTOR is expressed in all 54 GTEx v8 tissues; median TPM ranges from 3.0 (whole blood) to 35.5 (testis); median across tissues 14.0.",
      data("GTEx Portal API v2", "https://gtexportal.org/api/v2/", "gtex_v8"), metric={"min_tpm": 3.0, "max_tpm": 35.5, "median_tpm": 13.95})
claim("P04", "passport", "gnomAD constraint: 70 observed vs 319.8 expected loss-of-function variants (o/e 0.22, LOEUF 0.27, pLI 1.00); missense Z 10.3.",
      data("gnomAD API", "https://gnomad.broadinstitute.org/api", "GRCh38 default dataset"),
      metric={"obs_lof": 70, "exp_lof": 319.8, "oe_lof": 0.219, "oe_lof_upper": 0.267, "pli": 1.0, "mis_z": 10.32})
claim("P05", "passport", "Germline/mosaic gain-of-function MTOR variants cause Smith-Kingsmore syndrome; somatic variants cause focal cortical dysplasia type II.",
      data("UniProtKB P42345 disease annotations", "https://rest.uniprot.org/uniprotkb/P42345"))
claim("P06", "passport", "mTOR activity is increased in hematopoietic stem cells from old mice; rapamycin restored HSC function and influenza vaccine protection in old mice.",
      src("chen2009"), quote="mammalian target of rapamycin (mTOR) activity is increased in HSCs from old mice compared to those from young mice")
claim("P07", "passport", "Expression of the mTOR signalling gene set in blood associates with old age and RPTOR with familial longevity (Leiden Longevity Study).",
      src("passtoors2013"), quote="the mTOR signalling gene set was found to associate with old age")

# ---- 2 Evidence matrix ----
claim("E01", "evidence", "Deletion of TOR1 extends yeast replicative lifespan.", src("kaeberlein2005"),
      quote="deletion of either SCH9 or TOR1 increased life span independent of the Sir2 histone deacetylase",
      species="Saccharomyces cerevisiae", intervention="TOR1 deletion", direction="lifespan_up", grade="A")
claim("E02", "evidence", "Reduced TOR signalling and rapamycin extend yeast chronological lifespan.", src("powers2006"),
      quote="Pharmacological inhibition of TOR signaling by methionine sulfoximine or rapamycin also increased CLS.",
      species="Saccharomyces cerevisiae", intervention="TOR pathway mutants; rapamycin", direction="lifespan_up", grade="A")
claim("E03", "evidence", "let-363 (TOR) RNAi extends C. elegans median lifespan by 90-111% (Open Genes curation of Vellai et al. 2003).",
      {**src("vellai2003"), "curated_by": "Open Genes"}, species="Caenorhabditis elegans", intervention="let-363 RNAi",
      direction="lifespan_up", effect={"metric": "median lifespan change %", "values": [90, 111]}, grade="A")
claim("E04", "evidence", "Mutations in daf-15 (raptor) extend C. elegans adult lifespan.", src("jia2004"),
      quote="raptor mutations extend adult life span", species="Caenorhabditis elegans", intervention="daf-15 mutation",
      direction="lifespan_up", grade="A")
claim("E05", "evidence", "In Drosophila, dTsc1/dTsc2 overexpression or dominant-negative dTOR/dS6K extends lifespan; fat-body modulation is sufficient.",
      src("kapahi2004"), quote="overexpression of dTsc1, dTsc2, or dominant-negative forms of dTOR or dS6K all cause lifespan extension",
      species="Drosophila melanogaster", intervention="TOR pathway genetic reduction", direction="lifespan_up", grade="A")
claim("E06", "evidence", "Rapamycin extends fly lifespan through the TORC1 branch via autophagy and translation.", src("bjedov2010"),
      quote="rapamycin increased longevity specifically through the TORC1 branch of the TOR pathway",
      species="Drosophila melanogaster", intervention="rapamycin", direction="lifespan_up", grade="A")
claim("E07", "evidence", "Rapamycin fed from 600 days extended mouse lifespan at three ITP sites: +14% (females) and +9% (males) at 90% mortality.",
      src("harrison2009"), quote="On the basis of age at 90% mortality, rapamycin led to an increase of 14% for females and 9% for males.",
      species="Mus musculus (UM-HET3)", intervention="rapamycin 14 ppm from 600 d", direction="lifespan_up",
      effect={"metric": "age at 90% mortality change %", "female": 14, "male": 9}, grade="A")
claim("E08", "evidence", "Rapamycin from 9 months extended median survival by 10% (males) and 18% (females) at three sites.",
      src("miller2011"), quote="Median survival was extended by an average of 10% in males and 18% in females.",
      species="Mus musculus (UM-HET3)", intervention="rapamycin 14 ppm from 9 mo", direction="lifespan_up", grade="A")
claim("E09", "evidence", "At 42 ppm rapamycin increased median lifespan by 23% (males) to 26% (females); females gained more at each dose.",
      src("miller2014"), quote="increased median lifespan of genetically heterogeneous mice by 23% (males) to 26% (females)",
      species="Mus musculus (UM-HET3)", intervention="rapamycin 4.7/14/42 ppm", direction="lifespan_up",
      effect={"metric": "median lifespan change %", "female": {"4.7": 16, "14": 21, "42": 26}, "male": {"4.7": 3, "14": 13, "42": 23}}, grade="A")
claim("E10", "evidence", "Starting at 20 months, continuous 42 ppm rapamycin increased survival in both sexes; a 3-month course benefited males only.",
      src("strong2020"), quote="Initiation of Rapa at 42 ppm increased survival significantly in both male and female mice.",
      species="Mus musculus (UM-HET3)", intervention="late-life rapamycin regimens", direction="lifespan_up", grade="A")
claim("E11", "evidence", "Three months of rapamycin in middle-aged mice increased life expectancy by up to 60%.", src("bitto2016"),
      quote="3 months of rapamycin treatment is sufficient to increase life expectancy by up to 60%",
      species="Mus musculus (C57BL/6JNia)", intervention="transient rapamycin at 20 mo", direction="lifespan_up", grade="B")
claim("E12", "evidence", "Mtor hypomorphic mice (~25% of wild-type MTOR) live ~20% longer (median).", src("wu2013"),
      quote="exhibit an approximately 20% increase in median survival", species="Mus musculus", intervention="Mtor hypomorph",
      direction="lifespan_up", grade="A")
claim("E13", "evidence", "Reduced mTORC1 signalling alone (Mtor+/-;Mlst8+/- females) extends lifespan without impairing glucose homeostasis.",
      src("lamming2012"), quote="decreased mTORC1 signaling was sufficient to extend life span independently from changes in glucose homeostasis",
      species="Mus musculus", intervention="Mtor/Mlst8 double heterozygote", direction="lifespan_up", grade="A")
claim("E14", "evidence", "Depletion of RICTOR (mTORC2) shortens male but not female mouse lifespan.", src("lamming2014rictor"),
      quote="depletion of RICTOR significantly decreases male, but not female, lifespan", species="Mus musculus",
      intervention="Rictor loss", direction="lifespan_down_males", grade="A")
claim("E15", "evidence", "Deletion of S6K1 (downstream of mTORC1) increases mouse lifespan and resistance to age-related pathologies.",
      src("selman2009"), quote="led to increased life span and resistance to age-related pathologies", species="Mus musculus",
      intervention="S6K1 knockout", direction="lifespan_up", grade="A")
claim("E16", "evidence", "Intermittent rapamycin (2 mg/kg every 5 days) started at 20 months extends female C57BL/6J lifespan.",
      src("arriola2016b"), quote="an intermittent rapamycin treatment regimen starting as late as 20 months of age can extend the life span of female C57BL/6J mice",
      species="Mus musculus (C57BL/6J)", intervention="intermittent rapamycin", direction="lifespan_up", grade="B")
claim("E17", "evidence", "Rapamycin increased lifespan 11-16% in C57BL/6J mice of both sexes.", src("fok2014"),
      quote="Rapamycin was found to increase (11% to 16%) the lifespan of male and female C57BL/6J mice",
      species="Mus musculus (C57BL/6J)", intervention="rapamycin from 4 mo", direction="lifespan_up", grade="B")
claim("E18", "evidence", "Lifelong intermittent rapamycin extended lifespan and delayed spontaneous cancer in female 129/Sv mice.",
      src("anisimov2011"), quote="increased lifespan (especially in the last survivors) and delayed spontaneous cancer",
      species="Mus musculus (129/Sv)", intervention="intermittent rapamycin from 2 mo", direction="lifespan_up", grade="B")
claim("E19", "evidence", "Trametinib extends mouse lifespan and its combination with rapamycin is additive.", src("gkioni2025"),
      quote="its combination with rapamycin was additive", species="Mus musculus", intervention="rapamycin + trametinib",
      direction="lifespan_up", grade="B")
claim("E20", "evidence", "Across 911 effect sizes from 167 papers in eight vertebrate species, rapamycin (not metformin) significantly extends lifespan, comparable to dietary restriction; heterogeneity and publication bias are high.",
      src("ivimeycook2025"), quote="In total, we analysed 911 effect sizes from 167 papers covering eight different vertebrate species.",
      species="Vertebrates (meta-analysis)", intervention="rapamycin", direction="lifespan_up", grade="A")
claim("E21", "evidence", "DrugAge lists 43 rapalog/Torin1 lifespan experiments (8 worm, 11 fly, 24 mouse); 37 significant; median change +20% (worm), +17% (fly), +11% (mouse).",
      data("DrugAge (HAGR)", "https://genomics.senescence.info/drugs/", "release 2024-11-29"),
      metric={"worm": {"n": 8, "median": 19.8, "sig": 8}, "fly": {"n": 11, "median": 16.6, "sig": 10}, "mouse": {"n": 24, "median": 11.0, "sig": 19}})
claim("E22", "evidence", "Ten weeks of low-dose rapamycin in 24 middle-aged dogs caused no clinical side effects and improved echocardiographic measures.",
      src("urfer2017"), quote="Our results showed no clinical side effects in the rapamycin-treated group compared to dogs receiving the placebo.",
      species="Canis familiaris", intervention="low-dose rapamycin 10 weeks", grade="C")
claim("E23", "evidence", "TRIAD (Dog Aging Project) tests whether rapamycin extends dog lifespan; NIH awarded $7M; 170 dogs enrolled, target 580, three-year follow-up.",
      web("Texas A&M Stories: Dog Aging Project receives $7M NIH grant", "https://stories.tamu.edu/news/2025/01/06/dog-aging-project-nih-grant-to-expand-trial-of-anti-aging-drug/", "2025-01-06"),
      species="Canis familiaris", status="ongoing", grade="pending")
claim("E24", "evidence", "Investigators report rapamycin extended lifespan in common marmosets; no peer-reviewed lifespan data located as of this dossier.",
      web("Texas Public Radio, Petrie Dish (A. Salmon interview)", "https://www.tpr.org/podcast/petrie-dish/2025-03-30/science-medicine-anti-aging-drug-shows-promise-in-marmosets", "2025-03-30"),
      species="Callithrix jacchus", status="unverified", grade="C")
claim("E25", "evidence", "Open Genes' MTOR record (confidence: high) lists 18 lifespan experiments but not the NIA ITP rapamycin studies, which DrugAge stores as compound records.",
      data("Open Genes API", "https://open-genes.com/api/gene/MTOR"), note="integration gap")

# ---- 3 Human genetics ----
claim("G01", "genetics", "LongevityMap lists three studies covering MTOR: two candidate-variant studies (non-significant) and one pathway expression study (significant).",
      data("LongevityMap (HAGR)", "https://genomics.senescence.info/longevity/"), metric={"significant": 1, "non_significant": 2})
claim("G02", "genetics", "A 2026 druggable-genome-wide Mendelian randomization scan for aging identified five genes; MTOR was not among them.",
      src("mr_druggable"), quote="MR analysis identified five potential druggable genes related to aging: ATP1B3, VKORC1, SLC5A11, HNRNPA1, and SMN2.",
      verify_in="mr_druggable")
claim("G03", "genetics", "Drug mechanisms with human genetic support are 2.6 times more likely to succeed in clinical development.",
      src("minikel2024"), quote="We estimate the probability of success for drug mechanisms with genetic support is 2.6 times greater than those without.")

# ---- 4 Modulation ----
claim("M01", "modulation", "In ChEMBL, sirolimus (approved 1999), temsirolimus (2007) and everolimus (2009) are annotated as FKBP1A inhibitors, not MTOR; MTOR (CHEMBL2842) lists 26 mechanism records led by perhexiline (max phase 4) and dactolisib, gedatolisib, ridaforolimus (phase 3).",
      data("ChEMBL API", "https://www.ebi.ac.uk/chembl/api/data/"), note="integration gap")
claim("M02", "modulation", "DL001 is an FKBP12-dependent rapamycin analog 40x more selective for mTORC1 that inhibits mTORC1 in mice without impairing glucose homeostasis.",
      src("schreiber2019"), quote="DL001 inhibits mTORC1 signaling without impairing glucose homeostasis")
claim("M03", "modulation", "Intermittent rapamycin dosing and the analogs everolimus/temsirolimus reduce the impact on glucose tolerance and the immune system in mice.",
      src("arriola2016"), quote="we identified an intermittent rapamycin dosing schedule with minimal effects on glucose tolerance")
claim("M04", "modulation", "A third-generation bivalent mTOR inhibitor (RapaLink) exploits two juxtaposed binding pockets.", src("rodrik2016"),
      quote="The third-generation mTOR inhibitor exploits the unique juxtaposition of two drug-binding pockets")
claim("M05", "modulation", "Aeovian raised a $55M Series B (Dec 2025) for AV078, a CNS-penetrant selective mTORC1 inhibitor in Phase 2 for TSC-related refractory epilepsy; investors include Hevolution and Apollo Health Ventures.",
      web("Aeovian Pharmaceuticals press release (Business Wire)", "https://www.businesswire.com/news/home/20251216261885/en/", "2025-12-16"))
claim("M06", "modulation", "Cambrian Bio licensed selective rapalogs from Novartis (Feb 2022) and formed Tornado Therapeutics (CEO Joan Mannick) to develop them for aging-related conditions.",
      web("Cambrian Biopharma press release (PR Newswire)", "https://www.prnewswire.com/news-releases/cambrian-biopharma-announces-licensing-agreement-to-develop-selective-mtor-inhibitors-301483200.html", "2022-02-16"))

# ---- 5 Safety ----
claim("S01", "safety", "Sirolimus label boxed warning: immunosuppression may increase susceptibility to infection and lymphoma/other malignancies.",
      data("openFDA drug label: sirolimus", "https://api.fda.gov/drug/label.json", "effective 2024-04-30"),
      quote="Increased susceptibility to infection and the possible development of lymphoma and other malignancies may result from immunosuppression", verify_in="label")
claim("S02", "safety", "Most common (>=20%) adverse reactions with sirolimus in LAM include stomatitis, diarrhea, abdominal pain, nausea, nasopharyngitis, acne and hypercholesterolemia.",
      data("openFDA drug label: sirolimus", "https://api.fda.gov/drug/label.json", "effective 2024-04-30"),
      quote="The most common (≥20%) adverse reactions observed with sirolimus in the clinical study for the treatment of LAM are", verify_in="label")
claim("S03", "safety", "Chronic rapamycin disrupts mTORC2 in vivo, which mediates hepatic insulin resistance.", src("lamming2012"),
      quote="mTORC2 was required for the insulin-mediated suppression of hepatic gluconeogenesis")
claim("S04", "safety", "Rapamycin from 9 months raised incidence of testicular degeneration and cataracts in mice.", src("wilkinson2012"),
      quote="significantly higher incidence of testicular degeneration and cataracts")
claim("S05", "safety", "One rapamycin dose in female mice shifted cancer toward aggressive hematopoietic cancers.", src("bitto2016"),
      quote="a striking shift in cancer prevalence toward aggressive hematopoietic cancers")
claim("S06", "safety", "Sirolimus 1 mg/day for 8 weeks in adults aged 70-95 did not alter glucose or insulin measures; erythrocyte indices declined without clinical effect.",
      src("kraig2018"), quote="the OGTTs revealed no RAPA-induced change in blood glucose concentration, insulin secretion, and insulin sensitivity")
claim("S07", "safety", "PEARL: adverse and serious adverse events were similar across placebo, 5 mg and 10 mg weekly arms over 48 weeks.",
      src("pearl2025"), quote="Adverse and serious adverse events were similar across all groups.")
claim("S08", "safety", "Among 333 off-label users, mouth ulceration was the only condition significantly more common than in non-users.",
      src("kaeberlein2023"), quote="The only condition that was significantly more common in rapamycin users was presence of mouth ulceration",
      verify_in="kaeberlein2023")
claim("S09", "safety", "Sirolimus 2 mg/day for 12 months in inclusion body myositis: serious adverse events 45% vs 27% with placebo.",
      src("benveniste2021"), quote="Ten (45%) of 22 patients in the sirolimus group had a serious adverse event compared with six (27%) of 22 patients in the placebo group.")
claim("S10", "safety", "Switching transplant recipients to sirolimus reduced new squamous-cell carcinomas (22% vs 39%), but 23% discontinued for adverse events.",
      src("euvrard2012"), quote="In the sirolimus group, 23% of patients discontinued the drug because of adverse events.")
claim("S11", "safety", "Rapamycin blocked the essential-amino-acid-induced rise in human muscle protein synthesis.", src("dickinson2011"),
      quote="prior administration of rapamycin completely blocked the increase in muscle protein synthesis")

# ---- 6 Clinical record ----
claim("T01", "clinical", "Everolimus (RAD001) improved influenza vaccine response by about 20% in older volunteers.", src("mannick2014"),
      quote="RAD001 enhanced the response to the influenza vaccine by about 20% at doses that were relatively well tolerated.")
claim("T02", "clinical", "Low-dose BEZ235 + RAD001 for 6 weeks in 264 older adults was safe and reduced reported infections over a year (P = 0.001).",
      src("mannick2018"), quote="decrease in the rate of infections reported by elderly subjects for a year after study drug initiation")
claim("T03", "clinical", "Phase 2b: RTB101 10 mg daily reduced laboratory-confirmed respiratory infections (19% vs 28%, p = 0.02) in a prespecified pooled analysis.",
      src("mannick2021"), quote="(34 [19%] of 176) compared with the pooled placebo group (50 [28%] of 180")
claim("T04", "clinical", "Phase 3 (PROTECTOR 1, n = 1,024): RTB101 did not reduce clinically symptomatic respiratory illness (26% vs 25%, p = 0.65).",
      src("mannick2021"), quote="RTB101 did not reduce the proportion of patients with clinically symptomatic respiratory illness")
claim("T05", "clinical", "The phase 3 primary endpoint counted symptoms irrespective of laboratory confirmation; phase 3 excluded COPD and current smokers.",
      src("mannick2021"), quote="irrespective of whether an infection was laboratory-confirmed")
claim("T06", "clinical", "Authors' interpretation: trial endpoints and patient populations need refinement.", src("mannick2021"),
      quote="Further refinement of clinical trial endpoints and patient populations might be required")
claim("T07", "clinical", "resTORbio stopped RTB101 development for respiratory illness on 18 Nov 2019.",
      web("Clinical Trials Arena: resTORbio stops RTB101 development", "https://www.clinicaltrialsarena.com/news/restorbio-stops-rtb101-development/", "2019-11-18"))
claim("T08", "clinical", "resTORbio subsequently agreed a reverse merger with Adicet Bio (2020); RTB101 is not on Adicet's pipeline.",
      web("Lifespan.io: resTORbio/Adicet Bio", "https://lifespan.io/organizations/restorbio-adicet-bio-inc/"))
claim("T09", "clinical", "PEARL: 114 participants completed 48 weeks (40 on 5 mg, 35 on 10 mg weekly, 39 placebo).", src("pearl2025"),
      quote="A total of 114 participants completed the study and were included in data analysis.", verify_in="pearl2025")
claim("T10", "clinical", "PEARL primary outcome (visceral adiposity) did not change; lean mass and pain improved in women on 10 mg.",
      src("pearl2025"), quote="improved significantly for women using 10 mg rapamycin")
claim("T11", "clinical", "In an AgelessRx retrospective analysis (preprint), compounded rapamycin produced ~28.7% of the blood level per mg of generic.",
      web("Harinath et al., medRxiv 2024.08.12.24311432 (not peer-reviewed)", "https://medrxiv.org/content/10.1101/2024.08.12.24311432v1"), note="preprint")
claim("T12", "clinical", "Topical rapamycin reduced p16INK4A (P = 0.008) and raised collagen VII in aged human skin.", src("chung2019"),
      quote="A significant (P = 0.008) reduction in p16INK4A protein levels")
claim("T13", "clinical", "Intravitreal sirolimus for geographic atrophy showed no benefit and possible harm; treatment was suspended.",
      src("petrou2015"), quote="showed no evidence of treatment benefit and generally favored the untreated fellow eye")
claim("T14", "clinical", "Sirolimus in inclusion body myositis missed its primary strength endpoint; a phase 3 (n = 140) is ongoing.",
      src("benveniste2021"), quote="We observed no difference in the primary outcome")
claim("T15", "clinical", "VIBRANT (Columbia): 5 mg weekly rapamycin vs placebo for 12 weeks in 50 women aged 38-45; ovarian reserve endpoints.",
      web("NewYork-Presbyterian: pilot study evaluates weekly pill to slow ovarian aging", "https://www.nyp.org/advances/article/womens-health/pilot-study-evaluates-weekly-pill-to-slow-ovarian-aging-delay-menopause", "2023-05-23"),
      nct="NCT05836025")
claim("T16", "clinical", "Supernus' SPN-820 (NV-5138, an mTORC1 activator) failed a Phase 2b in treatment-resistant depression (2025).",
      web("Fierce Biotech: Supernus depression candidate fails phase 2b", "https://www.fiercebiotech.com/biotech/options-shrink-supernus-depression-drug-candidate-after-failure-improve-symptoms-phase-2b"))

# ---- registry ----
trials = json.load(open(ROOT / "curated" / "trials_curated.json"))
for t in trials:
    if t["nct"] == "NCT03373903":
        t["status_note"] = "Registry lists ACTIVE_NOT_RECRUITING; results published (Mannick et al. 2021)."

# ---- patents ----
patents = [
    {"publication": "TWI679976B", "assignee": "Novartis", "priority": "2013-11-13", "title": "Low, immune enhancing, dose mTOR inhibitors and uses thereof"},
    {"publication": "US12187746B2", "assignee": "Revolution Medicines", "priority": "2018-05-01", "title": "C26-linked rapamycin analogs as mTOR inhibitors"},
    {"publication": "CN112771054B", "assignee": "Revolution Medicines", "priority": "2018-05-01", "title": "C40-, C28- and C32-linked rapamycin analogues as mTOR inhibitors"},
    {"publication": "US20240131012A1", "assignee": "Janssen Pharmaceutica", "priority": "2019-12-05", "title": "Rapamycin analogs and uses thereof"},
    {"publication": "US20180258100A1", "assignee": "M. A. Gregory (inventor)", "priority": "2015-08-28", "title": "Rapamycin analogs showing improved mTORC1 specificity"},
    {"publication": "US20210052735A1", "assignee": "The Regents of the University of California", "priority": "2014-09-11", "title": "mTORC1 inhibitors"},
]

# ---- verification ----
def text_for(rec):
    v = rec.get("verify_in")
    if v == "uniprot":
        u = json.load(open(D / "uniprot.json"))
        return norm(" ".join(t["value"] for c in u["comments"] if c["commentType"] == "FUNCTION" for t in c["texts"]))
    if v == "label":
        return LABEL_TXT
    if v in FULLTEXT:
        return FULLTEXT[v]
    key = rec["source"].get("key")
    return norm(L[key]["abstract"]) if key else ""

ok = fail = 0
for rec in C:
    q = rec.get("quote")
    if not q:
        rec["quote_verified"] = None
        continue
    hit = norm(q) in text_for(rec)
    rec["quote_verified"] = hit
    rec["quote_location"] = {"uniprot": "UniProt function annotation", "label": "FDA label text"}.get(
        rec.get("verify_in"), "full text" if rec.get("verify_in") in FULLTEXT else "abstract")
    ok += hit; fail += (not hit)
    if not hit:
        print("QUOTE NOT FOUND:", rec["id"], q[:80])
    rec.pop("verify_in", None)

out = {
    "schema": "longevity-target-atlas/gene-dossier@0.1",
    "gene": {"symbol": "MTOR", "name": "mechanistic target of rapamycin kinase", "hgnc": "HGNC:3942", "ncbi_gene": 2475,
             "ensembl": "ENSG00000198793", "uniprot": "P42345", "omim": "601231", "mane_select": "ENST00000361445.9 / NM_004958.4",
             "aliases": ["FRAP", "FRAP1", "FRAP2", "RAFT1", "RAPT1", "SKS"], "locus": "1p36.22",
             "grch38": "chr1:11106535-11262551", "pharos_tdl": "Tclin"},
    "version": "0.1-pilot", "generated": TODAY,
    "license": "Atlas-authored fields (grades, verdicts, syntheses): CC BY-NC 4.0. Third-party facts remain under their sources' terms and are cited, not redistributed.",
    "scorecard": {
        "model_organism_lifespan": {"grade": "A"}, "human_genetics": {"grade": "C"},
        "human_interventional": {"grade": "C"}, "druggability": {"grade": "A"},
        "safety_at_gero_doses": {"grade": "B", "note": "intermittent low dose; continuous dosing D"},
        "commercial": {"grade": "B-"},
        "verdict": "Best-validated pharmacological longevity target in animals; unproven in humans. Pursue mTORC1-selective, intermittent inhibition via an indication with a hard endpoint.",
        "confidence": "moderate"},
    "claims": C, "trials": trials, "patent_families_screened": patents,
    "verification": {"quotes_checked": ok + fail, "quotes_verified": ok, "method": "verbatim substring match against source abstract/full text/label after whitespace normalization"},
}
(ROOT / "build").mkdir(exist_ok=True)
json.dump(out, open(ROOT / "build" / "MTOR_dossier_v0.1.json", "w"), indent=1, ensure_ascii=False)
print(f"claims={len(C)} quotes checked={ok+fail} verified={ok} failed={fail} trials={len(trials)}")
