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

Collected a working set of images (stored locally only, never committed):

| Folder | Contents | Count |
|---|---|---|
| `data/controlled/ammolite/` | Photos of Ammolite samples | 413 |
| `data/controlled/texture/` | Texture reference images | 29 |

### 4. Setup check script

Wrote `src/test.py` to confirm that Python, OpenCV, and the dataset are working together.
It:

1. Finds every JPG/PNG photo in `data/controlled/ammolite/`
2. Opens the first photo
3. Applies a Gaussian blur, a simple example of an image-manipulation attack
4. Saves the blurred copy to `results/test_blurred.jpg`
5. Prints how many usable photos were found

The original photos are never modified, and all output goes to `results/`.

Running it on the current dataset blurs the first photo successfully and reports
413 usable photos.

### Next steps

- Threat model for the authentication system (`docs/01-threat-model/`)
- Attack taxonomy and risk assessment (`docs/02-attack-taxonomy/`)
- Expand the blur test into a set of reusable spoof tests in `src/spoof_tests/`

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
| `src/spoof_tests/` | Reusable digital testing tools |
| `src/test.py` | Setup check (see above) |
| `data/sample/` | Public, open-license, or simulated images (record each image's source and licence) |
| `data/controlled/` | Controlled Ammolite and texture images; ignored by git, never committed |
| `results/` | Test outputs; ignored by git |

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp config.example.yaml config.yaml
```

Then place the images in `data/controlled/ammolite/` and run the setup check:

```bash
python src/test.py
```

## Team

- Julia Kasperek
- Muddassir Khalid
- Dhivyarackshana Sridharan
