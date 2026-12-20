# Limitations (read before demonstrating)
- Educational prototype. Not clinically validated; no regulatory approval; not HIPAA-certified.
- No trained models or datasets are included. Metrics shown are only those you measure yourself.
- Modality check is basic (grayscale/contrast); the app cannot prove an image is truly an X-ray or MRI.
- Segmentation (Mask R-CNN), learned report generation (BioWordVec/Open-I, AIMR-MediTell-inspired), Gemini VLM and zero-shot modules are **not implemented** in v0.1. Grad-CAM is not a segmentation mask.
- ViT has no explainability method yet. DICOM needs `pydicom` (requirements-advanced.txt) and is untested.
- Multi-agent (MedXpert-CAD-inspired) architecture: only the validation → inference → explainability → report flow exists as plain functions, not separate agents.
- AWS deployment is documented only, not performed.
