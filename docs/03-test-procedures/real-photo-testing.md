# Role C: Testing Caitlin's real Ammolite photos

## Why I did this test

Caitlin asked us to test the labelled synthetic dataset first and use the real Ammolite photographs as visual references. The synthetic images are our main way of checking whether a matcher recognizes the same generated gem and tells different gems apart.

I used Caitlin's photos for a separate check. I wanted to see how the colour and structural matching methods handled ordinary changes to a real Ammolite photograph.

## Photos used

Caitlin shared 413 close-up photos in Ammolite Texture and 29 microscope photos in Texture. Four files appeared in both folders, leaving 438 unique photos.

I checked the image size, feature counts, sharpness, and JPEG-related scores for all 438. I then selected 49 photos for the editing test: 25 unique microscope photos and 24 general close-ups. The script used random seed `20261211` for the selection.

## How I tested the photos

For each of the 49 selected photos, I made six edited versions:

1. Reduced brightness to 70%.
2. Increased brightness to 130%.
3. Shifted colour hue by 12 OpenCV units.
4. Rotated the image by 8 degrees.
5. Applied JPEG compression at quality 85 and decoded it.
6. Added Gaussian blur with sigma 1.5.

That gave 294 comparisons. Each edited photo was compared with its original. Since the script made the edits, we know which original photo each edited version came from.

I used the colour histogram matcher and the team's grayscale ORB structural matcher. I kept the earlier synthetic cutoffs of 0.29 for colour and 15 for ORB to compare the outcomes. I did not tune those numbers on the real photos.

I also checked some microscope photos against one another to find visually similar pairs for the team to look at. Those pairs were not used to measure identification accuracy.

## Results

The structural matcher accepted 293 out of 294 edited-photo comparisons. It usually recognized the edited copy of the original photo under the conditions tested.

For the 25 microscope photos with changed colours:

- Structural matcher: 24 of 25 accepted.
- Colour matcher: 11 of 25 accepted.

This suggests that the structural matcher handled colour changes better than this simple colour method in our test.

I also checked the existing detector limits against the 438 unique photographs:

- 91 photos scored below the sharpness limit of 7.
- 436 photos scored above the JPEG-artifact limit of 1.10.

Those limits were chosen using synthetic images. This does not mean Caitlin's photos are fake. It means those limits would need more testing before being used with normal camera photographs.

A few microscope photos had strong structural matches, including `Blue-5x.jpg` and `Blue-5x-2.jpg`, as well as some purple 10x/20x pairs. I saved these for manual review, not as confirmed photos of the same physical stone.

## What this tells us

The synthetic dataset stays our main authentication experiment, just as Caitlin requested. It has labelled specimens and multiple variations of each generated gem.

The real-photo test answers a different question: can our software still match a photograph after it has been edited? It does not tell us whether a separately captured photo would correctly identify the same physical stone. That would need multiple captures with known specimen identities.

I did not train an AI model, test physical counterfeits, or measure real-stone false acceptance and rejection rates.

## Files saved

- `real_photo_inventory.csv`: photo inventory and basic image measurements.
- `real_photo_variations.csv`: results from all 294 edited-photo comparisons.
- `real_photo_variation_summary.csv`: results grouped by photo type and edit.
- `possible_photo_pairs_FOR_REVIEW.csv`: visually similar microscope photos to review manually.
- `real_photo_run.json`: test settings and software versions.
- `real_photo_dataset_audit.txt`: basic photo inventory notes.

The script `run_real_photo_tests.py` reads Caitlin's ZIP files. It does not change or upload her original photographs.

## Next step

Use the labelled synthetic results as the main evidence for Caitlin. Use the real-photo results as extra evidence about image quality, colour changes, and structural matching on actual Ammolite textures. If more verified captures of real stones become available later, we can test real-stone identification separately.
