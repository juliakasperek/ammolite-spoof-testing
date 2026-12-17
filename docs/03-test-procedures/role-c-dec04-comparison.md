# Role C - Comparing the old and new detector

## What I wanted to check

Julia added a sharpness check to the scanner. If an image is too blurry, the scanner now asks for a retake.

I wanted to see if that change helped with the blurred screen images I tested in November. I also wanted to check if it caused any problems for normal images.

I kept the old matcher score limit of 15 and the new sharpness limit of 7. I did not change Julia's code or adjust the limits.

## How I tested it

I used 8 generated specimens with seed 20261127. Each specimen had a saved reference image.

I ran the same 184 image conditions we used in the earlier Role C test. These included normal image changes, JPEG compression, screen simulations, extra blur, and image splicing.

I used the same test images and matcher results for the before-and-after comparison. The old version accepted an image if the matcher accepted it and the detector did not flag it.

The new version checks sharpness first. If the sharpness score is below 7, the answer is "retake." Otherwise the matcher and detector make the usual accept or reject decision.

I saved the result for every image and made a separate summary file.

The comparison was run with OpenCV 4.13.0. My earlier Windows laptop run used OpenCV 5.0.0, so its original count for one test was slightly different. I am not mixing those two runs in the comparison.

## Results

Normal images and variations:
- 48 tested
- Old version accepted 48
- New version accepted 41 and asked for 7 retakes
- All 7 retakes were from the focus (blurry) variation

Normal JPEG-compressed images:
- 32 tested
- Both versions accepted 8 and rejected 24
- The JPEG false alarm problem is still there

Basic screen simulations:
- 24 tested
- Neither version accepted any
- The new version asked for 12 retakes and rejected the other 12

Screen simulations with extra blur:
- 24 tested
- Old version accepted 9
- New version accepted 0 and asked for 24 retakes
- This stops the blurred simulations from being accepted in this test, but it does not prove the images are fake

Screen simulations with JPEG compression:
- 24 tested
- Neither version accepted any
- The new version asked for 12 retakes and rejected 12

Spliced images:
- 16 tested
- Both versions accepted 4 and rejected 12
- The sharpness check did not change these results

Spliced images with JPEG compression:
- 16 tested
- Both versions rejected all 16

## What I noticed

The sharpness check helped with the blurred screen simulations. None of those images were accepted by the updated system.

There is a trade-off. Seven genuine images that passed before now require another photo. Those were the generated out-of-focus images.

The JPEG problem is still there. The detector rejected 24 genuine images after compression. It also still accepted four spliced images.

A retake is different from catching a fake. The new check mainly stops the system from making a decision on a blurry photo.

## Limits

This was tested with synthetic images, not real Ammolite specimens or real photos of a phone screen.

This 184-case comparison did not test different-specimen matching. That was checked separately in the later colour-versus-structure experiment.

The results also depend on the OpenCV version. More images and real camera examples would be useful before choosing new limits.

## Files

- `role_c_version_comparison.csv` has the result for each image.
- `role_c_version_summary.csv` has totals for each type of image.
- `role_c_version_run.json` records the test setup.

The script used for the comparison is `role_c_compare_versions.py` in the main project folder.

## How to repeat it

With Python and the project's libraries installed, run these commands from the main repository folder:

```powershell
python role_c_holdout_test.py --generate --seed 20261127 --gems 8 --output results/role_c_retest
python role_c_compare_versions.py --input results/role_c_retest/holdout_scores.csv
```

Use a fresh output folder if `results/role_c_retest` already contains generated images. Do not add `--generate` to a folder with existing images.

The scripts save the new comparison files in `results/role_c_retest`.
