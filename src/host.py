"""Trusted LAN host for the shared Flet web interface and native-client transport."""

import argparse
import importlib
import logging
import logging.handlers
import os
from pathlib import Path

import flet.fastapi as flet_web
import httpx
import uvicorn
from fastapi import APIRouter, Header, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app_info import VERSION
from main import start_workspace
from services.client import LooplyClient
from services.contracts import Payload, SecurityGateway, ServiceFailure

LOGGER = logging.getLogger("looply.host")


def load_gateway() -> SecurityGateway | None:
    """Load the fixed, student-authored integration point if it has been supplied."""
    try:
        module = importlib.import_module("security.gateway")
    except ModuleNotFoundError as exc:
        if exc.name in {"security", "security.gateway"}:
            LOGGER.warning("Gateway module is missing: %s", exc.name)
            return None
        raise
    return module.create_gateway()


def create_app(gateway: SecurityGateway | None = None):
    """Compose web and native routes with a single team-provided service boundary."""
    app = flet_web.FastAPI(
        title="LOOPLY", version=VERSION, docs_url=None, redoc_url=None, openapi_url=None
    )
    api = APIRouter()

    def service() -> SecurityGateway:
        if gateway is None:
            raise HTTPException(503, "Account services are awaiting the team security module.")
        return gateway

    @app.middleware("http")
    async def public_error_boundary(request: Request, next_handler):
        try:
            return await next_handler(request)
        except Exception as exc:  # noqa: BLE001 -- last-resort public HTTP boundary
            LOGGER.error("Host request failed (%s)", type(exc).__name__)
            return JSONResponse({"detail": "The service is temporarily unavailable."}, status_code=503)

    @app.exception_handler(ServiceFailure)
    async def expected_error(request: Request, exc: ServiceFailure):
        if exc.status not in {400, 401, 403, 404, 409, 422, 429, 503}:
            LOGGER.error("Unexpected gateway status")
            return JSONResponse({"detail": "The operation could not be completed."}, status_code=500)
        return JSONResponse({"detail": exc.message}, status_code=exc.status)

    @app.exception_handler(RequestValidationError)
    async def invalid_input(request: Request, exc: RequestValidationError):
        return JSONResponse({"detail": "Check the submitted fields."}, status_code=422)

    @api.get("/health")
    def health():
        return {
            "application": "LOOPLY", "version": VERSION,
            "accounts_available": gateway is not None,
            "bootstrap_available": gateway.bootstrap_available() if gateway is not None else False,
        }

    @api.post("/bootstrap")
    def bootstrap(fields: Payload):
        return service().bootstrap(fields)

    @api.post("/login")
    def login(fields: Payload):
        return service().login(fields)

    @api.post("/register")
    def register(fields: Payload):
        return service().register(fields)

    @api.post("/logout")
    def logout(authorization: str = Header(default="")):
        return service().logout(authorization)

    @api.get("/workspace")
    def workspace(authorization: str = Header(default="")):
        return service().workspace(authorization)

    @api.post("/commands/{operation}")
    def command(operation: str, fields: Payload, authorization: str = Header(default="")):
        return service().command(authorization, operation, fields)

    app.include_router(api, prefix="/api")
    async def browser_session(page):
        # Web clients use the same routes as native ones, inside the trusted process.
        client = LooplyClient("https://looply.internal", transport=httpx.ASGITransport(app=app))
        await start_workspace(page, hosted_client=client)

    app.mount("/", flet_web.app(browser_session, app_name="LOOPLY", app_short_name="LOOPLY", no_cdn=True))
    return app


def run() -> None:
    """Start the host on loopback or serve the LAN with a trusted TLS certificate."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--certfile")
    parser.add_argument("--keyfile")
    args = parser.parse_args()
    if bool(args.certfile) != bool(args.keyfile):
        parser.error("Supply both TLS certificate and key.")
    if args.host not in {"127.0.0.1", "::1", "localhost"} and not args.certfile:
        parser.error("Supply a trusted TLS certificate and key to serve other devices.")
    root = Path(os.getenv("XDG_DATA_HOME") or Path.home() / ".local" / "share") / "looply"
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    logging.basicConfig(level=logging.INFO, handlers=[
        logging.handlers.RotatingFileHandler(root / "host.log", maxBytes=1_000_000, backupCount=2),
        logging.StreamHandler(),
    ])
    uvicorn.run(create_app(load_gateway()), host=args.host, port=args.port,
                ssl_certfile=args.certfile, ssl_keyfile=args.keyfile, access_log=False)


if __name__ == "__main__":
    run()
