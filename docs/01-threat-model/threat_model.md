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

## 3. Two-Gated Verification Architecture & Test Mapping
To prevent single-point failures, verification enforces a **two-gated decision pipeline** (both gates must pass):
