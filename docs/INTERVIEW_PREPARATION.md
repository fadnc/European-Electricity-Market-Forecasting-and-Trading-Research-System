# Interview preparation

## Why use delivery and origin separately?

A local day can contain 23 or 25 hours. Define one Berlin origin on the previous date at 11:00 and index each elapsed delivery interval in UTC. A 24-hour delivery lag may end after issuance. Require end plus the assumed three hours before origin, including for labels. This still cannot prove archive publication time.

## Why did the cascade hypothesis fail?

The downstream model needs chronological out-of-fold forecasts to reproduce upstream errors. Using actual delivery fundamentals would leak information. Holding the expanding window fixed, P03 minus P09 MAE changed from −0.379 in validation to +0.736 EUR/MWh in test. The paired weekly-block interval [−0.127, 1.602] includes zero. Comparing P09 with the champion changes the training window as well. No consistent causal or predictive advantage follows.

## What do the metrics measure?

MAE is mean absolute error. Skill equals one minus candidate MAE divided by reference MAE. Paired circular resampling keeps the same contiguous time indices for both losses. Pinball loss for residual u uses max(q u, (q−1) u). Sorting removes crossing and frozen chronological offsets adjust interval endpoints. Annual coverage can conceal poor performance conditional on negative prices. Average precision reflects the concentration of rare positives among ranked alerts.

## How does scheduling work?

Minimize the sum of hourly power times forecast cost subject to daily energy equality and a per-hour cap. Each period lasts one hour. Moving energy from a more expensive hour to a cheaper unfilled one reduces cost, proving the sorted allocation rule. The risk variant adds a fixed multiplier times marginal interval width. Marginal intervals do not encode joint price paths. Settlement uses outcomes only after scheduling.

## What makes the service auditable?

Hash checks precede loading trusted binaries. A strict feature schema rejects reordered, missing or invalid inputs. Read-only replay needs no model deserialization. The assistant compares rendered claims with structured evidence, but shared tool errors and intent ambiguity still require targeted tests.
