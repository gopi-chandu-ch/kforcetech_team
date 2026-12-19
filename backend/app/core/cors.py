from ipaddress import IPv4Address, IPv4Network, ip_address
from urllib.parse import urlsplit

from fastapi import FastAPI
from starlette.middleware.cors import CORSMiddleware
from starlette.types import ASGIApp

from app.core.config import Settings


class PrivateNetworkCORSMiddleware(CORSMiddleware):
    def __init__(
        self,
        app: ASGIApp,
        *,
        frontend_port: int,
        lan_networks: tuple[IPv4Network, ...],
        **kwargs,
    ) -> None:
        self._frontend_port = frontend_port
        self._lan_networks = lan_networks
        super().__init__(app, **kwargs)

    def is_allowed_origin(self, origin: str) -> bool:
        if super().is_allowed_origin(origin):
            return True

        try:
            parsed = urlsplit(origin)
            address = ip_address(parsed.hostname or "")
            port = parsed.port
        except ValueError:
            return False

        if (
            parsed.scheme != "http"
            or parsed.path
            or parsed.query
            or parsed.fragment
            or parsed.username is not None
            or parsed.password is not None
            or port != self._frontend_port
            or not isinstance(address, IPv4Address)
        ):
            return False
        return any(address in network for network in self._lan_networks)


def configure_cors(app: FastAPI, settings: Settings) -> None:
    app.add_middleware(
        PrivateNetworkCORSMiddleware,
        allow_origins=settings.cors_origins_list(),
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
        frontend_port=settings.FRONTEND_PORT,
        lan_networks=settings.lan_cors_networks_list(),
    )
