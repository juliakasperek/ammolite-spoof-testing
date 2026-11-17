# Ammolite Spoof-Testing Framework

Security and spoofing assessment framework for a proposed Ammolite-based optical
authentication system. Riipen LevelUp project, 3-student team.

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

The images are generated from a fixed seed, so every run produces the same dataset.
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

### 7. Attacks (fakes) and attack tests

`src/spoof_tests/` has one small file per trick an attacker could use to make a fake.
Each one takes a photo and a strength (0 = no change, 1 = very strong) and returns a faked copy:

| File | Trick |
|---|---|
| `colour.py` | Change the colours (hue, colour strength, brightness) |
| `geometry.py` | Rotate or crop the photo |
| `blur_noise.py` | Make the photo blurry or grainy |
| `compression.py` | Save the photo as a low-quality JPEG |
| `screen.py` | Make it look like a photo of a phone screen (pixel grid, wavy moiré stripes, blue tint, glare) |
| `splice.py` | Cut part of another gem's photo and paste it onto this one |
| `fake_pattern.py` | Draw a brand-new fake gem with the same main colour but its own cracks |

`src/run_attacks.py` tests them. For each of the 20 synthetic gems, the scanner's saved
photo is `reference.png` and the attacker's photo is `angle.png` (a different photo of the
same gem). It makes every fake at three strengths (weak 0.2, medium 0.5, strong 1.0),
compares each fake with the saved photo using the matcher, and counts the fake as having
**fooled** the matcher if it scores 15 or more. It saves the fakes to `results/attacks/`,
the scores to `results/attack_scores.csv`, and a chart to `results/attack_scores.png`.

**Results** (share of the 20 gems where the fake fooled the matcher)

| Attack | Weak | Medium | Strong |
|---|---|---|---|
| No attack (attacker's photo as is) | 100% | | |
| Colour | 100% | 100% | 100% |
| Rotate | 100% | 100% | 100% |
| Crop | 100% | 100% | 70% |
| Blur | 100% | 80% | 0% |
| Grain | 100% | 100% | 100% |
| Compression | 100% | 100% | 100% |
| Phone screen | 100% | 100% | 50% |
| Cut and paste | 100% | 95% | 0% |
| Fully fake pattern | 0% | | |

**Findings**

- Almost every fake fooled the matcher. Any fake that keeps the real gem's crack pattern
  passes: changed colours, rotation, grain, low JPEG quality, and the phone-screen photo.
- The matcher only checks *whether the pattern is the same*, not *whether it is looking at a
  real gem*. On its own it gives no protection against copies of a real gem's photo.
- The fakes that fail are the ones that destroy the pattern: very strong blur, a very small
  crop, mostly replacing the gem with another gem, or a brand-new pattern (scores 4–7).
- With half of the photo replaced by another gem, 95% still passed, so a partial copy is enough.
- A fake detector (liveness check) is needed to catch the copies the matcher accepts.

**Limitations**

- Simulated gems and simulated attacks, not real fakes held up to a real scanner.
- The phone-screen and colour attacks are digital copies of the effects; a real screen or
  print may look different.

### Next steps

- Build the fake detector (liveness check): look for screen patterns, JPEG blockiness,
  pasted seams, and colours that don't change between two angles
- Add two-angle captures (angle A and angle B) to the synthetic dataset
- Build a full verification pipeline: enrol, capture, liveness check, pattern match, decision
- Read data locations from `config.yaml` instead of fixed paths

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
| `src/spoof_tests/` | Attacks: one file per trick for making a fake |
| `src/run_attacks.py` | Tests whether the fakes fool the matcher |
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
python src/run_attacks.py           # makes the fakes and tests them (about 30 seconds)
```

## Team

- Julia Kasperek
- Muddassir Khalid
- Dhivyarackshana Sridharan
