# Stage 3 – Dataset Generation Report

**Objective**: Generate synthetic forged images for tampering detection training and evaluation.

- **Categories created**:
  1. `photo_replace` – portrait region swapped with a random face.
  2. `text_edit` – random textual block altered on the MRZ.
  3. `stamp_forge` – fake official stamp overlaid.
- **Generation script**: `training/generate_dataset.py` produces *N* images per category (default *10*). Images retain the original passport resolution (1400×980) and are saved under `training/generated/<category>/` with filenames like `specimen_001_photo_replace.jpg`.
- **Quality check**: each generated image is inspected for:
  - Correct JPEG dimensions.
  - Presence of the synthetic alteration (visual inspection).
  - No corruption (OpenCV can read the file).

**Results** (default `--count 10`): 30 forged images generated, stored in `training/generated/`.

**Next steps**: use these images to train the tampering CNN (Stage 4) and to evaluate detection performance.
