"""Vercel serverless function, served at /api."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from web import ApiHandler


class handler(ApiHandler):
    pass
