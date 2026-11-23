# Attack Taxonomy & ISO/IEC 30107 Risk Assessment

## 1. Taxonomy Overview
This taxonomy categorizes **12 attack vectors** across physical, optical, and digital domains using **ISO/IEC 30107** Presentation Attack Detection (PAD) principles, mapping each vector to the current codebase (`src/spoof_tests/`) and identifying priority mitigations.

## 2. Prioritized 12-Vector Attack Matrix

| ID | Attack Vector | Domain / ISO 30107 PAI Type | Codebase Module | Current Detection Status | Severity / Residual Risk | Recommended Mitigation |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **AV-01** | **Digital Screen Replay** (Phone/Tablet display) | Physical Replay (Electronic Display) | `screen.py` | **Covered** (`detector.py` FFT > 50; strong margin `161` vs `21`) | **Low** (for unedited screens) | Maintain FFT frequency check; combine with glare/specular reflection checks. |
| **AV-02** | **High-Resolution Printed Replica** | Physical Replay (2D Print) | *Not yet implemented* | **Uncovered** (No screen grid, JPEG block, or seam artifact) | **Critical** | Implement **Two-Angle Capture** to verify dynamic structural iridescence shift. |
| **AV-03** | **Resin / Coated Artificial Replica** | Physical Artifact (3D Structural Spoof) | `fake_pattern.py` (partial) | **Partially Covered** (Fake crack geometry rejected `4–7`) | **High** | Combine crack pattern matching with multi-angle colour-shift verification. |
| **AV-04** | **Look-Alike Natural Gem Substitution** | Zero-Effort / Sibling Impostor | `test_synthetic.py` (Gems 1–8) | **Covered (Narrow Margin)** (Max score `14` vs cutoff `15`) | **Medium-High** | Enforce sharpness/focus quality gate so blurry captures do not narrow the `14–17` gap. |
| **AV-05** | **Unrelated Gem Substitution** | Zero-Effort Impostor | `test_synthetic.py` (186 pairs) | **Covered** (Max score `7` vs cutoff `15`) | **Low** | Standard greyscale keypoint matching (`matcher.py`) is sufficient. |
| **AV-06** | **Pre-Compressed JPEG Replay / Injection** | Digital / Channel Replay | `compression.py` | **Covered (Aligned)** (`detector.py` JPEG > 1.10; tight margin `1.18` vs `1.03`) | **Medium** | Enforce raw/lossless capture pipeline; add multi-scale artifact checks. |
| **AV-07** | **Cropped / Resized JPEG Replay** | Digital Evasion (Grid Misalignment) | `compression.py` + `geometry.py` | **Uncovered** (8×8 block grid shifts after crop/resize) | **High** | Detect resampling/interpolation artifacts and require native sensor metadata. |
| **AV-08** | **Straight-Edge Image Splicing** | Digital Forgery / Composite | `splice.py` | **Covered (Tight Margin)** (`detector.py` Seam > 17; `19.6` vs `14.1`) | **Medium** | Supplement linear gradient checks with local noise-consistency analysis. |
| **AV-09** | **Irregular / Feathered Mask Splicing** | Digital Forgery / Composite | *Not yet implemented* | **Uncovered** (Seam detector only checks straight horizontal/vertical lines) | **High** | Add patch-level lighting/noise inconsistency detection and multi-angle checks. |
| **AV-10** | **Compound / Multi-Transform Spoof** (e.g., Screen + Blur + Rotation) | Hybrid Evasion Attack | *Combined modules* | **Uncovered** (Modules currently tested independently) | **Critical** | Run combined attack benchmarks in `run_attacks.py` and reject low-sharpness frames. |
| **AV-11** | **Adversarial Blur / Focus Degradation** | Environmental / Evasion | `blur_noise.py` | **Causes False Rejects** (Medium blur `80%`, Strong blur `0%`) | **Medium** | Add pre-match Laplacian variance focus check to prompt user re-capture. |
| **AV-12** | **Extreme Occlusion / Tight Crop** | Environmental / Framing | `geometry.py` | **Causes False Rejects** (Strong 30% crop drops pass rate to `70%`) | **Low-Medium** | Enforce scanner framing guide / minimum ROI bounding-box coverage before matching. |

## 3. Priority Recommendations for Phase 2 Testing
1. **Two-Angle Iridescence Liveness Check (Addresses AV-02, AV-03, AV-09):** Capture Angle A and Angle B under known illumination geometry. Genuine Ammolite exhibits deterministic hue/intensity shifts across aragonite platelets, whereas 2D prints and static digital images remain color-invariant.
2. **Compound Attack Testing in `run_attacks.py` (Addresses AV-07, AV-10):** Test chained transformations (`screen.py` -> `geometry.py` -> `blur_noise.py`) to verify that blur or cropping does not erase FFT screen signatures below the `50` threshold.
3. **Pre-Match Image Quality Gate (Addresses AV-04, AV-11, AV-12):** Reject frames with low focus sharpness or insufficient stone area *before* running `matcher.py` to eliminate false rejects and prevent blurry look-alike collisions.
