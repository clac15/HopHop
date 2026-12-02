"""Création de l'application Flask : configuration, base de données et pages."""
import os

from dotenv import load_dotenv
from flask import Flask, render_template
from werkzeug.middleware.proxy_fix import ProxyFix

from donnees import db

TAILLE_MAX_ENVOI = 10 * 1024 * 1024  # 10 Mo (RM-15)


def create_app(config: dict | None = None) -> Flask:
    load_dotenv()  # en développement, lit le fichier .env ; en production, les variables viennent de Kubernetes
    app = Flask(__name__, template_folder="gabarits")
    app.config.update(
        SECRET_KEY=os.environ.get("SECRET_KEY"),
        SQLALCHEMY_DATABASE_URI=os.environ.get("DATABASE_URL"),
        MAX_CONTENT_LENGTH=TAILLE_MAX_ENVOI,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("COOKIE_SECURE", "1") == "1",
    )
    if config:
        app.config.update(config)

    manquants = [cle for cle in ("SECRET_KEY", "SQLALCHEMY_DATABASE_URI") if not app.config.get(cle)]
    if manquants:
        raise RuntimeError(f"Configuration manquante : {', '.join(manquants)} (voir .env.example)")

    # Derrière Traefik : lire la vraie adresse IP et le protocole (https) du client
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1)
    db.init_app(app)

    from web.sante import bp as sante
    app.register_blueprint(sante)

    @app.cli.command("init-db")
    def init_db():
        """Crée les tables manquantes : flask --app app/wsgi.py init-db"""
        import donnees.modeles  # noqa: F401  (déclare les tables auprès de SQLAlchemy)
        db.create_all()
        print("Tables créées.")

    @app.get("/")
    def accueil():
        return render_template("accueil.html")

    return app
