# Error propagation

The matched LightGBM MAE was 24.50 with P03, 25.01 with P08 predictions, 16.51 with retrospective operator inputs and 16.41 with realized oracle inputs. The oracle is an information diagnostic and does not establish an achievable error bound.

[Absolute-error associations](propagation.csv) between predicted fundamental and price errors were 0.076 for demand, 0.322 for wind, 0.005 for solar, 0.370 for residual load and 0.347 for penetration. P08 price MAE rose from 14.93 to 42.58 across the lowest and highest residual-error quartiles. Operator residual MAE was 2,595 MW vs 7,863 MW for OOF predictions, despite worse operator demand MAE. Better upstream performance did not translate uniformly across components. Common weather, volatility and different information timing could explain some of these relationships.

[Controlled sensitivity](price_sensitivity.csv) resamples joint signed training errors for load, wind and solar in complete local days matched by duration. Ten draws per multiplier perturb only validation predictions. Preserve within-day covariance, floor generation at zero and perturbed demand at the training prediction minimum. Recompute derived P09 features. Mean price MAE changes were +0.028, +0.327 and +1.411 EUR/MWh at 0.25, 0.5 and 1.0 times resampled errors. These artificial shocks preserve neither seasonal alignment nor multi-day dependence. They are excluded from the observed dataset and model selection.

Propagation (local research archive)
