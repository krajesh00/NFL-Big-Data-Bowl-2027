---
name: bdb-findings
description: >-
  Read and update the repo's FINDINGS.md of verified data facts. Use this skill
  whenever working on any NFL Big Data Bowl 2027 analytics in this repo — data
  audits, feature engineering, notebooks, or models — so verified data facts are
  never re-derived, contradicted, or silently assumed.
---

# Big Data Bowl findings discipline

This repo tracks **verified data facts** in `FINDINGS.md` (repo root). Facts have
IDs (F1, F2, …) and each cites the script or notebook that proved it.

## Before writing any analytics code

1. Read `FINDINGS.md` in full. These facts are established by direct inspection —
   do not re-derive them, contradict them from memory of the data dictionary, or
   silently assume around them.
2. Check the open issues listed there (marked "Open issue"). If your task touches
   one, resolve it or scope around it explicitly.

## While working

- Cite finding IDs where your code depends on them, e.g.
  `# peak decel derived from speed series — see F1 (a is vector magnitude)`.
- If your work depends on something the findings do not cover (a column's real
  semantics, a join, a population size), **verify it with a read-only script
  first**. Never copy a claim from `docs/data_definition.md` into code without
  checking the local CSVs — the dictionary is source documentation, not local
  truth (e.g., local CSVs use `NA` for missing values).

## After working

- Append every newly verified fact to `FINDINGS.md`: new ID, date, one-line fact,
  scope (which files/columns), evidence (script path), and consequences for
  downstream work.
- Keep entries terse and factual. Opinions and plans belong in `plan/`, not here.
- If a finding proves wrong, do not delete it: mark it `RETRACTED (see F##)` with
  the disproving evidence.
- If a finding has an unresolved question, add or update an "Open issue" line so
  the next agent sees it.

## Anti-patterns

- Re-running an audit that a finding already answers (waste; ask instead).
- Hard-coding a data fact into code without citing its finding ID.
- Letting `FINDINGS.md` drift from the code (if your experiment invalidates a
  fact, update the finding in the same change).
