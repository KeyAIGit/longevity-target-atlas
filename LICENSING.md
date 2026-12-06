# Licensing

The atlas has three kinds of material, each under its own terms.

| What | Where | License | Commercial use |
|---|---|---|---|
| **Code**: pipelines, scripts, templates, the Space app, CI | `engine/`, `genes/*/scripts/`, `atlas_mcp/`, `site/`, `space/`, `scripts/`, `.github/` | [Apache License 2.0](LICENSE) | Yes |
| **Atlas content**: grades, verdicts, syntheses, dossier texts and PDFs, computed evidence scores, tiers, network priors, computed cards, curated trial lists, the dark-aging-genome ranking, documentation | `data/`, `genes/*/build/`, `genes/*/curated/`, `docs/`, release assets, the Hugging Face datasets | [CC BY-NC 4.0](LICENSES/CC-BY-NC-4.0.txt) | With a commercial license (below) |
| **Third-party facts and fields**: identifiers, annotations and values taken from public databases and papers | Inside the tables and dossiers, always with their source | The source's own terms (table below) | As the source allows |

## Atlas content: CC BY-NC 4.0

Academic, non-profit, educational and personal research use is free. Please cite the atlas
(see [`CITATION.cff`](CITATION.cff)) and say which release you used.

Using atlas content inside a company, in a product, a paid service, a due-diligence report or a
commercial decision process is commercial use. For that, take a commercial license: it covers use and
redistribution of the atlas content, custom dossiers on your own target list, and early access to new
releases. To ask for one, open an issue with the **Commercial license** template.

## Third-party sources

Facts from these sources stay under their own terms. The atlas cites them and redistributes only what
those terms allow.

| Source | Used for | Terms |
|---|---|---|
| [HGNC](https://www.genenames.org/about/license/) | Gene IDs, symbols, names, loci (the atlas key) | CC0 |
| [UniProtKB/Swiss-Prot](https://www.uniprot.org/help/license) | Accessions, protein length, function and disease annotations | CC BY 4.0 |
| [gnomAD v2.1.1](https://gnomad.broadinstitute.org/) | Loss-of-function constraint (LOEUF, pLI, missense Z) | Summary data released without restriction on use; cite gnomAD |
| [GTEx v8](https://gtexportal.org/) | Median gene expression across 54 tissues | Open-access data; cite the GTEx Consortium |
| [STRING v12](https://string-db.org/cgi/access) | High-confidence functional associations (combined score ≥ 700) | CC BY 4.0 |
| [Human Ageing Genomic Resources](https://genomics.senescence.info/legal.html): GenAge, DrugAge, LongevityMap, CellAge | Curated aging evidence, lifespan records | CC BY 3.0 Unported |
| [Open Genes](https://open-genes.com/) | Confidence level as one input to the evidence score; individual experiments cited in dossiers | No data licence published. The confidence level is **not** redistributed; tables record only whether a gene is listed (`opengenes_listed`) |
| [Open Targets Platform](https://platform-docs.opentargets.org/licence) | Tractability buckets | CC0 1.0 |
| [ChEMBL](https://www.ebi.ac.uk/chembl/) | Mechanism annotations, referenced by ID in dossiers | CC BY-SA 3.0; referenced, not redistributed |
| [Europe PMC](https://europepmc.org/) | Literature counts; abstracts and open-access full texts for quote checks | Abstracts and articles remain under their publishers' copyright; only short verbatim quotes with full citations appear in the atlas |
| [ClinicalTrials.gov](https://clinicaltrials.gov/about-site/terms-conditions) | Registry records of curated trials | Public registry data; see its terms |
| [openFDA](https://open.fda.gov/license/) | Drug label text (safety claims) | CC0 1.0 |
| Google Patents (searched via SerpAPI) | Patent publication numbers, assignees, titles | Bibliographic facts |

Recommended citations: HGNC asks for Seal RL et al., *Genenames.org: the HGNC and PGNC resources in 2026*,
Nucleic Acids Research. HAGR asks users to mention HAGR, for example de Magalhães JP et al., *Human Ageing
Genomic Resources: updates on key databases in ageing research*, Nucleic Acids Research 2024. For the
others, follow the citation page of each source.

## Verbatim quotes

Each quote in a dossier is short, sits next to its full citation and exists so a reader can check
the claim against the source. Quotes remain the copyright of their publishers.

## No warranty, not medical advice

The atlas is research material, provided as is, without warranty of any kind. It is not medical
advice, has not been peer-reviewed and must not guide treatment decisions.
