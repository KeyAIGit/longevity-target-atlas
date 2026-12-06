# Grading protocol (v0.1)

Every gene dossier scores six dimensions with the same letter scale. Grades are
judgments over cited evidence; each one must name its basis in the dossier text.

## Scale

| Grade | Meaning |
|---|---|
| A | Direction-consistent evidence replicated by at least two independent groups or sites in relevant systems; for druggability, approved drugs act on the target |
| B | Consistent evidence from at least one well-designed study, or several small ones; minor inconsistencies |
| C | Suggestive, indirect, small or mixed evidence |
| D | Absent, or contradicted by better evidence |

Use `open` when the key study is reported but not yet verifiable (for example, announced but unpublished).

## Dimensions

1. **Lifespan evidence in model organisms** — genetic or pharmacological modulation and lifespan or healthspan, yeast to mammals; weight replication, mammalian data and late-life start.
2. **Human genetic support** — longevity variant associations, Mendelian randomization, natural loss- or gain-of-function, constraint. Pathway-level signals count as indirect.
3. **Human interventional evidence** — randomized or controlled human studies on aging-relevant outcomes; record failures with their cause.
4. **Druggability** — approved and clinical agents, ligandability, modality fit, delivery.
5. **Safety at the doses that matter for aging** — separate disease-dose labels from geroprotective-dose data; grade the realistic regimen.
6. **Commercial attractiveness** — patent position, pricing power, entry indications, competition.

## Verdict

One sentence plus a confidence level (high, moderate or low) and two short lists:
what would raise the grade and what would lower it.

## Claim records

Each factual statement in the dossier is a record in `<SYMBOL>_dossier_<version>.json`:
`id, section, statement, source{type, pmid|doi|url|dataset, version, accessed}, quote?, quote_verified?`,
plus optional `species, intervention, direction, effect, grade`.

- A `quote` must be verbatim from the source abstract, open-access full text or label; the build
  checks it by exact substring match after whitespace and inline-markup normalization. Release
  requires every quote to verify.
- Numbers taken from databases are recomputed by script from downloaded files, not transcribed.
- Budgets and timelines in "next experiments" are labeled order-of-magnitude estimates.

## Backbone evidence score (all genes)

`score = GenAge human [0.5 + 3·human_link + 2·mammal + 1·model + 0.5·cell + 0.5·(functional|upstream|downstream)]
+ Open Genes confidence [highest 4, high 3, moderate 2, low 1, lowest 0.5]
+ 1·LongevityMap significant + 0.5·CellAge`

Tier 1: score ≥ 3.5 · Tier 2: score > 0 · Tier 3: 0.

Open Genes publishes no data licence, so its confidence level enters the score but is not
redistributed; the tables record only whether a gene is listed in Open Genes (`opengenes_listed`).

Network prior: hypergeometric enrichment of Tier-1 genes among STRING v12 partners
(combined score ≥ 700), reported as −log10 p. "Dark aging genome": Tier-3 genes with ≥ 5
high-confidence partners, ≥ 3 of them Tier-1, and ≤ 25 aging papers in Europe PMC, ranked by network
prior. A gene whose literature count could not be retrieved gets no rank rather than a count of zero.
