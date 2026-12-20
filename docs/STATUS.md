# Feature completion audit (v0.1)
| Feature | Status | Tested | Needs |
|---|---|---|---|
| Auth, roles, audit log, SQLite | Implemented | Automated + browser | — |
| Upload validation (JPG/PNG, size, corrupt, colour/blank) | Implemented | Automated | — |
| DICOM upload | Implemented, not tested | No | pydicom |
| ResNet50/VGG16/ViT inference | Implemented | Plumbing only (random-weight fixture) | Dataset + model training |
| Grad-CAM (ResNet50, VGG16) | Implemented | Automated + browser | ViT not implemented |
| Multi-label chest, thresholds, uncertain band | Implemented | Not on real data | Dataset + training |
| Dataset/EDA/training/evaluation scripts | Written | Syntax-checked only, never run on real data | Datasets |
| Structured report, review, PDF | Implemented | Automated + browser | — |
| Frontend pages | Implemented | One Chromium pass | — |
| Mobile layout | CSS written | Not tested | — |
| setup/start/stop .bat | Written | Not tested (no Windows) | — |
| Mask R-CNN segmentation | Not implemented | — | Pixel masks |
| Encoder-decoder/BioWordVec/AIMR reports, BLEU-4 | Not implemented | — | Open-I + training |
| Gemini VLM, zero-shot | Not implemented | — | API key + consent flow |
| Multi-agent architecture | Partial (sequential functions) | — | — |
| AWS EC2/S3/Lambda | Documented only | — | Your approval |
| Trained models, accuracy/Dice/BLEU results | None exist | — | Training |
