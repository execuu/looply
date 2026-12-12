"""Transport contract for the team's independently implemented security gateway."""

from typing import Any, Protocol

Payload = dict[str, Any]


class ServiceFailure(Exception):
    """A public, non-sensitive application failure supplied by the gateway."""

    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status
        self.message = message


class SecurityGateway(Protocol):
    """Student-owned services implement these calls, including their access checks."""

    def bootstrap_available(self) -> bool:
        """Report whether authorized first-administrator setup can be offered."""
        ...

    def bootstrap(self, fields: Payload) -> Payload:
        """Complete first-administrator setup at the authoritative service."""
        ...

    def login(self, fields: Payload) -> Payload:
        """Check submitted credentials and issue a short-lived credential."""
        ...

    def register(self, fields: Payload) -> Payload:
        """Register a pending student using server-controlled defaults."""
        ...

    def logout(self, credential: str) -> Payload:
        """End the session identified by the supplied credential."""
        ...

    def workspace(self, credential: str) -> Payload:
        """Return the stable account_id and the records and actions available to this session."""
        ...

    def command(self, credential: str, operation: str, fields: Payload) -> Payload:
        """Authorize, apply, and audit one supported business command."""
        ...
