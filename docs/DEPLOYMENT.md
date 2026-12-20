# Optional AWS deployment (not performed; costs money — get your own approval first)
1. EC2 (t3.medium+ Ubuntu): install Python 3.11, Node 20, nginx. Clone repo, `pip install -r requirements.txt`, copy trained weights to `trained_models/`.
2. Run backend: `uvicorn backend.main:app --host 127.0.0.1 --port 8000` under systemd; set `SECRET_KEY`, `CORS_ORIGINS`, `SEED_DEMO_USERS=0`.
3. Frontend: `cd frontend && VITE_API_URL=https://your-domain npm run build`; serve `dist/` with nginx and proxy `/api` & `/health` to port 8000; add HTTPS (Let's Encrypt).
4. S3/Lambda: not wired in. Possible later use: S3 for de-identified image storage, Lambda for resizing. Never upload real patient data.
Report a live URL only after you have deployed and verified it.
