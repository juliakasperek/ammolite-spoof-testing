# Role C test results

These are saved results from separate experiments. They should not be counted as one large test.

## Synthetic tests

- `holdout_scores.csv`, `holdout_summary.csv`, `holdout_run.json`: 184 software tests on eight new synthetic specimens, run on my Windows laptop.
- `role_c_version_comparison.csv`, `role_c_version_summary.csv`, `role_c_version_run.json`: old detector versus the newer sharpness check, using 184 synthetic test conditions in a separate environment.
- `colour_comparison_scores.csv`, `colour_comparison_summary.csv`, `colour_comparison_breakdown.csv`, `colour_comparison_settings.json`: colour versus structure matching on labelled synthetic gems, including known different-gem and look-alike comparisons.

## Tests using Caitlin's real photographs

- `real_photo_inventory.csv`, `real_photo_dataset_audit.txt`: image inventory and basic measurements.
- `real_photo_variations.csv`, `real_photo_variation_summary.csv`, `real_photo_run.json`: an original real photograph compared with edited copies of that same photo.
- `possible_photo_pairs_FOR_REVIEW.csv`: visually similar photo pairs listed for optional team review.
- `microscope_labels_template.csv`: an unused template supplied for optional follow-up work.

Caitlin asked us to use the labelled synthetic dataset as the main authentication experiment. The real photographs were used as visual references and for extra image-processing tests.

The CSV and JSON files are records of the original runs, so their results should not be edited just because the software changes later.

Caitlin's original photo files are not stored in this folder.

## Photo IDs and private lookup

Files from the real-photo experiment use random IDs such as `P-XXXXXXXXXXXX` instead of the original photo names. The same ID is used across the inventory, edited-image results and review pairs. Exact duplicate files share an ID.

The separate `photo_lookup_PRIVATE.csv` file identifies which ZIP entry belongs to each ID and records its SHA-256 checksum. This lookup is confidential and must be stored outside GitHub. The team needs it, along with Caitlin's original ZIPs, to reproduce the real-photo results with the current runner.

These are coded *references*, not invented specimen labels or encrypted photographs. Older Git commits still contain the original filenames until the repository owner handles that history.
