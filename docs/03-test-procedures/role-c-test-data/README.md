# Role C test results

These are saved results from separate experiments. They should not be counted as one large test.

## Synthetic tests

- `holdout_scores.csv`, `holdout_summary.csv`, `holdout_run.json`: 184 software tests on eight new synthetic specimens, run on my Windows laptop.
- `role_c_version_comparison.csv`, `role_c_version_summary.csv`, `role_c_version_run.json`: old detector versus the newer sharpness check, using 184 synthetic test conditions in a separate environment.
- `colour_comparison_scores.csv`, `colour_comparison_summary.csv`, `colour_comparison_breakdown.csv`, `colour_comparison_settings.json`: colour versus structure matching on labelled synthetic gems, including known different-gem and look-alike comparisons.

## Tests using Caitlin's real photographs

- `real_photo_inventory.csv`, `real_photo_dataset_audit.txt`: image inventory and basic measurements.
- `real_photo_variations.csv`, `real_photo_variation_summary.csv`, `real_photo_run.json`: an original real photograph compared with edited copies of that same photo.
- `possible_photo_pairs_FOR_REVIEW.csv`: visually similar photographs for manual review, not verified same-stone pairs.
- `microscope_labels_template.csv`: an optional template for future specimen information.

Caitlin asked us to use the labelled synthetic dataset as the main authentication experiment. The real photographs were used as visual references and for extra image-processing tests.

The CSV and JSON files are records of the original runs, so their results should not be edited just because the software changes later.

Caitlin's original photo files are not stored in this folder.
