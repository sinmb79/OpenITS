from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from openits_server.api.routes import create_router
from openits_server.config import AppSettings
from openits_server.db import DatabaseRuntime
from openits_server.mqtt.bridge import MQTTBridge


def create_app(settings: AppSettings | None = None) -> FastAPI:
    resolved_settings = settings or AppSettings.from_env()
    database = DatabaseRuntime(resolved_settings.database_url)
    database.bootstrap()
    mqtt_bridge = MQTTBridge(resolved_settings)

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        try:
            mqtt_bridge.start(database)
        except Exception:
            _app.state.mqtt_bridge_error = True
        yield
        mqtt_bridge.stop()

    app = FastAPI(
        title=resolved_settings.app_name,
        version="0.1.0",
        summary="OpenITS Phase 0A FastAPI scaffold",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=resolved_settings.allowed_origins(),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.state.settings = resolved_settings
    app.state.database = database
    app.state.mqtt_bridge = mqtt_bridge
    app.include_router(create_router(resolved_settings, database, mqtt_bridge))
    return app


app = create_app()
