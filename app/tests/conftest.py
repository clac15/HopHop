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

    app = create_app({
        "SECRET_KEY": "test",
        "SQLALCHEMY_DATABASE_URI": url,
        "TESTING": True,
        "WTF_CSRF_ENABLED": False,       # les tests envoient les formulaires sans jeton (sauf test dédié)
        "SESSION_COOKIE_SECURE": False,  # le client de test parle en http
    })
    with app.app_context():
        db.drop_all()
        db.create_all()
        yield app
        db.session.rollback()
        db.drop_all()


@pytest.fixture
def client(app_base):
    return app_base.test_client()


@pytest.fixture
def comptes(app_base):
    """Un chauffeur, une chauffeuse et une exploitante, mot de passe « secret-de-test »."""
    from donnees import db
    from donnees.modeles import Utilisateur

    crees = {}
    for cle, email, nom, role in [
        ("paul", "paul@exemple.fr", "Paul", "chauffeur"),
        ("lea", "lea@exemple.fr", "Léa", "chauffeur"),
        ("nora", "nora@exemple.fr", "Nora", "exploitant"),
    ]:
        u = Utilisateur(email=email, nom=nom, role=role)
        u.definir_mot_de_passe("secret-de-test")
        db.session.add(u)
        crees[cle] = u
    db.session.commit()
    return crees


def se_connecter(client, email, mot_de_passe="secret-de-test"):
    return client.post("/connexion", data={"email": email, "mot_de_passe": mot_de_passe})
