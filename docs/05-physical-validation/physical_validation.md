# Future Physical Validation Protocol

## 1. Purpose & Scope
This protocol defines the next-phase physical hardware testing plan for validating the proposed Ammolite optical authentication system outside of synthetic simulations. While software-based tests on the 120-image synthetic dataset and 49 real specimen photographs confirm pipeline logic and baseline vulnerabilities, physical capture introduces real optical, lighting, sensor, and presentation-attack behaviors that must be tested directly on target hardware.

---

## 2. Prerequisites & Hardware Setup
Before executing physical validation trials, confirm the following with the project team and employer:
1. **Capture Format Decision:** Confirm whether the production scanner saves **uncompressed images (PNG/RAW)** or **lossy JPEG** files. This determines whether the `8×8` JPEG block-boundary detector (`JPEG ≤ 1.10`) remains active or must be recalibrated/disabled for normal camera captures.
2. **Controlled Optical Rig:** Fixed-distance macro capture stand with consistent diffuse illumination and a secondary angled light/camera position to capture **Angle A** and **Angle B** views of the same specimen.
3. **Specimen Set:** At least 15–30 real Ammolite stones (including visually similar look-alike pairs), kept confidential and stored locally with anonymized coded IDs.

---

## 3. Physical Test Suites

### 3.1 Bona Fide Capture & Threshold Recalibration
* **Objective:** Replace synthetic `detector.py` and `matcher.py` thresholds with production values measured on real camera captures.
* **Procedure:**
  1. Capture each physical Ammolite stone across normal user variations: slight tilt/angle, rotation, partial crop, mild defocus, and ambient room lighting shifts.
  2. Run `src/detector.py` and `src/matcher.py` locally on all clean captures (excluding UI screenshots or social-media compressed images).
  3. Record baseline distributions for **sharpness**, **FFT screen peak**, **8×8 JPEG block ratio**, and **seam gradient**, and recalibrate the `Retake` and `Reject` thresholds.

### 3.2 Two-Angle Iridescence Liveness Check (`M-2`)
* **Objective:** Detect high-resolution flat replicas (such as 2D prints) that preserve crisp crack patterns without leaving screen grids, JPEG blocks, or splice seams.
* **Procedure:**
  1. Capture **Angle A** (straight-on) and **Angle B** (tilted light/camera angle) for every real Ammolite stone.
  2. Measure colour/iridescence shift between Angle A and Angle B (genuine subsurface aragonite platelets shift colour with viewing angle).
  3. Repeat the exact two-angle capture on flat high-resolution prints of the same stones and verify that static prints fail the colour-shift liveness threshold.

### 3.3 Physical Presentation Attack (Spoof) Testing
Execute physical replay attacks directly in front of the scanner hardware and log **Accept / Retake / Reject** outcomes:

| Attack Type | Physical Setup | Expected Outcome |
| :--- | :--- | :--- |
| **Screen Replay** | Display high-res enrolled gem photo on smartphone, tablet, and laptop screens (normal brightness, dimmed, tilted, slightly out of focus). | **Reject** (FFT screen peak) or **Retake** (sharpness gate) |
| **High-Res 2D Print** | Matte and glossy laser/inkjet photo prints of enrolled gem images placed at focal distance. | **Reject** (two-angle iridescence check) |
| **Resized / Cropped JPEG Replay** | Re-saved JPEG copy cropped/rotated so `8×8` block boundaries shift before display or print. | **Reject** (combined detector + liveness checks) |
| **Physical / Digital Splice** | Composite image mixing a genuine crack pattern with an altered border or look-alike region (including curved/feathered edges). | **Reject** (seam / texture consistency check) |

---

## 4. Target Metrics & Acceptance Criteria
Report physical validation outcomes using ISO/IEC 30107-3 metrics:
* **BPCER (False Reject Rate):** Keep genuine rejections near `0%` (routing blurry or poorly framed real captures to **Retake** rather than **Reject**).
* **APCER / IAPMR (Spoof Accept Rate):** Target `0%` acceptance across physical screen replays and high-resolution 2D prints.
* **Retake Rate:** Measure how often real users are asked to retake a photo under normal handheld lighting and focus conditions, adjusting the sharpness threshold to balance usability and spoof defense.

---

## 5. Data Handling & Privacy
All raw specimen images, physical attack captures, and ID lookup tables must remain in local, git-ignored directories (`data/controlled/` and `results/`). Only anonymized scores, aggregate metrics, and summary charts should be committed to the shared repository.
