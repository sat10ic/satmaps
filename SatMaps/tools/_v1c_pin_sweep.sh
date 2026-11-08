#!/usr/bin/env bash
# Sweep for pinned copies of the strings the V1-C comprehension pass changed.
# Run from SatMaps/. Prints file:line for every pin outside archive/backup paths.
set -u
cd "$(dirname "$0")/.."

STRINGS=(
  "Above 50 DMA"
  "Market breadth energy"
  "net breadth"
  "Open-position risk / max cap"
  "Surveillance feed"
  "E3 retest entry at"
  "E1 entry above"
  "E2 strong-close entry"
  "Retest buy price"
  "left out ("
  "no group 1"
  "Rule tree"
  "validator found"
  "observed, not validated"
  "5 sessions · provisional"
)

for s in "${STRINGS[@]}"; do
  echo "### $s"
  grep -rn --include=*.cjs --include=*.js --include=*.py --include=*.json --include=*.md -- "$s" \
    tools/ design/ ui/ 2>/dev/null \
    | grep -viE "archive|\.bak|__pycache__|node_modules|/staging/|/audit/" \
    | head -10
  echo
done
