# Security Measurements & Engineering Mitigations

## 1. Current Baseline Performance Summary
Evaluating `matcher.py` and `detector.py` against the 120-image synthetic benchmark (`334` baseline comparisons + `3` strength tiers across `7` spoof/variation modules) establishes the following security baseline:

| Metric / Test Scenario | Matcher Alone | Matcher + Detector | Operational Target |
| :--- | :---: | :---: | :---: |
| **Genuine Acceptance (Normal Variations)** | 91% | 91% | >= 98% |
| **Impostor Rejection (Fake Pattern / Look-Alikes)** | 100% | 100% | 100% |
| **Spoof Rejection (Single-Axis Replay/Splice)** | 17% | 100% | 100% |
| **False Alarm Rate on Real Synthetic Captures** | 0 / 120 (0%) | 0 / 120 (0%) | < 1% |

## 2. Priority Engineering Mitigations

### M-1: Pre-Match Image Quality & Framing Gate (Fixes Blur & Crop False Rejects)
* **Issue Identified:** Medium blur drops genuine acceptance to `80%`, strong blur drops it to `0%`, and a `30%` tight crop drops it to `70%`. Additionally, blurry genuine gems (`17`) sit only `3` points above blurry look-alikes (`14`).
* **Recommended Fix:** Add an automated pre-check before running `matcher.py`:
  1. Compute **Laplacian variance** to reject out-of-focus frames and prompt immediate re-capture.
  2. Enforce a minimum gemstone bounding-box coverage ratio (>= 60% of reference ROI) so heavily cropped captures are rejected before scoring.

### M-2: Two-Angle Iridescence Liveness Check (Closes the Print & Static Replay Gap)
* **Issue Identified:** `detector.py` relies on single-frame artifacts (FFT screen grid, 8×8 JPEG blocks, straight splice seams). A high-resolution 2D print or wavy-cut composite leaves none of these clues.
* **Recommended Fix:** Require two captures at distinct illumination/viewing angles (**Angle A** and **Angle B**). Measure chromatic/hue shift across corresponding aligned keypoints:
  * **Genuine Ammolite:** Exhibits measurable wavelength/colour shift due to subsurface aragonite platelet interference.
  * **2D Print / Static Screen:** Exhibits near-zero structural colour shift across angles.

### M-3: Hardening Against Grid-Shifted & Compound Spoofs
* **Issue Identified:** `detector.py` has tight margins on JPEG blockiness (`1.18` vs. `1.03`) and straight seams (`19.6` vs. `14.1`), and assumes 8×8 JPEG grids align with image borders. Cropping/resizing or combining screen replay with blur can evade single-axis thresholds.
* **Recommended Fix:**
  1. Expand `run_attacks.py` to test **compound attack chains** (`screen` + `geometry` + `blur_noise`).
  2. Add multi-offset 8×8 grid phase detection and local noise-variance checks to catch non-linear/feathered splices.
  3. Capture and process scanner frames in an uncompressed/lossless pipeline so legitimate captures do not trigger JPEG thresholds.
