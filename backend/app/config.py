from app.core.config import get_settings, Settings, BACKEND_DIR
_settings = get_settings()
# Back-compat names used by existing code
PORT = _settings.PORT
HOST = _settings.HOST
CLIENT_ORIGIN = _settings.cors_origins_list()[0] if _settings.cors_origins_list() else "http://localhost:5173"
SUPABASE_URL = _settings.SUPABASE_URL.rstrip("/")
SUPABASE_PUBLISHABLE_KEY = _settings.SUPABASE_PUBLISHABLE_KEY
SUPABASE_DB_HOST = _settings.SUPABASE_DB_HOST
SUPABASE_DB_PORT = _settings.SUPABASE_DB_PORT
SUPABASE_DB_NAME = _settings.SUPABASE_DB_NAME
SUPABASE_DB_USER = _settings.SUPABASE_DB_USER
SUPABASE_DB_PASSWORD = _settings.SUPABASE_DB_PASSWORD
_ca = _settings.resolved_ssl_ca_path()
SUPABASE_DB_SSL_CA_PATH = _ca
