# Testing
`python -m pytest tests` → 29 passed (Linux, Python 3.12, CPU torch). Covers auth/roles, upload validation, missing-model 409, inference+Grad-CAM pipeline, ownership checks, sequential scans, report/review/PDF.
Browser run (Playwright/Chromium): login → Brain MRI upload → Grad-CAM result → report → approve → models → history → logout, no console errors, using a random-weight fixture on synthetic noise (proves plumbing, not accuracy).
Not tested: Windows scripts, DICOM, real datasets/training, mobile layout, backend-disconnect UI, ViT.
