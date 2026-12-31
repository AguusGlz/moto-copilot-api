"""Punto de entrada para Vercel, que busca una variable `app` en este archivo."""

from moto_copilot.main import create_app

app = create_app()
