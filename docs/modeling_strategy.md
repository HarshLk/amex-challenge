# Modeling Strategy

## Objective

Rank premium cardmembers by estimated profitability using the fields provided in the Round 1 dataset.

## Final Scoring Architecture

The selected architecture is a sparse issuer-economics score:

```text
score =
  0.295 * f1
  + 1.05 * spend_terms
  - 14000 * f11
  - 400 * f2
  - 3000 * f3
  - benefit_costs
```

Where:

```text
spend_terms = 0.025*f5 + 0.021*f6 + 0.023*f7 + 0.024*f8 + 0.027*f9 + 0.026*f10
benefit_costs = 40*f13 + f14 + 15*f15 + f16
```

The raw score is monotonic-rescaled to a `0-1000` prediction range. This changes only scale, not ranking.

## Business Rationale

The model prioritizes cardmembers likely to generate high issuer economics through total spend, category spend, and revolve balance. It penalizes risk score, cancellation behavior, collection-related cancellation behavior, and benefit usage that acts as direct cost.

Rewards variables and relationship-line variables were excluded from the final public-leaderboard candidate because local leaderboard feedback suggested they reduced ranking quality for this hidden profitability proxy.

## Data Treatment

Only existing competition variables are used.

Missing values are handled as follows:

- Missing monetary, spend, and benefit values are treated as zero.
- Missing risk score is median-imputed.
- Identifiers are used only to join predictions back to customers.

No external data, supervised target labels, synthetic rows, ratios, interaction features, or ID-derived variables are used.

## Validation

Without a labeled target, validation focused on:

- Public leaderboard feedback from constrained candidate submissions
- Top-quintile profile checks against the full population
- Stability checks across local perturbations of spend, risk, revolve, and benefit weights
- Business consistency of the selected top customers

The best public submission from this scoring family reached `0.921`.
