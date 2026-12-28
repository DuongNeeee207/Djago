import os
from django.conf import settings


def get_supabase_client():
    """
    Trả về Supabase Client nếu đã cấu hình SUPABASE_URL và SUPABASE_KEY.
    Trả về None nếu chưa cài đặt thư viện `supabase` hoặc chưa cấu hình env.
    """
    url = getattr(settings, 'SUPABASE_URL', '') or os.environ.get('SUPABASE_URL', '')
    key = getattr(settings, 'SUPABASE_KEY', '') or os.environ.get('SUPABASE_KEY', '')
    if not url or not key:
        return None

    try:
        from supabase import create_client
        return create_client(url, key)
    except ImportError:
        return None
