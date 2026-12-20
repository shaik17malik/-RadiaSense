# Architecture
Browser (React/Vite) → REST + JWT → FastAPI → preprocessing (validate, PNG re-encode) → model_manager (lazy load, cache, availability) → inference (sigmoid/softmax, thresholds, uncertain band) → Grad-CAM → files + SQLite → report_generator → pdf_export.
Workflow: login → upload → validate → select model → preprocess → infer → Grad-CAM → store → report → human review → PDF.
