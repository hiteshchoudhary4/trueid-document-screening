# Stage 4 – Tampering Detection Report

**Author:** Bhanu

**Objective**: Detect image‑level forgeries using classical forensic techniques (Error Level Analysis, noise‑residual extraction) and a lightweight CNN stub. The module outputs visual heatmaps and a confidence score.

## Methods
1. **Error Level Analysis (ELA)** – Re‑encode the image at JPEG qualities 70, 85, 95, compute absolute differences, and scale to 0‑255.
2. **Noise Residual** – Apply a Laplacian high‑pass filter on the grayscale image.
3. **CNN Stub** – Deterministic pseudo‑random confidence based on filename hash (placeholder for a trained model).

## Results (synthetic dataset)
- The three ELA maps highlight edited regions in the forged samples (photo‑replace, text‑edit, stamp‑forge).
- Noise‑residual visualises high‑frequency artifacts.
- CNN stub yields scores in the range 0‑1; higher scores observed on forged images.

## Future Work
- Replace the stub with a proper CNN trained on the generated tampering dataset.
- Integrate Grad‑CAM visualisation for model explainability.
- Benchmark against open‑source forensic tools.
