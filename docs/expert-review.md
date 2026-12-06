# Expert review

Every dossier is drafted with AI assistance and stays marked **expert review pending** until at
least one researcher who works on the target has reviewed it. Reviews are public, credited and
versioned: a reviewed dossier lists its reviewers, and every change they prompt is recorded in its
changelog with the claim IDs involved.

## How to review

Open an [expert review](https://github.com/KeyAIGit/longevity-target-atlas/issues/new?template=expert-review.yml)
issue, or send a [correction](https://github.com/KeyAIGit/longevity-target-atlas/issues/new?template=correction.yml)
for a single claim. Reading the PDF takes about an hour; a full review, two to three.

## What to check

1. **Claims against sources.** Each claim names its source, and many carry a verbatim quote that the
   build has already matched against the abstract, full text or label. The question for a reviewer is
   whether the statement is a fair reading of the source, not whether the quote exists.
2. **Grades against the protocol.** Each of the six grades must follow the rules in
   [grading-protocol.md](grading-protocol.md) and name its basis. Disagreements are most useful with
   the study that should move the grade.
3. **Omissions.** Missing studies, trials, safety signals or programmes, especially negative results.
4. **Verdict.** Whether the one-sentence verdict and its confidence follow from the evidence.

## What happens next

Accepted changes go into the curated inputs of the gene pack (`genes/<SYMBOL>/`). The next release
rebuilds the dossier, re-checks every quote and records the change. Once a dossier has a completed
review, its cover changes from "expert review pending" to the reviewers' names and the review date.
Reviewers who ask for credit are also listed in `CITATION.cff` for that release.
