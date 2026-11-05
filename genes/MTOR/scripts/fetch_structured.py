"""Fetch structured MTOR data from public APIs into data/*.json."""
import json, time, pathlib, requests

D = pathlib.Path(__file__).resolve().parent.parent / "data"
D.mkdir(exist_ok=True)
S = requests.Session()
S.headers["User-Agent"] = "aging-atlas-pilot/0.1 (research)"

def save(name, obj):
    (D / name).write_text(json.dumps(obj, indent=1))
    print("saved", name)

# 1. NCBI Gene
r = S.get("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi",
          params={"db": "gene", "id": "2475", "retmode": "json"}, timeout=30)
save("ncbi_gene.json", r.json())

# 2. UniProt
r = S.get("https://rest.uniprot.org/uniprotkb/P42345.json", timeout=60)
save("uniprot.json", r.json())

# 3. gnomAD constraint
q = """query { gene(gene_symbol: "MTOR", reference_genome: GRCh38) {
  gene_id symbol chrom start stop
  gnomad_constraint { exp_lof obs_lof oe_lof oe_lof_lower oe_lof_upper pli lof_z mis_z oe_mis oe_mis_upper syn_z }
} }"""
r = S.post("https://gnomad.broadinstitute.org/api", json={"query": q}, timeout=60)
save("gnomad.json", r.json())

# 4. Open Targets target info
ot_q = """query t($id:String!){ target(ensemblId:$id){
  id approvedSymbol approvedName biotype
  tractability { label modality value }
  safetyLiabilities { event effects { direction dosing } biosamples { tissueLabel } datasource literature }
  geneticConstraint { constraintType oe oeLower oeUpper score }
  drugAndClinicalCandidates { count rows { maxClinicalStage drug { id name drugType maximumClinicalStage } } }
} }"""
r = S.post("https://api.platform.opentargets.org/api/v4/graphql",
           json={"query": ot_q, "variables": {"id": "ENSG00000198793"}}, timeout=60)
save("opentargets_target.json", r.json())
