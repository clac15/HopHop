"""Adresses de santé, testées sans base de données disponible."""
import pytest

from web import create_app

BASE_INJOIGNABLE = "postgresql+psycopg://personne:rien@127.0.0.1:1/aucune"


@pytest.fixture
def client():
    app = create_app({"SECRET_KEY": "test", "SQLALCHEMY_DATABASE_URI": BASE_INJOIGNABLE, "TESTING": True})
    return app.test_client()


def test_vivant_ne_depend_pas_de_la_base(client):
    r = client.get("/sante/vivant")
    assert r.status_code == 200
    assert r.get_json() == {"application": "ok"}


def test_sante_signale_base_ko(client):
    r = client.get("/sante")
    assert r.status_code == 503
    assert r.get_json() == {"application": "ok", "base": "KO"}


def test_configuration_manquante_refusee(monkeypatch):
    monkeypatch.delenv("SECRET_KEY", raising=False)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setattr("web.load_dotenv", lambda: None)
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        create_app()
