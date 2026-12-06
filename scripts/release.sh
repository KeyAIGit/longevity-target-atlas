#!/usr/bin/env bash
# Rebuild the whole atlas release from public sources, then assemble dist/.
# Usage: bash scripts/release.sh [TAG]
set -euo pipefail
TAG="${1:-v0.1.0}"
cd "$(dirname "$0")/.."
ROOT="$(pwd)"
TMP="$(mktemp -d)"

echo "== backbone"
python engine/fetch_backbone_sources.py raw
python engine/build_backbone.py raw build/backbone
python engine/aging_literature.py build/backbone 800
python engine/aging_literature.py build/backbone 800  # second pass retries any count that timed out

for pack in genes/*/; do
  gene="$(basename "$pack")"
  echo "== dossier pack $gene"
  (
    cd "$pack"
    python scripts/fetch_structured.py
    python scripts/fetch_more.py
    python scripts/fetch_lit.py
    python scripts/fetch_extra.py
    python scripts/figures.py
    # Re-check every claim and quote against today's sources. The curated JSON stays the release
    # version; a difference is reported, never silently shipped.
    dossier="$(ls build/*_dossier_v*.json)"
    cp "$dossier" "$TMP/$gene.json"
    python scripts/build_claims.py
    if cmp -s "$dossier" "$TMP/$gene.json"; then
      echo "claims for $gene reproduce exactly from today's sources"
    else
      echo "::warning::claims for $gene differ when rebuilt from today's sources; the release keeps the curated version"
      diff <(python -m json.tool "$TMP/$gene.json") <(python -m json.tool "$dossier") | head -40 || true
      cp "$TMP/$gene.json" "$dossier"
    fi
    python scripts/build_pdf.py
  )
  for j in "$pack"build/*_dossier_v*.json; do
    python engine/render_dossier_md.py "$j" "${j%.json}.md"
  done
done

echo "== release $TAG"
python engine/build_release.py --tag "$TAG"
rm -rf "$TMP"
