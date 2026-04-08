from __future__ import annotations

from dataclasses import dataclass
import json
import os


@dataclass(slots=True)
class AppSettings:
    app_name: str = "OpenITS Server"
    phase: str = "0A"
    city_id: str = "seoul-demo"
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    database_url: str = "sqlite+pysqlite:///./openits.db"
    mqtt_host: str = "mosquitto"
    mqtt_port: int = 1883
    mqtt_keepalive: int = 30
    command_api_key: str = "openits-phase0a-dev-key"
    allowed_origins_csv: str = "http://localhost:3000,http://127.0.0.1:3000"
    operator_certificates_json: str = "[]"

    @classmethod
    def from_env(cls) -> "AppSettings":
        defaults = cls()
        return cls(
            app_name=os.getenv("OPENITS_APP_NAME", defaults.app_name),
            phase=os.getenv("OPENITS_PHASE", defaults.phase),
            city_id=os.getenv("OPENITS_CITY_ID", defaults.city_id),
            api_host=os.getenv("OPENITS_API_HOST", defaults.api_host),
            api_port=int(os.getenv("OPENITS_API_PORT", str(defaults.api_port))),
            database_url=os.getenv("OPENITS_DATABASE_URL", defaults.database_url),
            mqtt_host=os.getenv("OPENITS_MQTT_HOST", defaults.mqtt_host),
            mqtt_port=int(os.getenv("OPENITS_MQTT_PORT", str(defaults.mqtt_port))),
            mqtt_keepalive=int(os.getenv("OPENITS_MQTT_KEEPALIVE", str(defaults.mqtt_keepalive))),
            command_api_key=os.getenv("OPENITS_COMMAND_API_KEY", defaults.command_api_key),
            allowed_origins_csv=os.getenv("OPENITS_ALLOWED_ORIGINS", defaults.allowed_origins_csv),
            operator_certificates_json=os.getenv(
                "OPENITS_OPERATOR_CERTIFICATES",
                defaults.operator_certificates_json,
            ),
        )

    def allowed_origins(self) -> list[str]:
        return [item.strip() for item in self.allowed_origins_csv.split(",") if item.strip()]

    def operator_certificates(self) -> list[dict[str, str]]:
        try:
            parsed = json.loads(self.operator_certificates_json)
        except json.JSONDecodeError:
            return []
        if not isinstance(parsed, list):
            return []
        normalized: list[dict[str, str]] = []
        for item in parsed:
            if not isinstance(item, dict):
                continue
            fingerprint = str(item.get("fingerprint", "")).strip()
            operator_id = str(item.get("operator_id", "")).strip()
            role = str(item.get("role", "")).strip() or "operator"
            if not fingerprint or not operator_id:
                continue
            normalized.append(
                {
                    "fingerprint": fingerprint,
                    "operator_id": operator_id,
                    "role": role,
                }
            )
        return normalized
