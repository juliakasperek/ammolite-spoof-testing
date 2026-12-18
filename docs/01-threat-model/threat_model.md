# System Threat Model: Ammolite Optical Authentication

## 1. System Overview & Security Objectives
The proposed system authenticates physical Ammolite gemstones as **Optical Physically Unclonable Functions (O-PUFs)**. Every natural Ammolite specimen possesses a unique, unclonable subsurface aragonite platelet and fracture pattern (structural fingerprint) paired with angle-dependent structural iridescence (physical liveness property).

### Security Goals
* **Integrity & Authenticity:** Ensure only a genuinely enrolled physical Ammolite gemstone passes verification.
* **Anti-Spoofing (PAD):** Reject Presentation Attack Instruments (PAIs) such as digital screen replays, printed replicas, look-alike stones, and spliced/edited images in alignment with **ISO/IEC 30107** (Presentation Attack Detection).
* **Usability (Low False Reject Rate):** Tolerate benign environmental variations (minor lighting shifts, rotation, camera grain) during legitimate scans.

## 2. Assets & Trust Boundaries

| Asset | Description | Security Impact if Compromised |
| :--- | :--- | :--- |
| **Enrollment Reference Template** | Baseline high-resolution scan (`reference.png`) and extracted feature keypoints stored in the verifier database. | Attackers could reverse-engineer or replay the reference image if leaked. |
| **Capture Channel (Scanner → Verifier)** | Optical path and image pipeline between the physical stone, camera sensor, and verification engine (`matcher.py` + `detector.py`). | Primary target for Presentation Attacks (screens, prints, injected files). |
| **Decision Thresholds & Models** | Cutoff parameters (Matcher score >= 15; Detector limits: FFT < 50, JPEG < 1.10, Seam < 17). | Threshold manipulation or adversarial evasion allows unauthorized acceptance. |

### Trust Boundaries
1. **TB-1 (Physical-to-Digital Boundary):** Interface between the physical gemstone and the scanner camera. **Untrusted zone**—exposed to physical spoofs (screens, prints, look-alike gems) and environmental noise.
2. **TB-2 (Ingestion-to-Processing Boundary):** Transfer of captured frame(s) into the verification software (`detector.py` and `matcher.py`). **Semi-trusted**—vulnerable to digital injection, pre-compressed JPEG replay, or cropped/resized images.
3. **TB-3 (Reference Database Boundary):** Storage of enrolled reference templates. **Trusted zone**—must be protected against unauthorized read/write access.

---

## 3. Threat Scenarios, Two-Gated Verification & Test Mapping

To prevent single-point failures, verification enforces a **two-gated decision pipeline** in which both gates must pass (Section 3.2). To evaluate the authentication pipeline systematically, potential capture events are divided into three operational evaluation groups. Each group maps directly to specific trust boundaries (`TB-1` to `TB-3`) and ISO/IEC 30107-3 Presentation Attack Detection (PAD) outcomes (Bona Fide vs. Presentation Attack / Zero-Effort Impostor).

### 3.1 Evaluation Group Definitions

| Evaluation Group | Representative Perturbations (`src/spoof_tests/`) | Primary Trust Boundary | Expected Scanner Decision | Risk if Misclassified |
| :--- | :--- | :--- | :--- | :--- |
| **Group 1: Normal Variations (Bona Fide)** | `colour.py` (lighting/glare), `geometry.py` (angle, rotation, crop), `blur_noise.py` (mild defocus, sensor grain) | `TB-1` (Physical-to-Digital Capture) | **Accept** (or **Retake** if focus/ROI falls below quality gate) | **False Reject (`BPCER` / FRR):** Genuine owner is inconvenienced or locked out due to environmental capture variance. |
| **Group 2: Different / Look-Alike Gems (Zero-Effort Impostor)** | `fake_pattern.py` (synthetic look-alike crack networks, distinct Ammolite specimens) | `TB-1` & `TB-3` (Enrolled Reference Comparison) | **Reject** | **False Accept (`FAR`):** An unauthorized stone with superficially similar colour/fracture density passes as the enrolled gem. |
| **Group 3: Spoofing / Presentation Attacks (PAI)** | `screen.py` (moiré/pixel grid), `screen.py` + `blur_noise.py`, `compression.py` (JPEG copy), `splice.py` (cut-and-paste composite), high-res 2D prints | `TB-1` & `TB-2` (Capture & Ingestion Pipeline) | **Reject** (or **Retake** prior to matching if blurred) | **Attack Presentation Accept (`APCER` / `IAPMR`):** A non-live copy or digital replay of an enrolled gem's crack pattern bypasses verification. |

### 3.2 Two-Gate Defense Mapping Across Threat Scenarios

1. **Gate 1 — Pre-Match Quality & Passive PAD (`src/detector.py`):**
   * **Sharpness Check (`≥ 7.0`):** Filters out out-of-focus captures before feature matching occurs. This prevents **Group 1** severely blurred genuine stones from colliding with **Group 2** blurry look-alikes and stops **Group 3** blurred screen-replay attacks from masking pixel-grid artifacts via defocus.
   * **Passive Artifact Checks (`screen ≤ 50`, `JPEG ≤ 1.10`, `seam ≤ 17`):** Targets **Group 3** digital and physical-replay artifacts at `TB-1` and `TB-2` (FFT periodic pixel peaks, `8×8` DCT block discontinuities, and linear splice seams) before the greyscale matcher evaluates structural keypoints.
2. **Gate 2 — Structural Crack-Pattern Verification (`src/matcher.py`):**
   * Evaluates greyscale local keypoint correspondences against the enrolled reference (`TB-3`) with an acceptance threshold of **`≥ 15`**.
   * Because `matcher.py` operates in greyscale to remain invariant to **Group 1** lighting and colour shifts, it reliably separates **Group 1** genuine gems from **Group 2** look-alikes, but relies entirely on Gate 1 to block **Group 3** pattern-preserving spoofs.
3. **Gate 1C — Two-Angle Colour Check (`detector.colour_shift_score`):**
   * Compares two captures (Angle A and Angle B). Genuine Ammolite changes colour between angles; a flat print or screen does not. A shift below **`5`** is rejected as a flat copy. On synthetic gems this stopped `100%` of printouts that passed every single-photo check, while accepting all genuine gems. The limit must be re-set on real stones.

### 3.3 Residual Threat Gaps Addressed in Phase 2

* **Sharp Physical Replicas (No Digital Artifacts):** High-resolution 2D prints or optical transfers that preserve sharp fracture lines without introducing FFT screen grids, JPEG block boundaries, or splice seams bypass single-frame static checks. Flat prints are now addressed by Gate 1C on synthetic data; validation on real stones is still required.
* **Video Replay of a Tilting Gem:** A recorded video reproduces genuine angle-dependent colour change and could pass a fixed two-angle check. Requires challenge-response capture (scanner-selected random light direction).
* **JPEG Pipeline Ambiguity:** Production scanners that output standard lossy JPEG images trigger the `8×8` block detector (`JPEG > 1.10`): on the real controlled photos it fired on `411 / 413` genuine stones. This requires either uncompressed raw capture at `TB-2` or removing the JPEG check.
* **Compound & Non-Linear Spoofs:** Rotated/cropped JPEG replays (shifting `8×8` block alignment) and feathered or curved cut-and-paste boundaries require expanded Phase 2 stress testing.
