"""Small Google Patents landscape for mTOR x aging via SerpAPI (free-plan friendly: few queries)."""
import json, os, pathlib, requests

D = pathlib.Path(__file__).resolve().parent.parent / "data"
KEY = os.environ["SERPAPI_KEY"]  # free-plan key; never commit it
QUERIES = {
    "mtorc1_selective_aging": '("mTORC1 selective" OR "selective mTORC1") (aging OR ageing OR longevity OR "age-related")',
    "torc1_immune_elderly": '(TORC1 OR mTOR) inhibitor (elderly OR "older adults") ("immune function" OR vaccine OR "respiratory tract infection")',
    "rapamycin_intermittent_longevity": '(rapamycin OR sirolimus OR rapalog) (intermittent OR weekly) (longevity OR lifespan OR healthspan OR "aging")',
    "rapamycin_ovarian_aging": '(rapamycin OR sirolimus OR "mTOR inhibitor") ("ovarian aging" OR menopause OR "ovarian reserve")',
}
out = {}
for k, q in QUERIES.items():
    r = requests.get("https://serpapi.com/search.json", params={
        "engine": "google_patents", "q": q, "num": 20, "after": "priority:20100101", "api_key": KEY}, timeout=90)
    j = r.json()
    out[k] = {"query": q, "total": j.get("search_information", {}).get("total_results"),
              "results": [{f: x.get(f) for f in ("title", "publication_number", "assignee", "inventor",
                                                    "priority_date", "filing_date", "grant_date",
                                                    "publication_date", "snippet", "patent_link")}
                          for x in j.get("organic_results", [])],
              "error": j.get("error")}
    print(k, "total:", out[k]["total"], "err:", out[k]["error"])
    for x in out[k]["results"][:12]:
        print("   ", x["publication_number"], "|", (x["assignee"] or "")[:40], "|", x["priority_date"], "|", (x["title"] or "")[:90])
(D / "patents.json").write_text(json.dumps(out, indent=1))
