# Ammolite Spoof-Testing Framework

Security and spoofing assessment framework for a proposed Ammolite-based optical
authentication system. Riipen LevelUp project.

> Private repository. Check with the employer before sharing code or results outside the team.

## Progress so far

### 1. Repository structure

Set up a folder for each project deliverable (see the layout below), along with a
`.gitignore` that keeps images, test results, and local config files out of the repository.

### 2. Python environment

Set up a Python virtual environment with the image-processing libraries the project
will use, and pinned their versions in `requirements.txt`:

- **OpenCV** (`opencv-python`): reading, writing, and manipulating images
- **scikit-image**: image comparison and analysis
- **NumPy** and **SciPy**: numerical work on image data
- **Matplotlib**: plotting and visualizing results
- **Pillow**: additional image format support

### 3. Image dataset

Collected a working set of real images (stored locally only, never committed):

| Folder | Contents | Count |
|---|---|---|
| `data/controlled/ammolite/` | Photos of Ammolite samples | 413 |
| `data/controlled/texture/` | Texture reference images | 29 |

### 4. Baseline matcher

Wrote `src/matcher.py`, a stand-in for the future scanner. It compares two photos and
returns a score: how many distinctive spots (crack edges, pattern details) line up
between them. A higher score means the photos are more likely to show the same piece.
It works in greyscale, so it judges the pattern, not the colour.

```bash
python src/matcher.py path/to/photo1.jpg path/to/photo2.jpg
```

### 5. Synthetic dataset

The real photos have only one image per stone, so they can't show whether the matcher
recognizes the same stone across different captures. `src/generate_synthetic.py` builds
a labelled set of simulated gems instead:

- 20 gems (`gem_01` to `gem_20`), each with a reference image and 5 variations:
  lighting (colour shift and glare), angle, rotation, crop, and focus
- 120 images in total, with each gem's crack pattern kept the same across its variations
- 4 look-alike pairs (gems 1 & 2, 3 & 4, 5 & 6, 7 & 8): same colours and a similar crack
  layout, but different gems
- A `labels.csv` file listing every image's gem ID, variation, and look-alike partner

The images are generated from a fixed input, so every run produces the same dataset.
They are saved to `data/synthetic/`, which git ignores; run the script to recreate them.

### 6. Matcher evaluation on the synthetic dataset

`src/test_synthetic.py` runs 334 comparisons to answer two questions:

1. **Does the matcher recognize the same gem across its variations?** (100 genuine comparisons)
2. **Can it tell different gems apart, especially look-alikes?** (48 look-alike and 186 unrelated-gem comparisons)

It saves every score to `results/synthetic_scores.csv` and a chart to
`results/synthetic_scores.png`.

**Results**

| Same gem, by variation | Lowest | Average | Highest |
|---|---|---|---|
| Lighting | 31 | 351 | 770 |
| Angle | 663 | 897 | 1175 |
| Rotation | 681 | 829 | 1088 |
| Crop | 156 | 516 | 797 |
| Focus | 17 | 371 | 890 |

| Different gems | Comparisons | Highest score | Average |
|---|---|---|---|
| Look-alike | 48 | 14 | 5.1 |
| Unrelated | 186 | 7 | 4.8 |

| Cut-off | False reject | False accept (look-alike) | False accept (unrelated) |
|---|---|---|---|
| 10 | 0% | 2% | 0% |
| 15 | 0% | 0% | 0% |
| 20 | 1% | 0% | 0% |
| 50 | 4% | 0% | 0% |

**Findings**

- The matcher recognizes the same gem very reliably. Angle and rotation barely affect it;
  lighting, crop, and focus are the weak spots.
- Different gems never scored above 14, so a cut-off of about 15 gives no errors on this dataset.
- The margin is very small: the blurriest genuine image scored 17, and the closest
  look-alike (also a blurry image) scored 14. Out-of-focus capture is where the system
  could confuse a real gem with a look-alike, so the reader should enforce sharp focus.

**Limitations**

- This is a stand-in matcher on simulated gems, not the real scanner. The results show
  where risks are, not how the final system will perform.
- The sample is small; a single blurry image determines the false-reject rate.
- Unrelated gems were compared reference-to-reference only, not with blurred or glare variations.

### 7. Photo changes: normal changes, different gems, and spoofing

`src/spoof_tests/` has one small file per way of changing a photo. Each one takes a photo
and a strength (0 = no change, 1 = very strong) and returns a changed copy:

| File | Change |
|---|---|
| `colour.py` | Change the colours (hue, colour strength, brightness) |
| `geometry.py` | Rotate or crop the photo |
| `blur_noise.py` | Make the photo blurry or grainy |
| `compression.py` | Save the photo as a low-quality JPEG |
| `screen.py` | Make it look like a photo of a phone screen (pixel grid, wavy moiré stripes, blue tint, glare) |
| `splice.py` | Cut part of another gem's photo and paste it onto this one |
| `fake_pattern.py` | Draw a brand-new fake gem with the same main colour but its own cracks |

These changes are not all attacks. They fall into three groups, and each group has a
different right answer for the scanner:

| Group | Changes | Right answer | Why |
|---|---|---|---|
| **Normal change** | colour, rotate, crop, blur, grain | **Accept** | The real gem, photographed a bit differently (light, position, focus, camera). Rejecting it is a mistake (a false reject). |
| **Different gem** | fake pattern | **Reject** | Not the real gem. Accepting it lets the wrong gem through (a false accept). |
| **Spoofing** | phone screen, JPEG copy, cut-and-paste | **Reject** | A copy of the real gem's photo: the pattern is right, but no real gem is there. |

`src/run_attacks.py` tests them. For each of the 20 synthetic gems, the scanner's saved
photo is `reference.png` and the new photo is `angle.png` (a different photo of the same gem).
It makes every change at three strengths (weak 0.2, medium 0.5, strong 1.0), compares each
changed photo with the saved photo using the matcher (accept if it scores 15 or more), and
records whether that was the right answer for its group. It saves the changed photos to
`results/attacks/`, the scores to `results/attack_scores.csv`, and a chart to
`results/attack_scores.png`.

### 8. Fake detector

`src/detector.py` looks at one photo and checks for three clues that it is a copy:

| Check | What it looks for | Limit |
|---|---|---|
| Screen | A tiny, perfectly regular repeating pattern (a screen's pixel grid), found by splitting the photo into repeating waves (Fourier transform) | 50 |
| JPEG | Brightness jumps at the edges of 8x8 squares, compared with everywhere else | 1.10 |
| Seam | A sudden colour change along a straight line across or down the photo | 17 |

The limits were set above the highest score of any of the 120 real synthetic photos
(highest real scores: screen 21, JPEG 1.03, seam 14). Check one photo with:

```bash
python src/detector.py path/to/photo.png
```

`src/run_attacks.py` tests two versions of the scanner: the **matcher only**, and the
**matcher + detector** (the matcher must say "same gem" *and* the detector must say "looks real").

### 9. Results by group

Share of the 20 gems where the scanner gave the **right answer**:

**Normal change (should accept)**

| Change | Weak | Medium | Strong |
|---|---|---|---|
| No change | 100% | | |
| Colour | 100% | 100% | 100% |
| Rotate | 100% | 100% | 100% |
| Crop | 100% | 100% | 70% |
| Blur | 100% | 80% | 0% |
| Grain | 100% | 100% | 100% |
| **All normal changes** | | | **91%** |

The detector made no difference here (same results with and without it): it never
flagged a normally changed photo as fake.

**Different gem (should reject)**

| Change | Matcher only | Matcher + detector |
|---|---|---|
| Fake pattern | 100% | 100% |

**Spoofing (should reject)**

| Change | Strength | Matcher only | Matcher + detector | Caught by |
|---|---|---|---|---|
| JPEG copy | weak / medium / strong | 0% / 0% / 0% | **100% / 100% / 100%** | JPEG |
| Phone screen | weak / medium / strong | 0% / 0% / 50% | **100% / 100% / 100%** | screen |
| Cut-and-paste | weak / medium / strong | 0% / 5% / 100% | **100% / 100% / 100%** | seam |
| **All spoofing** | | **17%** | **100%** | |

False alarms: 0 of the 120 real photos were called fake.

**Findings**

- **Normal changes:** the scanner accepts the real gem in 91% of changed photos. It only
  fails on extreme changes: strong blur (0%), medium blur (80%), and a crop to 30% of the
  gem (70%). Lighting/colour, rotation and grain never cause a false reject.
- **Different gem:** a brand-new fake pattern is always rejected (scores 4–7, cut-off 15).
- **Spoofing:** the matcher on its own almost never catches a copy (17%). It only checks
  *whether the pattern is the same*, not *whether a real gem is there*. Even with half the
  photo replaced by another gem, 95% of cut-and-paste copies were accepted.
- **Spoofing with the detector:** every spoofing photo was rejected. The screen check has a
  very large margin (lowest screen fake 161, highest real photo 21). The JPEG and seam checks
  have smaller margins (1.18 vs 1.03, and 19.6 vs 14.1).

**Limitations**

- Simulated gems and simulated changes, not real fakes held up to a real scanner. A real
  screen or print may look different.
- The detector was built knowing exactly which spoofs it would face, and its limits were set
  on the same real photos it was tested on. Real spoofs would be harder to catch.
- Each spoof was tested on its own. A real attacker could combine them (for example, a phone
  screen photo that is also rotated and blurry).
- Spoofs that keep the pattern but don't leave a screen, JPEG or seam clue (for example a
  high-quality print) are not tested yet; the two-angle colour check is meant for those.
- The seam check finds straight seams only; a cut-and-paste with a wavy cut could get through.
- The JPEG check assumes the 8x8 squares line up with the photo's edges. A JPEG that is then
  cropped or resized would move the squares and could get through.
- Real scanners may save their own photos as JPEG, which would need a different JPEG limit.

### Next steps

- Add two-angle captures (angle A and angle B) to the synthetic dataset, and a detector check
  for colours that don't change between the two angles (real Ammolite does). This is meant
  to catch spoofs that leave no screen, JPEG or seam clue, such as a high-quality print.
- Test combined spoofs (for example a phone-screen photo that is also rotated and blurry)
- Run the photo changes and the detector on the real Ammolite photos in `data/controlled/`,
  not only on the synthetic gems (results stay local, since the photos are controlled)
- Match the three groups (normal change, different gem, spoofing) to the threat model, and
  write up `docs/01-threat-model/` and `docs/02-attack-taxonomy/`
- Put the matcher and detector together into one verify step (saved photo + new photo ->
  accept or reject), so the scanner's decision lives in one place
- Read data locations from `config.yaml` instead of fixed paths (low priority)

## Repository layout

| Folder | Deliverable |
|---|---|
| `docs/01-threat-model/` | Authentication-system threat model |
| `docs/02-attack-taxonomy/` | Attack taxonomy & risk assessment |
| `docs/03-test-procedures/` | Spoof-testing framework & procedures |
| `docs/04-measurements-mitigations/` | Security measurements & mitigation recommendations |
| `docs/05-physical-validation/` | Future physical validation protocol |
| `docs/06-final-report/` | Final technical report & presentation |
| `research/` | Literature notes and references |
| `src/matcher.py` | Baseline matcher |
| `src/generate_synthetic.py` | Synthetic dataset generator |
| `src/test_synthetic.py` | Matcher evaluation on the synthetic dataset |
| `src/spoof_tests/` | Photo changes: one file per change (normal changes, fake gem, and spoofs) |
| `src/detector.py` | Fake detector (screen, JPEG and seam checks) |
| `src/run_attacks.py` | Tests every photo change against the scanner, by group, with and without the detector |
| `data/sample/` | Public, open-license, or simulated images (record each image's source and licence) |
| `data/controlled/` | Controlled Ammolite and texture images; ignored by git, never committed |
| `data/synthetic/` | Generated synthetic dataset; ignored by git, recreate with the generator |
| `results/` | Test outputs; ignored by git |

## Setup

```bash
python3 -m venv venv
source venv/bin/activate         # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp config.example.yaml config.yaml
```

## Running the scripts

Run these from the repository folder with the environment active (`(venv)` shows in the Terminal):

```bash
python src/generate_synthetic.py    # creates the 120 synthetic images (about 10 seconds)
python src/test_synthetic.py        # runs the 334 comparisons (about 30 seconds)
python src/run_attacks.py           # makes the fakes and tests them (about 40 seconds)
```

## Team

- Julia Kasperek
- Muddassir Khalid
- Dhivyarackshana Sridharan
