# Project goals
- Compete to win the NFL Big Data Bowl 2027; deepen ML skills through rigorous research.
- The user is strong in data analysis, has an ML foundation, and is less familiar with football. Explain unfamiliar ML and football concepts concisely.
- Use `docs/challenge.md` for the challenge statement and `plan.md` for research direction. Verify official rules and judging criteria before making submission decisions.

# Exploratory analysis
- Put all exploratory code, including one-off data checks and prototypes, in reproducible marimo cells under `notebooks/`. Use `notebooks/data_analysis.py` unless the user specifies another notebook. Do not create standalone exploration scripts or run analysis only in the terminal.
- Use the `marimo-pair` skill to edit and run cells in the active notebook. Preserve existing work, show results alongside the code, and cite the notebook section in `FINDINGS.md` for verified facts.

# Working principles
- Favor a narrow, novel, actionable football question over unnecessary model complexity.
- Start with interpretable baselines; add complexity only when evidence supports it.
- Keep raw data unchanged and experiments reproducible. Record hypotheses, cohorts, features, validation, results, and next decisions.
- Never silently change targets, cohorts, exclusions, or evaluation splits.
- Prevent player-level leakage; assess draft-class generalization where feasible. Keep final evaluation data untouched during selection.
- Compare models on identical cohorts. Check uncertainty, repeated-measure dependence, playing opportunity, and feature reliability.
- Report negative results and limitations. Do not present observational associations as causal findings.
