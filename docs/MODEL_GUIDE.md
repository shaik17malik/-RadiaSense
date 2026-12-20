# Model guide
Models appear in the app as **available** only when a real trained checkpoint exists in `trained_models/`.
ImageNet weights are only the starting point for training; they are never used for predictions on their own.

```
python scripts/prepare_datasets.py --task brain
python scripts/train_resnet.py --task brain --quick     # ~minutes: checks the pipeline (poor accuracy expected)
python scripts/train_resnet.py --task brain --epochs 8  # full run (GPU recommended; CPU is slow)
python scripts/evaluate_models.py                        # writes <weights>.metrics.json on the TEST split
```
Same for `train_vgg.py` and `train_vit.py`, and `--task chest` for NIH ChestX-ray14 (multi-label, BCE with class-imbalance weights, validation-tuned thresholds).
Models trained with `--quick` are flagged "quick-mode" on the Model Performance page.

Grad-CAM: ResNet50 (`layer4`) and VGG16 (last conv). ViT: classification works, Grad-CAM/attention rollout not implemented.
