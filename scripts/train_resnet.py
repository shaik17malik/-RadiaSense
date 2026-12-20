"""Thin wrapper: python scripts/train_resnet.py --task chest|brain [--quick] [--epochs N]"""
import sys, runpy
sys.argv += ["--arch", "resnet50"]
runpy.run_path(__file__.replace("train_resnet.py", "train_classifier.py"), run_name="__main__")
