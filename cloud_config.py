"""Explicit cloud settings. No secret defaults or network calls at import."""
import os
from urllib.parse import urlsplit

CLOUD = os.getenv('CYBEREMPATH_CLOUD') == '1'

def validate():
    if not CLOUD:
        if os.getenv('DATABASE_URL') or os.getenv('RENDER') == 'true':
            raise RuntimeError('Set CYBEREMPATH_CLOUD=1 for hosted deployment.')
        return
    url = os.getenv('DATABASE_URL', '')
    try:
        valid = urlsplit(url).scheme in ('postgresql', 'postgres') and bool(urlsplit(url).hostname)
    except ValueError:
        valid = False
    if not valid:
        raise RuntimeError('Set DATABASE_URL to the PostgreSQL connection URI.')
    if len(os.getenv('SECRET_KEY', '')) < 32:
        raise RuntimeError('Set a strong random SECRET_KEY (at least 32 characters).')
    if not 16 <= len(os.getenv('RESEARCHER_PASSWORD', '')) <= 256:
        raise RuntimeError('Set RESEARCHER_PASSWORD (16–256 characters).')


def allow_research():
    return not CLOUD or os.getenv('ALLOW_RESEARCH_DATA') == '1'
