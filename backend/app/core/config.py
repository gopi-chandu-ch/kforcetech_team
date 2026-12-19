from ipaddress import IPv4Network, ip_network
from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[2]
PRIVATE_IPV4_NETWORKS = ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BACKEND_DIR / ".env", env_file_encoding="utf-8", extra="ignore")

    APP_NAME: str = "KforceTech ATS API"
    APP_VERSION: str = "1.0.0"
    ENV: str = "development"
    HOST: str = "0.0.0.0"
    PORT: int = 4000
    FRONTEND_PORT: int = Field(default=5173, ge=1, le=65535)
    DEBUG: bool = False

    DATABASE_URL: str = ""
    # Legacy/Supabase settings (kept for compatibility)
    SUPABASE_URL: str = ""
    SUPABASE_PUBLISHABLE_KEY: str = ""
    SUPABASE_DB_HOST: str = ""
    SUPABASE_DB_PORT: int = 5432
    SUPABASE_DB_NAME: str = "postgres"
    SUPABASE_DB_USER: str = ""
    SUPABASE_DB_PASSWORD: str = ""
    SUPABASE_DB_SSL_CA_PATH: str = "./certs/prod-ca-2021.crt"

    JWT_SECRET_KEY: str = "development-only-replace-this-with-a-random-secret"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=60, ge=1, le=1440)
    REFRESH_TOKEN_EXPIRE_DAYS: int = Field(default=7, ge=1, le=90)

    CORS_ORIGINS: str = ""
    LAN_CORS_NETWORKS: str = ",".join(PRIVATE_IPV4_NETWORKS)
    UPLOAD_DIR: str = "./uploads"
    MAX_UPLOAD_SIZE_MB: int = 10

    @model_validator(mode="after")
    def validate_jwt_secret(self):
        if self.ENV.lower() in {"production", "prod"} and (
            len(self.JWT_SECRET_KEY) < 32
            or "replace-this" in self.JWT_SECRET_KEY
            or self.JWT_SECRET_KEY.startswith("replace-with-")
        ):
            raise ValueError("Production JWT_SECRET_KEY must be a non-placeholder secret of at least 32 characters.")
        return self

    def cors_origins_list(self) -> list[str]:
        local_origins = [
            f"http://localhost:{self.FRONTEND_PORT}",
            f"http://127.0.0.1:{self.FRONTEND_PORT}",
        ]
        configured_origins = [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]
        if "*" in configured_origins:
            raise ValueError("CORS_ORIGINS must contain explicit origins, not '*'.")
        return list(dict.fromkeys([*local_origins, *configured_origins]))

    def lan_cors_networks_list(self) -> tuple[IPv4Network, ...]:
        private_networks = tuple(ip_network(network) for network in PRIVATE_IPV4_NETWORKS)
        networks: list[IPv4Network] = []
        for value in self.LAN_CORS_NETWORKS.split(","):
            cidr = value.strip()
            if not cidr:
                continue
            network = ip_network(cidr, strict=True)
            if network.version != 4 or not any(network.subnet_of(private) for private in private_networks):
                raise ValueError("LAN_CORS_NETWORKS must contain only IPv4 subnets within RFC1918 ranges.")
            networks.append(network)
        return tuple(networks)

    def resolved_upload_dir(self) -> Path:
        p = Path(self.UPLOAD_DIR)
        if not p.is_absolute():
            p = (BACKEND_DIR / p).resolve()
        return p

    def resolved_ssl_ca_path(self) -> Path | None:
        if not self.SUPABASE_DB_SSL_CA_PATH:
            return None
        p = Path(self.SUPABASE_DB_SSL_CA_PATH)
        if not p.is_absolute():
            p = (BACKEND_DIR / p).resolve()
        return p

    def sqlalchemy_database_url(self) -> str:
        if self.DATABASE_URL:
            return self.DATABASE_URL
        if self.SUPABASE_DB_HOST and self.SUPABASE_DB_USER and self.SUPABASE_DB_PASSWORD:
            from urllib.parse import quote_plus
            user = quote_plus(self.SUPABASE_DB_USER)
            pwd = quote_plus(self.SUPABASE_DB_PASSWORD)
            host = self.SUPABASE_DB_HOST
            port = self.SUPABASE_DB_PORT
            name = self.SUPABASE_DB_NAME
            return f"postgresql+psycopg2://{user}:{pwd}@{host}:{port}/{name}"
        return ""

@lru_cache
def get_settings() -> Settings:
    return Settings()
