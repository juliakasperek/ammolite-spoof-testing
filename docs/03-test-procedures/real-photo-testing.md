# Role C: Testing the real Ammolite photographs

## What I tested

I used the two ZIP folders Caitlin provided. I wanted to see how the team's image comparison methods behave on real Ammolite photographs instead of only the generated ones.

The photos do not have confirmed specimen IDs. I did not treat two different files as either the same or different physical gem unless that was actually known.

## Images used

There were 442 image files across the two folders. Four were exact duplicate files, leaving 438 unique photographs.

The main Ammolite folder had 413 unique images. The microscope folder contributed 25 other unique images. Four microscope photos were already present in the main folder.

I checked the dimensions, feature counts, sharpness, and JPEG artifact scores for all 438 unique photos.

For the image-change test I used all 25 unique microscope photos and 24 randomly selected general close-ups. The random seed was 20261211, so the same selection can be made again with the same files.

## How the comparison worked

For each of the 49 selected photographs, I made six edited versions in memory:

1. Reduced brightness to 70%.
2. Increased brightness to 130%.
3. Shifted the colour hue by 12 OpenCV hue units.
4. Rotated the photograph by 8 degrees.
5. Compressed and decoded it at JPEG quality 85.
6. Added Gaussian blur with sigma 1.5.

That produced 294 comparisons. The original photograph was compared with its own edited copy each time. We know these copies came from the same source photo, but this is not the same as comparing two separate captures of one physical gem.

I compared the pairs using a colour histogram and the same grayscale ORB matching method as the team. I kept the old cutoffs of 0.29 for colour and 15 for ORB, only so they could be compared with earlier synthetic experiments. Those cutoffs were not selected or validated on this real dataset.

I also compared the microscope photographs with one another to identify a few pairs that might be useful to ask Caitlin about. No specimen identity was assigned by the script.

## What I found

The structural matcher accepted almost all edited copies at the existing synthetic cutoff. It accepted 293 of the 294 edits. This only shows that the algorithm recognizes transformed versions of the same photograph; it does not establish specimen authentication accuracy.

The biggest difference was when the colours were shifted. The structural matcher accepted 24 of 25 modified microscope photographs, while the colour-only matcher accepted 11 of 25 at its old synthetic cutoff.

The team detector's sharpness limit of 7 would flag 91 of the 438 unique real photographs as below the limit. The JPEG artifact limit of 1.10 was exceeded in 436 of the 438 real photographs. These limits came from synthetic images, so they should not be treated as evidence that the actual photographs are fake or unsuitable.

The microscope comparison produced some pairs worth checking. For example, Blue-5x.jpg and Blue-5x-2.jpg had a high structural matching score, as did the purple blue 10x/20x and purple 10x/20x pairs. This suggests visual overlap in the photographs, but it does not prove whether they show the same physical specimen.

## What this does not prove

I did not calculate real-specimen false acceptance or false rejection rates because the photo folders do not have confirmed gem IDs.

I did not train an AI model, test physical counterfeits, or claim that the surface patterns are unique or impossible to copy.

The synthetic cutoffs are probably not appropriate for real JPEG photographs as they are. They need a proper development dataset, real labels, and separate testing before use.

## Files created

- real_photo_inventory.csv: all supplied photos, duplicates, basic image measurements and preliminary detector scores.
- real_photo_variations.csv: each of the 294 known-source edited-image comparisons.
- real_photo_variation_summary.csv: a shorter summary grouped by image source and type of edit.
- possible_photo_pairs_FOR_REVIEW.csv: visually related pairs for manual checking, NOT confirmed same-specimen pairs.
- real_photo_run.json: the parameters and software versions used.

The script reads directly from the two ZIP files. It does not overwrite them or save copies of Caitlin's photographs.

## Next step

Ask Caitlin which microscope photos came from the same piece, particularly the highly similar 5x, 10x, and 20x groups. Even a small labelled set would let us try a genuine-vs-different-specimen evaluation later.
