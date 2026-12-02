"""Point d'entrée pour Gunicorn : gunicorn --chdir app wsgi:app"""
from web import create_app

app = create_app()
