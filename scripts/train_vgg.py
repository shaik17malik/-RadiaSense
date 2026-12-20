"""Thin wrapper: python scripts/train_vgg.py --task chest|brain [--quick] [--epochs N]"""
import sys, runpy
sys.argv += ["--arch", "vgg16"]
runpy.run_path(__file__.replace("train_vgg.py", "train_classifier.py"), run_name="__main__")
