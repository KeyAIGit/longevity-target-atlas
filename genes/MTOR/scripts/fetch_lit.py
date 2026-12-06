"""Resolve key MTOR/aging papers via Europe PMC and store metadata + abstracts."""
import json, sys, time, pathlib, requests
from concurrent.futures import ThreadPoolExecutor

D = pathlib.Path(__file__).resolve().parent.parent / "data"
S = requests.Session()
S.headers["User-Agent"] = "aging-atlas-pilot/0.1 (research)"
API = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"

PAPERS = {
 # key: query (PMID when known, else title search)
 "vellai2003": "EXT_ID:14668850 AND SRC:MED",
 "jia2004": 'TITLE:"TOR pathway interacts with the insulin signaling pathway" AND AUTH:"Jia K"',
 "kapahi2004": "EXT_ID:15186745 AND SRC:MED",
 "kaeberlein2005": 'TITLE:"Regulation of yeast replicative life span by TOR and Sch9"',
 "powers2006": 'TITLE:"Extension of chronological life span in yeast by decreased TOR pathway signaling"',
 "harrison2009": "EXT_ID:19587680 AND SRC:MED",
 "selman2009": 'TITLE:"Ribosomal protein S6 kinase 1 signaling regulates mammalian life span"',
 "chen2009": 'TITLE:"mTOR regulation and therapeutic rejuvenation of aging hematopoietic stem cells"',
 "bjedov2010": "EXT_ID:20074526 AND SRC:MED",
 "miller2011": "EXT_ID:20974732 AND SRC:MED",
 "anisimov2011": "EXT_ID:22107964 AND SRC:MED",
 "lamming2012": 'TITLE:"Rapamycin-induced insulin resistance is mediated by mTORC2 loss"',
 "wilkinson2012": 'TITLE:"Rapamycin slows aging in mice"',
 "wu2013": 'TITLE:"Increased mammalian lifespan and a segmental and tissue-specific slowing of aging after genetic reduction of mTOR expression"',
 "miller2014": "EXT_ID:24341993 AND SRC:MED",
 "fok2014": "EXT_ID:24409289 AND SRC:MED",
 "lamming2014rictor": 'TITLE:"Depletion of Rictor, an essential protein component of mTORC2, decreases male lifespan"',
 "arriola2016": 'TITLE:"Alternative rapamycin treatment regimens mitigate the impact of rapamycin on glucose homeostasis and the immune system"',
 "arriola2016b": "EXT_ID:27091134 AND SRC:MED",
 "bitto2016": "EXT_ID:27549339 AND SRC:MED",
 "strong2020": "EXT_ID:33145977 AND SRC:MED",
 "urfer2017": 'TITLE:"randomized controlled trial to establish effects of short-term rapamycin treatment in 24 middle-aged companion dogs"',
 "mannick2014": 'TITLE:"mTOR inhibition improves immune function in the elderly"',
 "mannick2018": 'TITLE:"TORC1 inhibition enhances immune function and reduces infections in the elderly"',
 "mannick2021": 'TITLE:"Targeting the biology of ageing with mTOR inhibitors to improve immune function in older adults"',
 "kraig2018": 'TITLE:"randomized control trial to establish the feasibility and safety of rapamycin treatment in an older human cohort"',
 "chung2019": 'TITLE:"Topical rapamycin reduces markers of senescence and aging in human skin"',
 "petrou2015": 'TITLE:"Intravitreal sirolimus for the treatment of geographic atrophy"',
 "euvrard2012": 'TITLE:"Sirolimus and secondary skin-cancer prevention in kidney transplantation"',
 "kaeberlein2023": 'TITLE:"Evaluation of off-label rapamycin use to promote healthspan in 333 adults"',
 "pearl2025": 'TITLE:"PEARL" AND (rapamycin) AND PUB_YEAR:[2024 TO 2026]',
 "schreiber2019": 'TITLE:"novel rapamycin analog is highly selective for mTORC1 in vivo"',
 "gkioni2025": 'TITLE:"trametinib and rapamycin" AND PUB_YEAR:[2025 TO 2026]',
 "mannick_lamming2023": 'TITLE:"Targeting the biology of aging with mTOR inhibitors" AND AUTH:"Mannick"',
 "passtoors2013": 'TITLE:"mTOR pathway" AND TITLE:"longevity" AND AUTH:"Passtoors"',
 "dickinson2011": 'TITLE:"Mammalian target of rapamycin complex 1 activation is required for the stimulation of human skeletal muscle protein synthesis by essential amino acids"',
 "rodrik2016": 'TITLE:"Overcoming mTOR resistance mutations with a new-generation mTOR inhibitor"',
 "sks2013": 'TITLE:"Smith-Kingsmore" OR (TITLE:"MTOR" AND TITLE:"megalencephaly" AND AUTH:"Smith LD")',
 "benveniste2021": 'TITLE:"Sirolimus for treatment of patients with inclusion body myositis"',
 "minikel2024": "EXT_ID:38632401 AND SRC:MED",
 "ivimeycook2025": "EXT_ID:40532901 AND SRC:MED",
 "mr_druggable": "EXT_ID:42005663 AND SRC:MED",
 "hagr2023": 'TITLE:"Human Ageing Genomic Resources: updates on key databases in ageing research"',
 "lelegren2016": 'TITLE:"Pharmaceutical inhibition of mTOR in the common marmoset"',
}

def fetch(q):
    for attempt in range(6):
        try:
            r = S.get(API, params={"query": q, "format": "json", "resultType": "core", "pageSize": 3}, timeout=120)
            r.raise_for_status()
            res = r.json().get("resultList", {}).get("result", [])
            return res[0] if res else None
        except Exception as e:  # noqa: BLE001  (Europe PMC is occasionally slow; retry with backoff)
            print(f"  retry {attempt + 1} ({e.__class__.__name__})")
            time.sleep(10 * (attempt + 1))
    raise SystemExit(f"Europe PMC unreachable for query: {q}")

out = {}
keys = sys.argv[1:] or list(PAPERS)
# Europe PMC answers slowly but in parallel: fetch all papers at once, then record them in order
with ThreadPoolExecutor(max_workers=8) as ex:
    hits = dict(zip(keys, ex.map(lambda k: fetch(PAPERS[k]), keys)))
for k in keys:
    hit = hits[k]
    if not hit:
        out[k] = None
        print(f"!! {k}: no hit")
        continue
    out[k] = {
        "pmid": hit.get("pmid"), "pmcid": hit.get("pmcid"), "doi": hit.get("doi"),
        "title": hit.get("title"), "journal": (hit.get("journalInfo") or {}).get("journal", {}).get("title"),
        "year": hit.get("pubYear"), "authors": hit.get("authorString"),
        "abstract": hit.get("abstractText"), "isOpenAccess": hit.get("isOpenAccess"),
        "license": hit.get("license"),
    }
    print(f"== {k}: {hit.get('pubYear')} | {hit.get('title')[:110]} | PMID {hit.get('pmid')} | DOI {hit.get('doi')}")

p = D / "literature.json"
old = json.loads(p.read_text()) if p.exists() else {}
old.update(out)
p.write_text(json.dumps(old, indent=1))
