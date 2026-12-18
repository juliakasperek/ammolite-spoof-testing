# Final Technical Report: Ammolite Spoof-Testing Framework

**Repository:** `ammolite-spoof-testing`  
**Author / Contributor:** Dhivyarackshana Sridharan (with team contributions from Julia and Muddassir)  
**Standard Alignment:** ISO/IEC 30107-3 Presentation Attack Detection (PAD)  
**Date:** December 17, 2026  

---

## 1. Executive Summary
This report presents the design, threat modeling, attack taxonomy, testing procedures, baseline evaluation, and mitigation roadmap for the **Ammolite optical authentication and spoof-testing framework**. Leveraging Optical Physically Unclonable Function (O-PUF) principles, the system evaluates a **two-gate defense pipeline** combining pre-match image quality and artifact screening (`src/detector.py`) with greyscale structural keypoint matching (`src/matcher.py`).

Across controlled synthetic benchmarks (**120 images**, **334 baseline pairwise comparisons**) and real-photo robustness checks (**49 photographs**, **294 comparisons**), pairing Gate 1 (`detector.py`) with Gate 2 (`matcher.py`) achieves:
- **91%** genuine acceptance across normal capture variations (with remaining blurry/aggressive-crop cases routed safely to `Retake`).
- **100%** impostor rejection across distinct and look-alike synthetic specimens.
- **100%** rejection of single-axis digital spoofing attacks (screen replay, low-quality JPEG copies, and cut-and-paste splices).
- **99.7%** (`293 / 294`) real-photo consistency acceptance under normal perturbations.
- **0%** acceptance of high-quality 2D printouts once the two-angle colour check (**M-2**) is enabled, down from **100%** with single-photo checks only, while still accepting **100%** of genuine gems (synthetic two-angle benchmark).

Running the single-photo checks on all **413 real controlled photos** (`src/run_real_photos.py`) showed that the `8×8` JPEG check flags `411 / 413` genuine JPEG captures, and that the sharpness and seam limits set on synthetic gems need re-calibration on real scanner images.

This report also defines four priority engineering mitigations (**M-1** to **M-4**) and a **physical hardware validation protocol** to close remaining Phase 2 gaps—most notably calibrating the two-angle check on real stones, video replay of a tilting gem, and real camera JPEG calibration.

---

## 2. System Architecture & Threat Model (`docs/01-threat-model/`)
### 2.1 Security Objectives & Trust Boundaries
Anchored in O-PUF principles, the framework targets three core objectives: **authenticity** (verifying unique specimen identity), **anti-spoofing** (blocking presentation attacks), and **low false rejection** (usability for genuine captures). Three trust boundaries govern the pipeline:
- **`TB-1` (Physical-to-Digital):** Capture of the physical Ammolite stone by a camera sensor.
- **`TB-2` (Ingestion-to-Processing):** Transfer and preprocessing into the authentication pipeline.
- **`TB-3` (Reference Database):** Enrolled specimen records and comparison thresholds.

### 2.2 Two-Gate Defense Pipeline
All incoming probe images pass through two sequential gates aligned with ISO/IEC 30107-3 outcomes:

| Gate | Module | Check / Metric | Threshold | Outcome on Fail |
| :--- | :--- | :--- | :--- | :--- |
| **Gate 1A** | `src/detector.py` | Pre-match Sharpness (edge crispness) | `≥ 7.0` | **Retake** (prevents blurry spoof bypass & overlap) |
| **Gate 1B** | `src/detector.py` | FFT Screen Grid Peak | `≤ 50` | **Reject** (screen replay detected) |
| **Gate 1B** | `src/detector.py` | `8×8` JPEG Block Boundary Ratio | `≤ 1.10` | **Reject** (JPEG copy artifact detected) |
| **Gate 1B** | `src/detector.py` | Linear Splice Seam Gradient | `≤ 17` | **Reject** (cut-and-paste seam detected) |
| **Gate 1C** | `src/detector.py` | Two-Angle Colour Shift (`colour_shift_score`, Angle A vs. Angle B) | `≥ 5` | **Reject** (flat print / screen copy detected) |
| **Gate 2** | `src/matcher.py` | Greyscale Keypoint Match Score | `≥ 15` | **Reject** (impostor / look-alike) |

### 2.3 Evaluation Group Mapping
Capture events are evaluated across three groups:
1. **Group 1 — Normal Variations (Bona Fide):** Lighting, angle, rotation, crop, mild defocus, and sensor grain (`colour.py`, `geometry.py`, `blur_noise.py`) → **Expected: Accept** (or **Retake** if below quality gate).
2. **Group 2 — Different / Look-Alike Gems (Zero-Effort Impostor):** Distinct fracture patterns with matching colour palettes (`fake_pattern.py`) → **Expected: Reject**.
3. **Group 3 — Spoofing / Presentation Attacks (PAI):** Screen replays, blurred screens, JPEG copies, splices, and high-quality 2D printouts (`screen.py`, `compression.py`, `splice.py`, `print_copy.py`) → **Expected: Reject**.

---

## 3. Attack Taxonomy (`docs/02-attack-taxonomy/`)
A prioritized **13-vector attack matrix (`AV-01` to `AV-13`)** categorizes physical, optical, and digital threats under ISO/IEC 30107 PAD standards, mapping directly to `src/spoof_tests/` modules:
- **Screen & Display Replays (`screen.py`):** Smartphone, tablet, and monitor displays (including dimmed, tilted, and slightly defocused replays).
- **Lossy Compression & Copy Attacks (`compression.py`):** Re-saved low-quality JPEG copies and resized/cropped grid-shifted replays.
- **Image Splicing & Composites (`splice.py`):** Cut-and-paste tampering mixing genuine fracture patterns with altered regions.
- **Impostor & Look-Alike Substitution (`fake_pattern.py`):** Visually similar gems sharing dominant colour palettes but distinct crack geometry.
- **Environmental & Defocus Degradation (`blur_noise.py`, `geometry.py`, `colour.py`):** Stress-testing genuine capture boundaries.
- **2D Physical Prints (`print_copy.py`):** Sharp, high-resolution printouts that preserve genuine fracture networks without leaving screen moiré, JPEG block artifacts, or splice seams. These bypass all single-frame checks and are now addressed by the two-angle colour check (Gate 1C).
- **Residual High-Risk Gap (`AV-13`):** A **video replay** of the genuine gem being tilted, which would reproduce angle-dependent colour change. Mitigation requires challenge-response capture (scanner-selected random angle or light direction).

---

## 4. Test Procedures & Evaluation Setup (`docs/03-test-procedures/`)
All tests run in a reproducible Python virtual environment (`requirements.txt`, `config.example.yaml` → `config.yaml`) using OpenCV, `scikit-image`, `NumPy`, `SciPy`, `Matplotlib`, and `Pillow`.

| Dataset | Location | Size | Purpose |
| :--- | :--- | :--- | :--- |
| **Synthetic Labelled Dataset** | `data/synthetic/` (`src/generate_synthetic.py`) | 120 images (20 gems × 6 variants, 4 look-alike pairs) | Controlled benchmark for matching, look-alike separation, and spoof injection. |
| **Controlled Real Ammolite Dataset** | `data/controlled/ammolite/` (`.gitignore`) | 413 captures (49 photographs sampled) | Real-world consistency checks and threshold calibration using anonymized IDs. |
| **Controlled Texture Dataset** | `data/controlled/texture/` (`.gitignore`) | 29 microscope photographs | Additional reference microscope captures (Caitlin's Texture folder). |

- **Baseline Matcher Evaluation (`src/test_synthetic.py`):** 334 pairwise greyscale keypoint comparisons (100 genuine, 48 look-alike impostor, 186 unrelated impostor), establishing the `score ≥ 15` cut-off between the highest look-alike score (`14`) and lowest genuine score (`17`).
- **Perturbation & Spoof Testing (`src/run_attacks.py`):** Evaluated across `strength ∈ {0.2, 0.5, 1.0}` comparing Matcher-Only vs. the Two-Gate Scanner (`detector.py` + `matcher.py`).
- **Real-Photo Robustness Check:** 49 photographs (not 49 confirmed individual gemstones) × 6 normal perturbations = **294 probe-vs-original comparisons**.
- **Two-Angle Colour Check (`src/generate_two_angle.py`, `src/run_two_angle.py`):** Angle A / Angle B image pairs for all 20 synthetic gems (`data/two_angle/`, `.gitignore`), with each colour patch shifting 10–35 hue steps between angles. Each gem is tested as a genuine capture, a 2D printout, and a phone-screen replay at three strengths, comparing the single-photo scanner against the scanner with the colour check. Scores saved to `results/two_angle_scores.csv`.
- **Real-Photo Detector Check (`src/run_real_photos.py`):** Sharpness, screen, JPEG and seam checks run on all 413 real controlled photos, plus phone-screen, JPEG, cut-and-paste and printout fakes made from a fixed sample of 40. Folder locations are read from `config.yaml` (`src/config.py`), so a future controlled dataset can be swapped in without code changes. Only scores are saved; photos are referenced by number.

---

## 5. Measurements & Key Mitigations (`docs/04-measurements-mitigations/`)
### 5.1 Baseline Performance Summary (ISO/IEC 30107-3)
- **Genuine Acceptance (Synthetic Group 1):** `91%` accepted (`0%` false rejects; remaining aggressive blur/crop probes safely routed to `Retake`).
- **Impostor Rejection (Synthetic Group 2):** `100%` rejected.
- **Single-Axis Spoof Rejection (Synthetic Group 3):** `100%` blocked (`IAPMR` / `APCER = 0%`).
- **Real-Photo Consistency:** `293 / 294` (`99.7%`) accepted under normal capture perturbations.
- **Two-Angle Colour Check (Synthetic):** Genuine gems `100%` accepted (colour shift `18–25`); 2D printouts `0%` accepted at all strengths (colour shift `~1`, previously `100%` accepted); phone-screen replays `0%` accepted (colour shift `0–2`).
- **Detector on Real Controlled Photos (`413` photos):** the JPEG check fires on `411 / 413` genuine JPEG captures. With it turned off, `77%` are accepted, `20%` are asked to retake (sharpness `< 7`), and `3%` are falsely flagged by the seam/screen checks. No phone-screen fake made from a real photo was accepted, while `68%` of printouts of real photos passed the single-photo checks, confirming the need for M-2.

### 5.2 Priority Engineering Mitigations
- **M-1 — Pre-Match Focus & Framing Gating:** Enforce Laplacian variance sharpness gating (`≥ 7.0`) and ROI framing checks prior to keypoint matching to eliminate blur/crop false rejects and prevent defocused spoofs from bypassing artifact checks.
- **M-2 — Two-Angle Iridescence Liveness Check:** Capture genuine subsurface aragonite platelet colour shifts across two viewing angles (**Angle A** / **Angle B**) to detect flat, high-resolution 2D prints that defeat single-frame static matchers. **Status: implemented and tested on synthetic data** (`detector.colour_shift_score`, limit `5`). The amount of real colour shift is simulated and must be measured on real stones at known angles before the limit is final. A video replay of a tilting gem is not yet covered and needs challenge-response capture.
- **M-3 — Artifact Hardening for Compound Attacks:** Strengthen detection against resized/cropped (grid-shifted) JPEG replays, feathered/curved image splices, and compound multi-transform spoofs.
- **M-4 — Challenge-Response Capture:** The reader picks a random sequence of LED light directions for each scan and checks that each frame's colour matches the response enrolled for that light, within a short time window. This blocks pre-recorded video replays of a tilting gem (`AV-13`), which can defeat a fixed two-angle check.

---

## 6. Next-Phase Physical Validation Protocol (`docs/05-physical-validation/`)
To transition from synthetic benchmarks to production deployment, Phase 2 physical validation requires:
1. **Capture Format Decision:** Confirm whether production scanners output uncompressed **PNG/RAW** or **lossy JPEG** to properly calibrate or replace the `8×8` JPEG block-boundary check.
2. **Optical Rig & Specimen Set:** Fixed-distance macro capture rig supporting **Angle A** (straight-on) and **Angle B** (tilted) views with 15–30 real Ammolite stones stored locally under anonymized coded IDs (`.gitignore` enforced).
3. **Physical PAD Test Matrix:** Live testing of smartphone/tablet/laptop screen replays, matte and glossy 2D prints, grid-shifted JPEG replays, and physical/digital splices.
4. **Two-Angle Calibration & Challenge-Response:** Measure real Ammolite colour shift between Angle A and Angle B to set the `colour_shift_score` limit, and add scanner-selected random angle or light direction to block pre-recorded video replays.
5. **Target Acceptance Criteria:** Maintain `BPCER` near `0%`, target `APCER` / `IAPMR = 0%`, and tune the `Retake` threshold for real-world usability.

---

## 7. Supporting Documentation & Repository Map
- `docs/01-threat-model/threat_model.md` — Security objectives, trust boundaries, Section 3 test-group mapping, and two-gate thresholds.
- `docs/02-attack-taxonomy/attack_taxonomy.md` — Prioritized 13-vector ISO/IEC 30107 PAD attack matrix.
- `docs/03-test-procedures/test_procedures.md` — Repeatable environment, synthetic, and real-photo evaluation procedures.
- `docs/04-measurements-mitigations/mitigations.md` — Baseline benchmarks, real-photo detector results, and **M-1 to M-4** mitigation roadmap.
- `docs/05-physical-validation/physical_validation.md` — Hardware validation protocol and privacy rules.
- `research/literature_notes.md` — Optical PUF, aragonite platelet interference, and ISO/IEC 30107 reference notes.

---

## 8. References
1. **ISO/IEC 30107-1:2023** — *Information technology — Biometric presentation attack detection — Part 1: Framework.* International Organization for Standardization (ISO).  
   Used to define presentation attacks (such as printed photos and phone screen replays), liveness checks, and how fake vs. real scans are categorized.
2. **ISO/IEC 30107-3:2023** — *Information technology — Biometric presentation attack detection — Part 3: Testing and reporting.* International Organization for Standardization (ISO).  
   Used for standard anti-spoofing test metrics—specifically measuring how often fake samples get accepted (`APCER`) versus how often genuine gems get rejected (`BPCER`).
3. **Pappu, R., Recht, B., Taylor, J., & Gershenfeld, N. (2002).** *Physical One-Way Functions.* Science, 297(5589), 2026–2030.  
   The foundational paper introducing Optical Physical Unclonable Functions (O-PUFs)—the idea that natural, random microscopic structures act like uncopyable hardware fingerprints when illuminated.
4. **Arppe, R., & Sørensen, T. J. (2017).** *Physical unclonable functions generated through chemical methods for anti-counterfeiting.* Nature Reviews Chemistry, 1(4), 0031.  
   Explains how microscopic surface patterns and randomness are registered during enrollment and verified later to prevent counterfeiting.
5. **Myung, J. H., et al. (2025).** *A guide for assessing optically imaged physically unclonable functions.* Applied Physics Reviews, 12(2), 021314.  
   Covers how optical PUF scanners compare repeated photos of the same object (intra-class matching) against different objects (inter-class matching) to set reliable pass/fail thresholds.
6. **Ramachandra, R., & Busch, C. (2017).** *Presentation Attack Detection Methods for Biometric Systems: A Comprehensive Survey.* ACM Computing Surveys, 50(1), 1–37.  
   Provides methods for catching digital replay and print spoofs by detecting screen pixel grids, moiré patterns, glare, and image quality degradation.
