# Project goals
- Compete to win the NFL Big Data Bowl 2027; deepen ML skills through rigorous research.
- The user is strong in data analysis, has an ML foundation, and is less familiar with football. Explain unfamiliar ML and football concepts concisely.
- Use `docs/challenge.md` for the challenge statement and `plan.md` for research direction. Verify official rules and judging criteria before making submission decisions.

# Working principles
- Favor a narrow, novel, actionable football question over unnecessary model complexity.
- Start with interpretable baselines; add complexity only when evidence supports it.
- Keep raw data unchanged and experiments reproducible. Record hypotheses, cohorts, features, validation, results, and next decisions.
- Never silently change targets, cohorts, exclusions, or evaluation splits.
- Prevent player-level leakage; assess draft-class generalization where feasible. Keep final evaluation data untouched during selection.
- Compare models on identical cohorts. Check uncertainty, repeated-measure dependence, playing opportunity, and feature reliability.
- Report negative results and limitations. Do not present observational associations as causal findings.
- For speed metrics in visuals/analyses, use mph as the base display unit (convert from yd/s on the fly: `mph = s * (3600 / 1760)`); do not relabel stored yd/s data as mph.
