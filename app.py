"""Entry point for Vercel, which looks for an `app` variable in this file."""

from moto_copilot.main import create_app

app = create_app()
