# Spoof-Testing Framework & Evaluation Procedures

## 1. Purpose & Scope
This document defines the repeatable testing procedures used to evaluate the proposed Ammolite optical authentication pipeline (`src/detector.py` + `src/matcher.py`). The framework assesses three operational requirements aligned with ISO/IEC 30107-3 Presentation Attack Detection (PAD) principles:
1. **Bona Fide Consistency:** Recognizing the same specimen across normal environmental and capture variations (lighting, viewing angle, rotation, crop, mild defocus, and sensor grain).
2. **Impostor Discrimination:** Rejecting distinct Ammolite specimens and visually similar look-alike patterns.
3. **Presentation Attack Detection (PAD):** Blocking digital and physical replay spoofs (phone screens, blurred screens, JPEG copies, and cut-and-paste composites).

---

## 2. Environment & Dataset Setup

### 2.1 Software Environment
All experiments run inside a pinned Python virtual environment (`requirements.txt`) using OpenCV (`opencv-python`), `scikit-image`, `NumPy`, `SciPy`, `Matplotlib`, and `Pillow`.

```bash
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp config.example.yaml config.yaml
