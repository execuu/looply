"""Asynchronous transport to the team-operated LOOPLY service."""

from urllib.parse import urlsplit

import httpx


class ClientError(Exception):
    """A user-facing service or connection failure."""

    def __init__(self, message: str, status: int = 0):
        super().__init__(message)
        self.status = status


def clean_url(value: str) -> str:
    """Validate a base URL before sending any credentials to it."""
    value = value.strip().rstrip("/")
    if not value:
        return ""
    try:
        parsed = urlsplit(value)
        valid = (
            parsed.scheme == "https"
            and parsed.hostname
            and not parsed.username
            and not parsed.password
            and not parsed.query
            and not parsed.fragment
            and not parsed.path
            and not any(ch.isspace() for ch in value)
        )
        if parsed.port is not None and parsed.port < 1:
            valid = False
    except ValueError:
        valid = False
    if not valid:
        raise ClientError("Enter an HTTPS server address, such as https://looply.example.edu.")
    return value


class LooplyClient:
    """Send application requests to one HTTPS origin using a server-issued credential."""

    def __init__(self, base_url: str = "", transport=None):
        self.base_url = clean_url(base_url)
        self.transport = transport

    async def send(self, method: str, path: str, payload=None, credential: str = "") -> dict:
        """Send one asynchronous request and translate failures into friendly messages."""
        if not self.base_url:
            raise ClientError("Add your team's HTTPS server address in Settings first.")
        headers = {"Authorization": f"Bearer {credential}"} if credential else {}
        try:
            async with httpx.AsyncClient(timeout=8, transport=self.transport) as connection:
                response = await connection.request(
                    method,
                    self.base_url + path,
                    json=payload,
                    headers=headers,
                )
        except httpx.RequestError as exc:
            raise ClientError(
                "Could not reach the server securely. Check the address, connection, and certificate."
            ) from exc
        if not response.is_success:
            try:
                body = response.json()
                message = body.get("detail") or body.get("message") or body.get("error")
            except (ValueError, AttributeError):
                message = None
            # Never show an upstream traceback or arbitrary error page.
            if not isinstance(message, str) or len(message) > 250 or "\n" in message:
                message = None
            defaults = {
                401: "Your credentials were not accepted. Please sign in again.",
                403: "Your account cannot perform this action.",
                404: "This record or service could not be found.",
                409: "The record changed. Reopen it and try again.",
                422: "Check the values you entered and try again.",
                503: "Protected services are unavailable. Contact the team operating the server.",
            }
            raise ClientError(
                message
                or defaults.get(
                    response.status_code, "The service could not complete this action."
                ),
                response.status_code,
            )
        if response.status_code == 204 or not response.content:
            return {}
        try:
            result = response.json()
        except ValueError as exc:
            raise ClientError("The server returned an unreadable response.") from exc
        if not isinstance(result, dict):
            raise ClientError("The server returned an unexpected response.")
        return result
