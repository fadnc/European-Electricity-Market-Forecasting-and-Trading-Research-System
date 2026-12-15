# DE-LU delivery resolution

January through September had 6551 local delivery hours (MAE 26.08, RMSE 38.52 EUR/MWh). October through December had 2209 (28.04, 39.34). Each late hour uses four equal-duration prices with equal weights, consistent with flat consumption. UTC keys preserve the autumn repeat.

Across 8836 quarters the flat hourly forecast had MAE 29.25 and RMSE 41.27. This measures resolution mismatch. No native model was fitted. Mean hourly minima and maxima were 83.14 and 103.78 EUR/MWh. Mean within-hour sample SD was 9.13, mean range 20.65 and largest range 264.84. Positive hourly means hid 16 negative quarters. Means at or below 355 hid 14 quarters above that level. Season, demand and price dynamics also changed, preventing causal attribution.

Resolution diagnostics (local research archive) · Hourly detail in local artifacts/phase4/native.parquet.
