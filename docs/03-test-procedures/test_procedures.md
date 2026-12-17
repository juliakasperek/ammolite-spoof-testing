# Spoof-Testing Framework & Evaluation Procedures

## 1. Purpose & Scope
This document defines the repeatable testing procedures used to evaluate the proposed Ammolite optical authentication pipeline (`src/detector.py` + `src/matcher.py`). The framework assesses three operational requirements aligned with ISO/IEC 30107-3 Presentation Attack Detection (PAD) principles:
* **Bona Fide Consistency:** Recognizing the same specimen across normal environmental and capture variations (lighting, viewing angle, rotation, crop, mild defocus, and sensor grain).
* **Impostor Discrimination:** Rejecting distinct Ammolite specimens and visually similar look-alike patterns.
* **Presentation Attack Detection (PAD):** Blocking digital and physical replay spoofs (phone screens, blurred screens, JPEG copies, and cut-and-paste composites).

## 2. Environment & Dataset Setup
### 2.1 Software Environment
All experiments run inside a pinned Python virtual environment (`requirements.txt`) using OpenCV (`opencv-python`), `scikit-image`, `NumPy`, `SciPy`, `Matplotlib`, and `Pillow`.

```bash
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp config.example.yaml config.yaml

```

### 2.2 Datasets
- **Synthetic Labelled Dataset (`data/synthetic/`):** 120 images generated via `src/generate_synthetic.py` (20 gems × 6 variants, including 4 look-alike pairs).
- **Controlled Real Ammolite Dataset (`data/controlled/ammolite/`, `.gitignore`):** 413 captures, with **49 photographs** sampled for perturbation robustness checks (note: these are 49 photographs, not 49 confirmed individual gemstones).
- **Controlled Texture Dataset (`data/controlled/texture/`, `.gitignore`):** **29 microscope photographs** from Caitlin's Texture folder used as additional reference imagery.

## 3. Evaluation & Testing Procedures
- **Baseline Matcher Evaluation (`src/test_synthetic.py`):** Evaluates 334 pairwise greyscale keypoint comparisons (100 genuine, 48 look-alike impostor, 186 unrelated impostor pairs) to establish the `score >= 15` cut-off. Outputs are saved to `results/synthetic_scores.csv` and `results/synthetic_scores.png`.
- **Perturbation & Spoof Testing (`src/run_attacks.py`):** Runs `src/spoof_tests/` modules across `strength ∈ {0.2, 0.5, 1.0}`, comparing the Matcher-Only baseline against the full Two-Gate Scanner (`detector.py` + `matcher.py`). Outputs are saved to `results/attacks/`, `results/attack_scores.csv`, and `results/attack_scores.png`.
- **Real-Photo Consistency Check:** Tests **49 photographs** across 6 normal perturbations (**294 probe-vs-original comparisons**), keeping all raw images local and out of version control.
- **ISO/IEC 30107-3 Metrics:** Results are reported using **BPCER** (Bona Fide Presentation Classification Error Rate), **APCER / IAPMR** (Attack Presentation Classification Error Rate / Impostor Attack Presentation Match Rate), and **Retake Rate**.
