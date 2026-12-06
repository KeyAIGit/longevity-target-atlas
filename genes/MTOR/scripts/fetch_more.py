"""ChEMBL mechanisms, GTEx expression, openFDA label, ClinicalTrials.gov aging trials."""
import json, pathlib, requests

D = pathlib.Path(__file__).resolve().parent.parent / "data"
S = requests.Session()
S.headers["User-Agent"] = "aging-atlas-pilot/0.1 (research)"

def save(name, obj):
    (D / name).write_text(json.dumps(obj, indent=1))
    print("saved", name)

# ChEMBL: targets matching mTOR (single protein + complexes)
r = S.get("https://www.ebi.ac.uk/chembl/api/data/target/search.json",
          params={"q": "mTOR", "limit": 50}, timeout=60)
targets = r.json()["targets"]
save("chembl_targets.json", targets)
mech = {}
for t in targets:
    if t["organism"] != "Homo sapiens":
        continue
    tid = t["target_chembl_id"]
    m = S.get("https://www.ebi.ac.uk/chembl/api/data/mechanism.json",
              params={"target_chembl_id": tid, "limit": 200}, timeout=60).json()
    mech[tid] = {"pref_name": t["pref_name"], "type": t["target_type"], "mechanisms": m["mechanisms"]}
save("chembl_mechanisms.json", mech)

# molecule max phase for mechanism molecules
mols = sorted({mm["molecule_chembl_id"] for v in mech.values() for mm in v["mechanisms"]})
info = {}
for i in range(0, len(mols), 40):
    chunk = mols[i:i + 40]
    j = S.get("https://www.ebi.ac.uk/chembl/api/data/molecule.json",
              params={"molecule_chembl_id__in": ",".join(chunk), "limit": 100}, timeout=60).json()
    for m in j["molecules"]:
        info[m["molecule_chembl_id"]] = {"pref_name": m["pref_name"], "max_phase": m["max_phase"],
                                         "first_approval": m.get("first_approval"),
                                         "type": m.get("molecule_type")}
save("chembl_molecules.json", info)

# GTEx median expression
g = S.get("https://gtexportal.org/api/v2/reference/gene", params={"geneId": "MTOR"}, timeout=60).json()
save("gtex_gene.json", g)
gid = g["data"][0]["gencodeId"]
for ds in ("gtex_v8",):  # the dossier and the backbone both cite GTEx v8
    e = S.get("https://gtexportal.org/api/v2/expression/medianGeneExpression",
              params={"gencodeId": gid, "datasetId": ds}, timeout=60)
    if e.ok and e.json().get("data"):
        save(f"gtex_median_{ds}.json", e.json())

# openFDA sirolimus label
for name in ("sirolimus", "everolimus"):
    lab = S.get("https://api.fda.gov/drug/label.json",
                params={"search": f'openfda.generic_name:"{name}"', "limit": 3}, timeout=60)
    save(f"fda_label_{name}.json", lab.json())

# ClinicalTrials.gov: rapalogs x aging terms
intr = "sirolimus OR rapamycin OR everolimus OR dactolisib OR RTB101 OR BEZ235 OR RAD001"
terms = ["aging", "ageing", "longevity", "healthy aging", "immunosenescence", "older adults",
         "elderly", "frailty", "senescence", "menopause", "ovarian aging", "Alzheimer"]
seen = {}
for term in terms:
    tok = None
    while True:
        p = {"query.intr": intr, "query.term": term, "pageSize": 100,
             "fields": "NCTId,BriefTitle,OverallStatus,Phase,StartDate,PrimaryCompletionDate,LeadSponsorName,Condition,InterventionName,EnrollmentCount,PrimaryOutcome,HasResults"}
        if tok:
            p["pageToken"] = tok
        j = S.get("https://clinicaltrials.gov/api/v2/studies", params=p, timeout=60).json()
        for s in j.get("studies", []):
            nct = s["protocolSection"]["identificationModule"]["nctId"]
            seen.setdefault(nct, {"study": s, "terms": []})["terms"].append(term)
        tok = j.get("nextPageToken")
        if not tok:
            break
save("ctgov_rapalog_aging.json", seen)
print("trials:", len(seen))
