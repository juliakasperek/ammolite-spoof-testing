# Colour versus structure matching

## What I tested

I used the team's synthetic image generator to compare two ways of matching Ammolite images. One looks at colour distributions. The other looks at structural features using the team's ORB matcher.

The test used 20 generated specimens. Ten specimen identities were used to choose a cutoff for the colour method. The other ten were kept separate for testing. Similar-looking specimen pairs were kept together so one partner did not end up in the development group and the other in testing.

## Code used

- `src/colour_matcher.py` measures colour similarity with an HSV histogram.
- `src/compare_colour_structure.py` runs both matching methods on the same labelled image pairs.
- `tests/test_colour_comparison.py` checks the basic calculations and matching setup.

The existing `src/matcher.py` was not changed. The structural comparison script caches image features to avoid calculating the same features over and over.

## How the results were calculated

Pairs from the same generated specimen were treated as genuine comparisons. Pairs from different generated specimens were treated as impostor comparisons. The colour cutoff was selected using the development set only. The held-out specimen identities were used to report the final results.

The original structural cutoff was 15 matching features (ORB inliers). The colour cutoff selected on the development set was 0.29.

## Results from the saved synthetic run

- 50 same-specimen comparisons and 67 different-specimen comparisons were tested on the held-out identities.
- Structural matching: 1 of 50 genuine comparisons was rejected, and 0 of 67 different-specimen comparisons were accepted.
- Colour matching: 4 of 50 genuine comparisons were rejected, and 37 of 67 different-specimen comparisons were accepted.

The numbers came from a separate Python testing environment. They should not be described as results I personally ran on my laptop unless I repeat the tests there.

## What this means

The structural matcher worked better than this simple colour method on the team's synthetic specimens. The generator creates controlled patterns, so this result may not carry over to real Ammolite photos.

The colour method is only a baseline. It is not an authentication system or a trained AI model. These tests do not show whether someone can bypass a real camera or scanner.

## How to run the test

From the project root, with Python, NumPy and OpenCV installed:

```powershell
python src/generate_synthetic.py
python src/compare_colour_structure.py --labels data/synthetic/labels.csv
python -m unittest discover -s tests -v
```

The new output goes to `results/colour_structure/`. The saved example output is in `docs/03-test-procedures/role-c-test-data/`, with the prefix `colour_comparison_`.
