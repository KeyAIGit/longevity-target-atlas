"""Download the bulk public sources used to build the atlas backbone (idempotent).

Usage: python engine/fetch_backbone_sources.py [RAW_DIR]
"""
import json, os, sys, time, pathlib, zipfile, io
import requests

RAW = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "raw")
RAW.mkdir(parents=True, exist_ok=True)
S = requests.Session()
S.headers["User-Agent"] = "longevity-target-atlas/0.1 (research; contact via repository)"

FILES = {
    "hgnc_complete_set.txt": "https://storage.googleapis.com/public-download-files/hgnc/tsv/tsv/hgnc_complete_set.txt",
    "gnomad_v2.1.1_lof_by_gene.txt.gz": "https://storage.googleapis.com/gcp-public-data--gnomad/release/2.1.1/constraint/gnomad.v2.1.1.lof_metrics.by_gene.txt.bgz",
    "gtex_v8_median_tpm.gct.gz": "https://storage.googleapis.com/adult-gtex/bulk-gex/v8/rna-seq/GTEx_Analysis_2017-06-05_v8_RNASeQCv1.1.9_gene_median_tpm.gct.gz",
    "string_links.txt.gz": "https://stringdb-downloads.org/download/protein.links.v12.0/9606.protein.links.v12.0.txt.gz",
    "string_info.txt.gz": "https://stringdb-downloads.org/download/protein.info.v12.0/9606.protein.info.v12.0.txt.gz",
    "genage_human.zip": "https://genomics.senescence.info/genes/human_genes.zip",
    "genage_models.zip": "https://genomics.senescence.info/genes/models_genes.zip",
    "drugage.zip": "https://genomics.senescence.info/drugs/dataset.zip",
    "longevitymap.zip": "https://genomics.senescence.info/longevity/longevity_genes.zip",
    "cellage.zip": "https://genomics.senescence.info/cells/cellAge.zip",
}
UNIPROT = ("https://rest.uniprot.org/uniprotkb/stream?format=tsv&query=%28organism_id%3A9606%29+AND+%28reviewed%3Atrue%29"
           "&fields=accession%2Cgene_primary%2Cprotein_name%2Clength%2Ccc_function%2Ccc_disease%2Cstructure_3d%2Cxref_hgnc")


def get(url, dest, tries=6):
    for i in range(tries):
        try:
            with S.get(url, stream=True, timeout=300) as r:
                if r.status_code == 429 or r.status_code >= 500:
                    raise RuntimeError(f"HTTP {r.status_code}")
                r.raise_for_status()
                tmp = dest.with_suffix(dest.suffix + ".part")
                with open(tmp, "wb") as f:
                    for chunk in r.iter_content(1 << 20):
                        f.write(chunk)
                tmp.rename(dest)
                return
        except Exception as e:  # noqa: BLE001
            wait = 20 * (i + 1)
            print(f"  retry {i + 1} for {dest.name} in {wait}s ({e})")
            time.sleep(wait)
    raise SystemExit(f"failed: {url}")


for name, url in FILES.items():
    p = RAW / name
    if not p.exists() or p.stat().st_size < 2000:
        print("get", name)
        get(url, p)
    if p.suffix == ".zip":
        with zipfile.ZipFile(p) as z:
            z.extractall(RAW / p.stem)

# UniProt: Swiss-Prot human flat file from the FTP mirror (the REST stream is often rate-limited)
p = RAW / "uniprot_sprot_human.dat.gz"
if not p.exists() or p.stat().st_size < 100000:
    print("get uniprot (ftp)")
    get("https://ftp.uniprot.org/pub/databases/uniprot/current_release/knowledgebase/taxonomic_divisions/uniprot_sprot_human.dat.gz", p)

# Open Genes: all genes (paged list API)
p = RAW / "opengenes_genes.json"
if not p.exists():
    items, page = [], 1
    while True:
        r = S.get("https://open-genes.com/api/gene/search", params={"page": page, "pageSize": 100}, timeout=120)
        r.raise_for_status()
        d = r.json()
        items += d["items"]
        if page >= d["options"]["pagination"]["pagesTotal"]:
            break
        page += 1
    p.write_text(json.dumps(items))
    print("open genes:", len(items))
print("sources ready in", RAW)
