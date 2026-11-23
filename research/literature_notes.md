# Literature & Standards Reference Notes

## 1. Optical Physically Unclonable Functions (O-PUFs)
* **Core Concept:** Optical PUFs rely on random, uncontrollable microstructural variations formed during natural or manufacturing processes. When probed with light, they produce a complex, non-reproducible optical response (challenge-response behavior) that cannot be cloned even with full knowledge of the structure.
* **Application to Ammolite:** Natural Ammolite consists of microscopic stacked aragonite platelets and unique surface/subsurface fracture networks.
  * **Static Structural Fingerprint:** Fracture lines and platelet boundaries act as high-entropy spatial features (captured in greyscale by `matcher.py`).
  * **Dynamic Optical Response:** Thin-film interference across varying platelet thicknesses produces angle-dependent structural iridescence (used for liveness verification).

## 2. ISO/IEC 30107 — Presentation Attack Detection (PAD)
* **Presentation Attack (PA):** Presentation to the capture subsystem with the goal of interfering with the operation of the authentication system (impersonating an enrolled specimen).
* **Presentation Attack Instrument (PAI):** The physical or digital artifact used in a presentation attack (e.g., mobile screen display, high-res 2D print, synthetic resin replica, spliced digital image).
* **Key Evaluation Metrics for Final Report:**
  * **APCER (Attack Presentation Classification Error Rate):** Proportion of attack presentations incorrectly accepted as genuine (currently `83%` for `matcher.py` alone; `0%` on single-axis tests when paired with `detector.py`).
  * **BPCER (Bona Fide Presentation Classification Error Rate):** Proportion of genuine presentations incorrectly rejected (currently `9%` across all normal variations due to strong blur and tight crops).

## 3. References & Standards
1. **ISO/IEC 30107-1 & 30107-3:** *Information technology — Biometric presentation attack detection — Part 1: Framework & Part 3: Testing and reporting.*
2. **Pappu, R., Recht, B., Taylor, J., & Gershenfeld, N. (2002):** *Physical One-Way Functions.* Science, 297(5589), 2026–2030. (Foundational O-PUF challenge-response principles).
3. **Myshak, K., et al.:** *Gemological and structural interference properties of Canadian Ammolite (aragonite shell nacre).* (Basis for separating structural fracture matching from angle-dependent iridescence).
