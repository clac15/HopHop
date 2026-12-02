"""Outils partagés par les tests qui ont besoin d'une vraie base PostgreSQL.

Ils utilisent une base séparée (TEST_DATABASE_URL dans .env), vidée à chaque test.
Sans cette variable, ces tests sont sautés au lieu d'échouer.
"""
import os

import pytest
from dotenv import load_dotenv

load_dotenv()


@pytest.fixture
def app_base():
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL absent du fichier .env")

    from donnees import db
    import donnees.modeles  # noqa: F401
    from web import create_app

    app = create_app({"SECRET_KEY": "test", "SQLALCHEMY_DATABASE_URI": url, "TESTING": True})
    with app.app_context():
        db.drop_all()
        db.create_all()
        yield app
        db.session.rollback()
        db.drop_all()
