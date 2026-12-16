from functools import lru_cache
from supabase import create_client, Client
from app.core.config import get_settings

@lru_cache
def get_admin_supabase() -> Client:
    return create_client(str(get_settings().supabase_url), get_settings().supabase_secret_key)
