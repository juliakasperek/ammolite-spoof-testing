# Ammolite Spoof-Testing Framework

Security and spoofing assessment framework for a proposed Ammolite-based optical
authentication system. Riipen LevelUp project.

> Private repository. Check with the employer before sharing code or results outside the team.

## Start here

**What this is:** a set of Python tools and documents for testing whether a scanner that
identifies Ammolite stones by their crack pattern and colour can be fooled with fakes
(phone screens, printouts, edited photos, look-alike gems). There was no real scanner or
dataset, so the code uses a stand-in scanner and made-up (synthetic) gems, and is set up so
real photos can be swapped in later.

**Main results**

- The matcher tells gems apart with no mistakes on the synthetic set (cut-off score 15).
- The fake detector stops all the screen, JPEG and cut-and-paste fakes we made (17% → 100%).
- A good printout gets past every single-photo check. The two-angle colour check stops all of
  them (100% → 0%) while still accepting every real gem.
- On the 413 real photos, the JPEG check calls almost every real gem fake, because the photos
  are already JPEGs. The scanner should save uncompressed photos.
- Still open: a video of the gem being tilted, which needs challenge-response (random lighting).

**Quick start** (Mac or Linux; on Windows use `venv\Scripts\activate`)

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp config.example.yaml config.yaml
python src/generate_synthetic.py      # make the synthetic gems
python src/run_attacks.py             # test every fake against the scanner
python src/generate_two_angle.py      # make the two-angle photos
python src/run_two_angle.py           # test the two-angle colour check
```

**Where to find things**

| I want to... | Go to |
|---|---|
| Understand how the matcher, detector and two-angle check work | Sections 4, 8 and 10 below |
| See all the test results | Sections 6, 9, 10 and 11 below |
| Run the tests on my own Ammolite photos | Section 12 below |
| Read the threat model, attack list or recommendations | `docs/` (see Repository layout) |
| Read the full write-up or see the slides | `docs/06-final-report/` |

## What we built, step by step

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
| **Spoofing** | phone screen, phone screen + blur, JPEG copy, cut-and-paste | **Reject** | A copy of the real gem's photo: the pattern is right, but no real gem is there. |

`src/run_attacks.py` tests them. For each of the 20 synthetic gems, the scanner's saved
photo is `reference.png` and the new photo is `angle.png` (a different photo of the same gem).
It makes every change at three strengths (weak 0.2, medium 0.5, strong 1.0), compares each
changed photo with the saved photo using the matcher (accept if it scores 15 or more), and
records whether that was the right answer for its group. It saves the changed photos to
`results/attacks/`, the scores to `results/attack_scores.csv`, and a chart to
`results/attack_scores.png`.

### 8. Fake detector and sharpness check

`src/detector.py` first checks that the photo is sharp enough, then looks for three clues
that it is a copy:

| Check | What it looks for | Limit |
|---|---|---|
| Sharpness | How crisp the edges are. Tiny speckles are smoothed away first, so adding grain can't make a blurry photo look sharp. Too blurry = **ask for a retake** | at least 7 |
| Screen | A tiny, perfectly regular repeating pattern (a screen's pixel grid), found by splitting the photo into repeating waves (Fourier transform) | 50 |
| JPEG | Brightness jumps at the edges of 8x8 squares, compared with everywhere else | 1.10 |
| Seam | A sudden colour change along a straight line across or down the photo | 17 |

The copy limits were set above the highest score of any of the 120 real synthetic photos
(highest real scores: screen 21, JPEG 1.03, seam 14). The sharpness limit sits between the
sharp real photos (lowest 10) and blurred phone-screen fakes (highest 6).

Why a sharpness check: blur smudges the clues the other checks look for. A phone-screen
fake with a little blur hides its pixel grid and gets past the screen check. Blurry photos
also make the matcher unreliable (a blurry real gem scored 17, a blurry look-alike 14).
So a blurry photo is never matched: the scanner asks for a retake. For a real owner that
costs a few seconds; a blurred fake never gets in.

Check one photo with:

```bash
python src/detector.py path/to/photo.png
```

`src/run_attacks.py` tests two versions of the scanner: the **matcher only**, and the
**full scanner** (sharp enough, *and* the matcher says "same gem", *and* the detector says
"looks real"). The full scanner gives one of three answers: accepted, asked to retake, or rejected.

### 9. Results by group

**Normal change (should accept)**

| Change | Strength | Matcher only: accepted | Full scanner: accepted / retake / rejected |
|---|---|---|---|
| No change, colour, rotate, grain | all | 100% | 100% / 0% / 0% |
| Crop | weak | 100% | 100% / 0% / 0% |
| Crop | medium | 100% | 95% / 5% / 0% |
| Crop | strong (30% of the gem) | 70% | 0% / 100% / 0% |
| Blur | weak / medium / strong | 100% / 80% / 0% | 0% / 100% / 0% |
| **All normal changes** | | **91%** | **75% / 25% / 0%** |

**Different gem (should reject)**

| Change | Matcher only: rejected | Full scanner: rejected |
|---|---|---|
| Fake pattern | 100% | 100% |

**Spoofing (should reject)**

| Change | Strength | Matcher only: rejected | Full scanner: got in | Stopped by |
|---|---|---|---|---|
| JPEG copy | weak / medium / strong | 0% / 0% / 0% | **0% / 0% / 0%** | JPEG check |
| Phone screen | weak / medium / strong | 0% / 0% / 50% | **0% / 0% / 0%** | screen check, or retake (too blurry) |
| Phone screen + blur | weak / medium / strong | 0% / 15% / 70% | **0% / 0% / 0%** | retake (too blurry) |
| Cut-and-paste | weak / medium / strong | 0% / 5% / 100% | **0% / 0% / 0%** | seam check |
| **All spoofing** | | **20%** | **0%** (65% rejected, 35% asked to retake) | |

Real photos: 0 of 120 were called fake. 17 of 120 were asked to retake, all of them the
slightly blurry "focus" photos.

**Findings**

- **Normal changes:** the full scanner never wrongly rejects the real gem. It accepts 75% of
  changed photos and asks for a retake on the other 25%: every blurry photo and the tightest crop.
  Lighting/colour, rotation and grain never cause a problem.
- **Different gem:** a brand-new fake pattern is always rejected (scores 4–7, cut-off 15).
- **Spoofing, matcher only:** the matcher alone stops only 20% of copies. It only checks
  *whether the pattern is the same*, not *whether a real gem is there*.
- **Spoofing, full scanner:** no copy got in. Sharp copies are caught by the screen, JPEG or
  seam check. Blurred copies, including phone screens with blur added, are sent back for a retake
  before they can be matched.

**Limitations**

- Simulated gems and simulated changes, not real fakes held up to a real scanner. A real
  screen or print may look different.
- The detector was built knowing exactly which spoofs it would face, and its limits were set
  on the same real photos it was tested on. Real spoofs would be harder to catch.
- The sharpness limit is close to the sharpest "focus" photos (up to 10, limit 7), and the
  synthetic photos get their fine detail partly from added camera noise. The limit will need
  to be set again on real photos.
- Spoofs that keep the pattern and are sharp but leave no screen, JPEG or seam clue (for
  example a high-quality print) can't be caught from one photo. See section 10 for the
  two-angle colour check that catches them.
- The seam check finds straight seams only; a cut-and-paste with a wavy cut could get through.
- The JPEG check assumes the 8x8 squares line up with the photo's edges. A JPEG that is then
  cropped or resized would move the squares and could get through.
- The JPEG check flags real gem photos saved as normal JPEGs (found in Muddassir's hold-out
  test on the `role-c-testing` branch: 24 of 32 flagged at JPEG quality 85 and below). This
  is only safe if the real scanner saves uncompressed photos.

### 10. Two-angle colour check (catches printouts)

Real Ammolite changes colour when you tilt it: its colour comes from thin layers inside the
stone, so green can turn orange or red, and each patch changes by its own amount. A printout
or a phone screen doesn't do this. Tilting it only makes it brighter or darker, or adds glare.

So the scanner takes **two photos**, at angle A and angle B, and checks that the colours changed.

| File | What it does |
|---|---|
| `src/generate_two_angle.py` | Makes an angle A and an angle B photo of each of the 20 synthetic gems. In angle B each patch shifts its colour by 10 to 35 steps (out of 180 on the colour wheel). Saved to `data/two_angle/` (ignored by git). |
| `src/spoof_tests/print_copy.py` | A high-quality printout of a gem photo (slightly duller colours, lighter darks, faint paper texture), and tilting a flat copy (warp, brightness, glare, no colour change). |
| `src/detector.py` | New `colour_shift_score()`: lines up photo B on photo A (same "find matching spots" idea as the matcher), then measures the typical colour change. Under 5 = flat copy. |
| `src/run_two_angle.py` | Tries the real gem, a printout and a phone screen for every gem, with the old scanner (photo A only) and the new scanner (with the colour check). Saves the photos to `results/two_angle/` and the scores to `results/two_angle_scores.csv`. |

**Results** (share of the 20 gems the scanner accepted)

| Attempt | Should | Old scanner (photo A only) | New scanner (with colour check) | Colour change |
|---|---|---|---|---|
| Real gem | accept | 100% | **100%** | 18 – 25 |
| Printout (weak / medium / strong) | reject | 100% / 100% / 100% | **0% / 0% / 0%** | 1 |
| Phone screen (weak / medium / strong) | reject | 0% / 0% / 0% | **0% / 0% / 0%** | 0 – 2 |

**Findings**

- A good printout gets past every single-photo check: it is sharp, matches the saved photo,
  and has no screen grid, JPEG squares or seam. The old scanner accepted all of them.
- With the two-angle colour check, no printout got in, and every real gem was still accepted.
- Phone screens were already stopped by the single-photo checks; the colour check stops them too.

**Limitations**

- How much real Ammolite changes colour is made up here (10 to 35 steps). It must be measured
  on real stones at known angles before the limit of 5 means anything for the real scanner.
  This fits the physical validation plan (`docs/05-physical-validation/`).
- A **video** of the real gem being tilted, played on a screen, would show changing colours.
  The fix is "challenge-response": the scanner picks the angle or light direction at random
  each time, so a pre-recorded video won't match. Not built yet.
- The printout is simulated in software. A real print, under real light, may look different.

### 11. Detector on the real Ammolite photos

Until now every limit was set on synthetic gems. `src/run_real_photos.py` runs the same
single-photo checks (sharpness, screen, JPEG, seam) on all 413 real photos in
`data/controlled/ammolite/`, and on fakes made from 40 of them (phone screen, JPEG copy,
cut-and-paste, printout). The matcher isn't used, since there is only one photo per stone.
Only scores are saved (`results/real_photo_detector.csv`, ignored by git); photos are
numbered, so no file names or images leave the computer.

**Real photos (should all be accepted)**

| | Accepted | Asked to retake | Flagged as fake |
|---|---|---|---|
| All checks on | 0% | 20% | 79% (JPEG check on 411 of 413) |
| JPEG check off | **77%** | 20% | 3% (seam or screen on 14 of 330 sharp photos) |

**Fakes made from real photos, JPEG check off** (the real photos are already JPEGs, so the
JPEG check fires on everything and can't tell real from fake here)

| Fake (medium strength) | Accepted | Retake | Caught |
|---|---|---|---|
| Phone screen | 0% | 45% | 55% (screen check) |
| Cut-and-paste (half and half) | 28% | 8% | 65% (mostly seam check) |
| JPEG copy | 72% | 18% | 10% |
| Printout | 68% | 28% | 5% |

(At strong strength the "cut-and-paste" replaces the whole photo, so there is no seam left;
it is just a different gem, which the matcher would reject.)

**Findings**

- The JPEG check can't be used on JPEG photos: it flagged 411 of 413 real gems. This
  confirms Muddassir's hold-out finding on the full real dataset. The scanner must save
  uncompressed (PNG/RAW) photos, or the JPEG check has to go.
- The sharpness limit (7) is too strict for real photos: 1 in 5 real photos was asked to
  retake (83 of 413). Large 3000-5000 pixel photos were asked to retake more often, but most
  retakes (60) were normal 1280x720 photos that are soft or slightly out of focus. The limit
  should be set again on photos from the real scanner, with the photo size fixed.
- The screen check still works on real photos: no phone-screen fake was accepted.
- The seam check catches 65% of half-and-half cut-and-paste fakes, but also gave 14 false
  alarms on real stones (real Ammolite can have sharp colour edges). Its limit needs tuning on real photos.
- A printout of a real photo gets past the single-photo checks 68% of the time. This matches
  the synthetic result: only the two-angle check stops printouts. It can't be tested on these
  photos yet, because there is only one angle per stone.

### 12. Using your own Ammolite photos

All folder locations are in `config.yaml` (copy it from `config.example.yaml`). The scripts
read it through `src/config.py`, so nothing in the code needs to change:

| Setting | Used by | Default |
|---|---|---|
| `synthetic_dir` | `generate_synthetic.py`, `test_synthetic.py`, `run_attacks.py`, `generate_two_angle.py`, `run_two_angle.py` | `data/synthetic` |
| `two_angle_dir` | `generate_two_angle.py`, `run_two_angle.py` | `data/two_angle` |
| `real_photos_dir` | `run_real_photos.py` | `data/controlled/ammolite` |
| `results_dir` | all test scripts | `results` |

To test a new set of real Ammolite photos:

1. Put the photos in a folder git ignores (anything under `data/controlled/` is safe).
2. Set `real_photos_dir` in `config.yaml` to that folder.
3. Run `python src/run_real_photos.py` and read the summary.
4. If real photos are being flagged or asked to retake, set the limits at the top of
   `src/detector.py` again (each limit should sit just above the highest real score).
5. For the matcher and two-angle check, the photos need the same layout as the synthetic set:
   one folder per stone with `reference.png` plus new photos (see `generate_synthetic.py` and
   `labels.csv`), and `angle_a.png` / `angle_b.png` for the two-angle check. Point
   `synthetic_dir` and `two_angle_dir` at those folders.

### Next steps

- Decide with the employer whether the real scanner saves JPEG or uncompressed photos. The
  real-photo test shows the JPEG check flags 411 of 413 real JPEG photos, so it only works
  with uncompressed photos
- Set the sharpness and seam limits again on photos from the real scanner (section 11)
- Measure how much real Ammolite changes colour between two angles, and set the two-angle
  limit again on real stones
- Build challenge-response (the scanner picks the light direction at random) so a video of
  the gem being tilted can't fool the two-angle check (plan in `docs/04-measurements-mitigations/`, M-4)
- Test more combined spoofs (for example cut-and-paste + JPEG, or screen + rotate)
- Put the sharpness check, matcher, detector and two-angle check together into one verify step
  (saved photo + two new photos -> accept, retake or reject), so the scanner's decision lives in one place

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
| `src/detector.py` | Sharpness check, fake detector (screen, JPEG and seam checks) and two-angle colour check |
| `src/run_attacks.py` | Tests every photo change against the scanner, by group, with and without the detector |
| `src/generate_two_angle.py` | Makes angle A and angle B photos of the synthetic gems |
| `src/run_two_angle.py` | Tests the two-angle colour check against printouts and phone screens |
| `src/run_real_photos.py` | Runs the single-photo checks on the real Ammolite photos and fakes made from them |
| `src/config.py` | Reads the folder locations from `config.yaml` |
| `data/sample/` | Public, open-license, or simulated images (record each image's source and licence) |
| `data/controlled/` | Controlled Ammolite and texture images; ignored by git, never committed |
| `data/synthetic/` | Generated synthetic dataset; ignored by git, recreate with the generator |
| `data/two_angle/` | Generated two-angle photos; ignored by git, recreate with `generate_two_angle.py` |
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
python src/generate_two_angle.py    # makes the angle A and angle B photos (a few seconds)
python src/run_two_angle.py         # tests printouts and screens with the two-angle check (about 30 seconds)
python src/run_real_photos.py       # checks the real photos and fakes made from them (about 30 seconds)
```

## Team

- Julia Kasperek
- Muddassir Khalid
- Dhivyarackshana Sridharan
