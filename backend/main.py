import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from . import config, db
from .api.routes import router

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("radiasense")


@asynccontextmanager
async def lifespan(app):
    db.init_db()
    log.info("RadiaSense backend ready — docs at /docs")
    yield


app = FastAPI(title="RadiaSense API", version=config.APP_VERSION, lifespan=lifespan,
              description="Educational research prototype. Not a clinically validated diagnostic system.")
app.add_middleware(CORSMiddleware, allow_origins=config.CORS_ORIGINS, allow_credentials=False, allow_methods=["*"], allow_headers=["*"])


@app.exception_handler(Exception)
async def unhandled(request: Request, exc: Exception):
    log.exception("Unhandled error")
    db.log_error(request.url.path, exc)
    return JSONResponse({"detail": "Internal server error"}, status_code=500)


@app.get("/health")
def health():
    return {"status": "ok", "version": config.APP_VERSION}


app.include_router(router)
