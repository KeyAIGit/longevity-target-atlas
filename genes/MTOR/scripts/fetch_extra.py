"""Inputs the figures and the quote check need beyond fetch_structured/fetch_more/fetch_lit:
the Open Genes MTOR record, the DrugAge table and three open-access full texts.

Run after fetch_lit.py (full texts are located through the PMCIDs it stores).
"""
import io, json, pathlib, zipfile
import requests

D = pathlib.Path(__file__).resolve().parent.parent / "data"
D.mkdir(exist_ok=True)
S = requests.Session()
S.headers["User-Agent"] = "longevity-target-atlas/0.1 (research)"


def get(url, **kw):
    for attempt in range(5):
        try:
            r = S.get(url, timeout=120, **kw)
            r.raise_for_status()
            return r
        except Exception as e:  # noqa: BLE001
            print(f"  retry {attempt + 1}: {url} ({e})")
    raise SystemExit(f"failed: {url}")


# Open Genes record for MTOR (lifespan experiments used in Figure 2)
og = get("https://open-genes.com/api/gene/MTOR").json()
(D / "opengenes_mtor.json").write_text(json.dumps(og, indent=1))
print("saved opengenes_mtor.json")

# DrugAge (HAGR), build 5: rapalog lifespan records for Figures 2 and 3
z = zipfile.ZipFile(io.BytesIO(get("https://genomics.senescence.info/drugs/dataset.zip").content))
(D / "drugage").mkdir(exist_ok=True)
z.extractall(D / "drugage")
print("saved drugage/", sorted(z.namelist()))

# Open-access full texts used to verify quotes that are not in an abstract
L = json.load(open(D / "literature.json"))
FULLTEXT = {"pearl2025": "pearl_full.xml", "kaeberlein2023": "kaeberlein2023_full.xml", "mr_druggable": "mr_druggable.xml"}
for key, name in FULLTEXT.items():
    pmcid = (L.get(key) or {}).get("pmcid")
    if not pmcid:
        raise SystemExit(f"no PMCID for {key}; run fetch_lit.py first")
    xml = get(f"https://www.ebi.ac.uk/europepmc/webservices/rest/{pmcid}/fullTextXML").text
    (D / name).write_text(xml)
    print(f"saved {name} ({pmcid}, {len(xml)} chars)")
