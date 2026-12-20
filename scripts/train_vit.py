"""Thin wrapper: python scripts/train_vit.py --task chest|brain [--quick] [--epochs N]"""
import sys, runpy
sys.argv += ["--arch", "vit_b_16"]
runpy.run_path(__file__.replace("train_vit.py", "train_classifier.py"), run_name="__main__")
