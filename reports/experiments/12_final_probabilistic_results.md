# Price distributions and event detection

P09 pinball losses at 5/10/25/50/75/90/95% were 3.812, 6.465, 11.010, 14.698, 13.036, 7.304 and 4.495 EUR/MWh. Mean loss was 8.688. Rearrangement removed crossings on 61.68% of rows, leaving zero. Observations fell below the corrected median 59.97% of the time.

|Nominal|Ordered coverage|Frozen calibrated coverage|Calibrated width|Calibrated score|
|---|---:|---:|---:|---:|
|50%|58.88%|53.08%|53.79|95.40|
|80%|76.82%|78.01%|90.54|137.43|
|90%|87.53%|90.40%|119.27|165.35|

Chronological offsets remained fixed. Monthly 90% coverage ranged from 81.85% to 96.64%, horizon coverage from 78.08% to 100% including sparse clock-change horizons, and negative-hour coverage was 58.68%. None of the 15 hours over 355 fell inside. At 168-hour blocks only the 50% score improvement clearly excluded zero (0.78 [0.37,1.18]). The 80% and 90% improvements were 0.26 [−0.04,0.58] and 0.78 [−0.79,2.48].

At threshold .039899 the negative classifier caught 281 hours with 290 false alarms, missed 295 and correctly rejected 7894. It detected 52 of 104 episodes, including two of five isolated events. Average precision .543 exceeded constant-frequency .066 and Brier loss fell from .06368 to .04864. Log loss was .21354. At frozen 396.655 and 560.342 cutoffs only 11 and one hours qualified. Models detected one of seven and zero of one episodes. Average precision .032 and .0087 and 64 and one false alarms undermine practical use despite AUROC .897 and .987. The latter classifier used the frozen .5 fallback.

[Quantiles](final_quantiles.csv) · [Raw and calibrated slices](final_test_calibration.csv) · [Classification](final_test_classification.csv) · Events (local research archive) · Coverage (local research archive)
