from __future__ import annotations

from dataclasses import dataclass

from fastapi import HTTPException, status

from openits_server.config import AppSettings


@dataclass(slots=True)
class OperatorIdentity:
    operator_id: str
    role: str
    auth_mode: str


class CommandAuthorizer:
    def __init__(self, settings: AppSettings):
        self.settings = settings
        self.certificates = {
            item["fingerprint"]: item for item in self.settings.operator_certificates()
        }

    def require_control_access(
        self,
        provided_key: str | None,
        operator_id: str | None,
        operator_role: str | None,
        cert_fingerprint: str | None,
    ) -> OperatorIdentity:
        if provided_key == self.settings.command_api_key:
            return OperatorIdentity(
                operator_id=operator_id or "dev-operator",
                role=operator_role or "operator",
                auth_mode="dev-key",
            )

        if cert_fingerprint:
            certificate = self.certificates.get(cert_fingerprint)
            if certificate is None:
                self._raise_forbidden("Unknown operator certificate")

            expected_operator_id = certificate["operator_id"]
            expected_role = certificate["role"]
            if operator_id and operator_id != expected_operator_id:
                self._raise_forbidden("Operator identity does not match certificate")
            if operator_role and operator_role != expected_role:
                self._raise_forbidden("Operator role does not match certificate")

            return OperatorIdentity(
                operator_id=expected_operator_id,
                role=expected_role,
                auth_mode="certificate",
            )

        self._raise_forbidden("Missing or invalid control credentials")

    def _raise_forbidden(self, detail: str) -> None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=detail,
        )
