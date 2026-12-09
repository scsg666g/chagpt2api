from __future__ import annotations

from contextlib import asynccontextmanager
from threading import Event

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware

from api import accounts, ai, image_tasks, system
from api.errors import install_exception_handlers
from api.generation_admission import GenerationAdmissionMiddleware
from api.support import start_limited_account_watcher
from api.web_assets import find_web_asset, load_web_assets
from services.backup_service import backup_service
from services.config import config
from services.image_service import start_image_cleanup_scheduler


def create_app() -> FastAPI:
    app_version = config.app_version
    web_assets = load_web_assets()

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        stop_event = Event()
        thread = start_limited_account_watcher(stop_event)
        cleanup_thread = start_image_cleanup_scheduler(stop_event)
        backup_service.start()
        config.cleanup_old_images()
        try:
            yield
        finally:
            stop_event.set()
            thread.join(timeout=1)
            cleanup_thread.join(timeout=1)
            backup_service.stop()

    app = FastAPI(title="chatgpt2api", version=app_version, lifespan=lifespan)
    install_exception_handlers(app)
    app.add_middleware(GenerationAdmissionMiddleware, limit=lambda: config.generation_request_limit)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(ai.create_router())
    app.include_router(accounts.create_router())
    app.include_router(image_tasks.create_router())
    app.include_router(system.create_router(app_version))

    @app.api_route("/{full_path:path}", methods=["GET", "HEAD"], include_in_schema=False)
    async def serve_web(full_path: str, request: Request):
        asset = find_web_asset(web_assets, full_path)
        if asset is not None:
            return asset.response(request)
        if full_path.strip("/").startswith("_next/"):
            raise HTTPException(status_code=404, detail="Not Found")
        fallback = find_web_asset(web_assets, "")
        if fallback is None:
            raise HTTPException(status_code=404, detail="Not Found")
        return fallback.response(request)

    return app
