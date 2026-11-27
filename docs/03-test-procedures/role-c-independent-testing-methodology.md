# Role C testing methodology

## What I was testing

I wanted to see how the image matcher and fake-image detector worked on new synthetic Ammolite images.

I checked whether the system could still recognize the correct specimen when its image changed. I also checked whether it would flag simulated screen images and images made by mixing parts of different specimens.

This was a software test only. I did not use real Ammolite pieces or a physical scanner.

## Code I used

I used the team's existing files:

- `src/generate_synthetic.py` to make the synthetic specimens
- `src/matcher.py` to compare an image with its saved reference
- `src/detector.py` to check for suspicious image patterns
- `src/spoof_tests/screen.py` for the screen simulation
- `src/spoof_tests/splice.py` for mixing images

I used my separate `role_c_holdout_test.py` script to run the extra tests and save the results. I did not change the team's matcher or detector.

## Test setup

I ran the tests on my Windows laptop using Python 3.14.10, OpenCV 5.0.0 and NumPy 2.5.4. The libraries were installed in a separate Python environment inside the project folder.

I generated 8 new synthetic specimens using seed `20261127`. Each image was 768 by 768 pixels. The generator made four pairs of similar-looking specimens, with six images per specimen.

These specimens were new for this run, but the code used the same generator as the team's original dataset. This means the results are still limited to synthetic images.

I tested 184 images in total:

- 48 original images and normal variations (lighting, angle, rotation, crop and focus)
- 32 genuine images processed with different JPEG quality settings
- 24 simulated screen images
- 24 simulated screen images with extra blur
- 24 simulated screen images with JPEG compression
- 16 images made by mixing parts of two specimens
- 16 mixed images with JPEG compression

The screen tests used three strength settings: 0.2, 0.5 and 1.0. The blurred images used Gaussian blur with a sigma of 1.7. The normal JPEG tests used quality settings of 95, 85, 70 and 50. The combined JPEG tests used quality 80.

For the JPEG tests, the image pixels were compressed and decoded, then saved as PNG files for testing. This checks how the changed pixels affect the detector, not how it handles JPEG file metadata.

## How I ran the tests

1. I generated the eight specimens and their labelled images.
2. I used the reference image for each specimen as the saved image the matcher would compare against.
3. I created the extra JPEG, screen, blur and mixed-image versions.
4. I ran each image through the existing matcher. It accepts a match when it gets at least 15 matching structural features (ORB inliers).
5. I ran the same image through the detector. The detector checks for screen patterns, JPEG-related changes and image seams.
6. I recorded whether the matcher accepted it and whether the detector flagged it.
7. I counted an image as accepted by the combined system only if the matcher accepted it and the detector did not flag it.

I kept the existing limits: screen score over 50, JPEG score over 1.10 and seam score over 17 would cause an alert. I did not change the limits based on my results.

## Results from my laptop

Normal images and variations:
- 48 tested
- 0 flagged by the detector
- 48 accepted by the combined system

Genuine images with JPEG compression:
- 32 tested
- 24 flagged by the detector
- 8 accepted by the combined system
- All images at JPEG quality 95 passed. All images at quality 85, 70 and 50 were flagged.

Basic screen simulations:
- 24 tested
- 24 flagged by the detector
- 0 accepted by the combined system

Screen simulations with added blur:
- 24 tested
- 4 flagged by the detector
- 10 accepted by the combined system

Screen simulations with JPEG compression:
- 24 tested
- 24 flagged by the detector
- 0 accepted by the combined system

Mixed images from two specimens:
- 16 tested
- 12 flagged by the detector
- 4 accepted by the combined system

Mixed images with JPEG compression:
- 16 tested
- 16 flagged by the detector
- 0 accepted by the combined system

The numbers above come from `holdout_scores.csv` and `holdout_summary.csv` generated on my laptop. I checked the counts in the individual rows against the summary file.

## What I noticed

The detector flagged every basic screen simulation. But once I added blur, it only flagged 4 of the 24 images. The matcher accepted 14 of the 24 blurred screen images. After the detector checked them, 10 were still accepted by the system.

The detector also flagged 24 genuine images after JPEG compression. This is worth checking because real cameras and image uploads often use JPEG compression. In this test, a correctly labelled specimen could be rejected because its image had been compressed.

The image-splicing results also need more testing. Four mixed images passed both checks.

I don't think we should change the detector thresholds yet. We need more test images first so we can check whether a change actually helps without making genuine images harder to accept.

## Limits of this test

All the images came from a synthetic generator. I did not test real Ammolite photographs, real screen replays or physical counterfeits.

Eight of the genuine tests compared a reference image with itself. Those cases are easier than comparing two separate photographs of the same specimen.

The screen and splice labels describe the changes that the script made. They don't prove an actual security attack happened. Also, this run did not include a separate set of tests where one completely different specimen tries to match another specimen's saved reference. So I cannot calculate a proper different-specimen false acceptance rate from these 184 cases.

These results show how the current software behaved in this test. They do not prove whether a real Ammolite reader is secure.

## How to repeat the test

From the main project folder in PowerShell, with the same libraries already installed in `.venv`, run:

```powershell
.\.venv\Scripts\python.exe role_c_holdout_test.py --generate --seed 20261127 --gems 8
```

Do not use `--generate` again in the same output folder if the images already exist. To rerun on the existing images, use:

```powershell
.\.venv\Scripts\python.exe role_c_holdout_test.py --gems 8
```

The test saves three files under `results/role_c_holdout/`:

- `holdout_scores.csv`: the result for each image
- `holdout_summary.csv`: the totals for each test type
- `holdout_run.json`: the settings and software version used

## What I want to test next

I want to repeat this with more specimens and other random seeds to check whether the results stay similar. I also want to test images of completely different specimens against each other's references.

After that, I want to try genuine JPEG photos from a camera and, if possible, real photos of a screen. This would help check whether the same issues happen outside the synthetic images.
