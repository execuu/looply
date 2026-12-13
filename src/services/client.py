"""Asynchronous transport to the team-operated LOOPLY service."""

import logging
import re
import ssl
from urllib.parse import urlsplit

import certifi
import httpx


class ClientError(Exception):
    """A user-facing service or connection failure."""

    def __init__(self, message: str, status: int = 0):
        super().__init__(message)
        self.status = status


class UnconfirmedWrite(ClientError):
    """The client has no reliable receipt for a submitted business operation."""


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


def classroom_trust(pem: str):
    """Validate one public CA certificate and add it to HTTPX's default trust roots."""
    pem = pem.strip()
    if not pem:
        return "", None
    message = "Paste one public CA certificate in PEM format, including its BEGIN and END CERTIFICATE lines."
    if len(pem) > 32768 or not re.fullmatch(
        r"-----BEGIN CERTIFICATE-----\s+[A-Za-z0-9+/=\s]+\s+-----END CERTIFICATE-----", pem
    ):
        raise ClientError(message)
    try:
        # Inspect this entry in isolation so existing trust roots cannot mask a leaf certificate.
        probe = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        probe.load_verify_locations(cadata=pem)
        if probe.cert_store_stats()["x509_ca"] != 1:
            raise ClientError("Choose a certificate authority (CA) certificate.")
        context = ssl.create_default_context(cafile=certifi.where())
        context.load_verify_locations(cadata=pem)
    except (ssl.SSLError, ValueError, UnicodeError) as exc:
        raise ClientError(message) from exc
    return pem, context


class LooplyClient:
    """Send application requests to one HTTPS origin using a server-issued credential."""

    def __init__(self, base_url: str = "", transport=None):
        self.base_url = clean_url(base_url)
        self.transport = transport
        self.ca_origin = ""
        self.ca_pem = ""
        self._classroom_context = None

    def configure(self, origin: str, pem: str = "") -> None:
        """Associate an optional additional public CA exclusively with this HTTPS origin."""
        origin = clean_url(origin)
        if pem and not origin:
            raise ClientError("Enter the server address before adding its classroom CA.")
        if origin == self.base_url and pem.strip() == self.ca_pem:
            return
        certificate, context = classroom_trust(pem)
        self.base_url = origin
        self.ca_origin = origin if certificate else ""
        self.ca_pem = certificate
        self._classroom_context = context

    async def send(self, method: str, path: str, payload=None, credential: str = "") -> dict:
        """Send one asynchronous request and translate failures into friendly messages."""
        origin = self.base_url
        if not origin:
            raise ClientError("Add your team's HTTPS server address in Settings first.")
        response_error = (
            UnconfirmedWrite
            if path.startswith("/api/commands/") and method == "POST"
            else ClientError
        )
        headers = {"Authorization": f"Bearer {credential}"} if credential else {}
        trust = self._classroom_context if self.ca_origin == origin else None
        try:
            async with httpx.AsyncClient(timeout=8, transport=self.transport,
                                        verify=trust if trust is not None else True) as connection:
                response = await connection.request(
                    method,
                    origin + path,
                    json=payload,
                    headers=headers,
                )
        except httpx.RequestError as exc:
            logging.getLogger("looply.ui").warning(
                "Service request failed (%s).", type(exc).__name__
            )
            raise response_error(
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
            failure = response_error if response.status_code >= 500 else ClientError
            raise failure(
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
            raise response_error("The server returned an unreadable response.") from exc
        if not isinstance(result, dict):
            raise response_error("The server returned an unexpected response.")
        return result
