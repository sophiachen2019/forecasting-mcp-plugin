# Forecast model settings: choosing and comparing them

How to choose forecast settings for a reason and compare alternatives fairly. Tool-agnostic: it names the
platform's settings and result fields, not the tools that run them. The `model-experimentation` skill in this
plugin applies it with this platform's tools; other systems (ADT) vendor this file and apply it with theirs, so
edit it here.

## Ground rules for a fair comparison

- **For manual comparisons, change one thing at a time.** Use the same metric, segment, frequency, training window, holdout and selection metric. Otherwise you cannot attribute the difference to one setting. Bounded automated search may compare joint configurations; interpret those as whole configurations rather than isolated parameter effects.
- **Compare validation results, not forecasts.** A higher or smoother forecast isn't evidence of a better model. Use the validation results (holdout and rolling-origin error under the chosen `selection_metric`) and the top candidates.
- **Check what actually ran.** The backend clamps some settings. Read the effective configuration and validation to confirm the holdout and rolling windows, and read the model warnings before reporting results.
- **Set `season_length` yourself when history is short.** If the history covers fewer than two full cycles of the season length (the weekly default of 52 needs about 104 weekly points), each model shortens it by its own rule. SARIMAX needs two cycles and the boosted model one, so they end up validating with different seasonality and the comparison isn't fair. Before comparing, pick a cycle the data covers at least twice and pass the same `season_length` to every run. Base it on a pattern visible in the history, or the natural cycle for the frequency (7 for daily, 4 or 13 for weekly, 12 for monthly). Afterwards, check the model warnings and each candidate's effective season length. If they still differ from what you set, report it.
- **Don't let the test window choose and judge.** If you pick a setting (season length, training window, method) because it scored best on the holdout, that same holdout now overstates how good it is. Say so in the answer. Better, confirm the choice with a different validation window, for example by moving the training end back a few periods, before recommending it.
- **Expect small differences on small data.** With a few holdout periods, small error differences are mostly noise. Say so rather than declaring a winner.
- **Compare without publishing.** Run the candidates as experiments and save only the configuration the person picks.

## Settings guide

| Setting | Guidance |
| --- | --- |
| `method_id` | `auto_select` scores `sarimax`, `gradient_boosted_lag` and `timesfm` on the holdout and picks the best by `selection_metric`. With an explicit method, the backend still scores the other candidates, so a failing or slow candidate can delay the run. Keep the person's choice when they name one. `timesfm` requires the runtime and weights to be available in the connected deployment. A failed candidate is a failure, not a comparison. |
| `holdout_periods` | Recent periods kept back for scoring. Default is 4. The backend shrinks it to `points − 5` on short histories. Aim for about one business cycle you care about (4–13 weeks for weekly data), keeping enough history to train on. |
| `rolling_origin_windows` / `rolling_origin_stride` | Repeat the validation from several earlier cut-off points. Default is 3 windows, clamped to 1–8, with stride 1. More windows give more reliable error estimates at higher cost. Use 1 for quick checks and 3–5 when choosing between methods. |
| `selection_metric` | `smape` (default; scale-free, good across segments), `mae` and `rmse` (in units; rmse penalizes big misses), `mape` (unstable near zero), `mase` (compared with a naive forecast). Pick before looking at results, and keep it fixed. |
| `training_start_date` / `training_end_date` | Drop history from before a structural break such as a pricing change or product launch. Or set the end date to backtest "as of" an earlier date. The end date also moves the forecast origin. |
| `season_length` | Periods per seasonal cycle. When you don't set it, the backend uses the frequency's natural cycle: 7 for daily, 52 for weekly, 12 for monthly, 4 for quarterly. Set it yourself when the data has a different pattern or too little history for that cycle (for example 4 or 13 for a short weekly series). A season length the history can't support is shortened per model, and the model warnings say so (see the ground rules). |
| `lag_window` | Gradient-boosted lag only. Default is 8 past periods as features. |
| `covariates` | Driver columns in the uploaded data. Names must exist in the data, or the run fails. Not supported by TimesFM. Future covariate values are assumed, so say how they're projected if the output shows it. |
| `holiday_periods`, `covariate_strength` | Mark holiday or event periods. `covariate_strength: 0` turns drivers off. Useful as an A/B: same run with and without drivers. |
| `interval_width` | Width of the range (default 80). Changing it changes the range, not the point forecast or its accuracy. |
| `modeling_strategy: segments_rollup` + `rollup_dimension_id` | Fit each segment of one dimension and reconcile them to the direct total. Use when segment forecasts must add up to the total, or when segments behave very differently. It costs one fit per segment. The segment fits reuse the method selected for the total. |
| `reconciliation_method` | `forecast_share` (default; split the total by each segment's forecast share), `latest_actual_share`, `equal_spread`, or `none` (raw segment forecasts, not forced to add up). Any other value is rejected with an error listing the valid ones. |

On this platform's API, `rolling_origin_*`, `season_length`, `lag_window`, `covariates`, `holiday_periods`,
`covariate_strength` and `reconciliation_method` go under `parameters`.
