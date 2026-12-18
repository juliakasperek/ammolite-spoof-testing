# Security Measurements & Engineering Mitigations

## 1. Current Baseline Performance Summary
Evaluating `matcher.py` and `detector.py` against the 120-image synthetic benchmark (`334` baseline comparisons + `3` strength tiers across `7` spoof/variation modules) establishes the following security baseline:

| Metric / Test Scenario | Matcher Alone | Matcher + Detector | Operational Target |
| :--- | :---: | :---: | :---: |
| **Genuine Acceptance (Normal Variations)** | 91% | 91% | >= 98% |
| **Impostor Rejection (Fake Pattern / Look-Alikes)** | 100% | 100% | 100% |
| **Spoof Rejection (Single-Axis Replay/Splice)** | 17% | 100% | 100% |
| **False Alarm Rate on Real Synthetic Captures** | 0 / 120 (0%) | 0 / 120 (0%) | < 1% |

### 1.1 Detector on the Real Controlled Photos (`src/run_real_photos.py`)
The single-photo checks were also run on all `413` real controlled Ammolite photos, and on screen, JPEG, cut-and-paste and printout fakes made from a fixed sample of `40` of them. Only scores are kept (`results/`, ignored by git).

| Metric (real photos) | All Checks | JPEG Check Off | Operational Target |
| :--- | :---: | :---: | :---: |
| **Genuine Accepted** | 0% | 77% | >= 98% |
| **Genuine Asked to Retake (sharpness < 7)** | 20% | 20% | < 5% |
| **Genuine Falsely Flagged as Fake** | 79% (JPEG `411 / 413`) | 3% (seam/screen `14 / 330` sharp photos) | < 1% |
| **Phone-Screen Fakes Accepted** | 0% | 0% | 0% |
| **Half-and-Half Cut-and-Paste Fakes Accepted** | 0% | 28% | 0% |
| **Printout Fakes Accepted (single photo only)** | 0% | 68% | 0% (needs M-2) |

**Takeaways:** the JPEG check cannot be used on JPEG captures; the sharpness and seam limits set on synthetic gems are too strict for real stones and must be re-set on photos from the real scanner; and printouts of real photos pass the single-photo checks, confirming that M-2 is required.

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
* **Status: Implemented and tested on synthetic gems.** `detector.colour_shift_score()` lines up Angle B on Angle A using the matcher's keypoints and measures the median hue change; a shift below `5` is treated as a flat copy. On 20 synthetic gems, printouts went from `100%` accepted (single-photo checks) to `0%`, phone screens stayed at `0%`, and all genuine gems were still accepted (shift `18–25` vs `~1` for prints). The genuine shift is simulated (`10–35` hue steps), so the limit must be re-set on real stones at known angles.
* **Remaining Gap:** a video of the genuine gem being tilted shows real colour change and could pass a fixed two-angle check. See **M-4**.

### M-3: Hardening Against Grid-Shifted & Compound Spoofs
* **Issue Identified:** `detector.py` has tight margins on JPEG blockiness (`1.18` vs. `1.03`) and straight seams (`19.6` vs. `14.1`), and assumes 8×8 JPEG grids align with image borders. Cropping/resizing or combining screen replay with blur can evade single-axis thresholds.
* **Recommended Fix:**
  1. Expand `run_attacks.py` to test **compound attack chains** (`screen` + `geometry` + `blur_noise`).
  2. Add multi-offset 8×8 grid phase detection and local noise-variance checks to catch non-linear/feathered splices.
  3. Capture and process scanner frames in an uncompressed/lossless pipeline so legitimate captures do not trigger JPEG thresholds.

### M-4: Challenge-Response Capture (Closes the Video Replay Gap)
* **Issue Identified:** The two-angle check (M-2) always asks for the same two views. An attacker who records a video of the genuine stone being tilted can replay the matching frames on a screen, because the recording contains real angle-dependent colour change (**AV-13**).
* **Background:** Optical PUFs are built on challenge-response pairs: the same physical structure gives a different, hard-to-predict response to each probe, and each probe is used only once (Pappu et al., 2002). Challenge-response is also a common liveness approach in biometric anti-spoofing (for example, face scanners that ask the user to blink or turn their head): the system issues an unpredictable instruction and checks that the response arrives in time and matches it.
* **Recommended Fix:**
  1. **Scanner-controlled lighting:** fit the reader with a small ring of LEDs at known positions (e.g. 6–8 around the stone). The user holds the stone still; the scanner moves the light instead of asking the user to tilt.
  2. **Enrolment:** when a stone is enrolled, capture and store its colour response under every LED (one template per light direction), alongside the greyscale reference used by `matcher.py`.
  3. **Verification:** for each scan the scanner picks a random sequence of 2–3 LEDs, captures one frame per LED, and checks that (a) the crack pattern matches the reference, and (b) each frame's colour matches the stored response for *that* LED, using the same line-up step as `colour_shift_score()`.
  4. **Freshness:** all frames must be captured within a short window (e.g. under 1 second) after the challenge is chosen, so there is no time to find or render matching video frames.
  5. **Trusted capture path:** challenges and frames should be generated and signed inside the reader (`TB-1` / `TB-2`), so an attacker cannot see the challenge in advance or inject pre-made frames.
* **Why It Works:** with 8 LEDs and a random ordered sequence of 3, there are `8 × 7 × 6 = 336` possible challenges. A pre-recorded video only shows one lighting path, so it matches a random challenge by chance only rarely, and repeated scans make a lucky match even less likely.
* **Limits:** needs reader hardware and real stones to calibrate; a high-fidelity 3D replica that reproduces the platelet colour response would not be stopped by this alone (see **AV-03**).

