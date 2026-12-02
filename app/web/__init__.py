"""Création de l'application Flask : configuration, base de données et pages."""
import os

import click
from dotenv import load_dotenv
from flask import Flask, render_template
from flask_login import LoginManager
from flask_wtf.csrf import CSRFProtect
from werkzeug.middleware.proxy_fix import ProxyFix

from donnees import db

TAILLE_MAX_ENVOI = 10 * 1024 * 1024  # 10 Mo (RM-15)

gestion_connexion = LoginManager()
gestion_connexion.login_view = "auth.connexion"          # page où renvoyer une personne non connectée
gestion_connexion.login_message = "Connectez-vous pour accéder à cette page."
csrf = CSRFProtect()                                     # jeton anti-CSRF sur chaque formulaire


def create_app(config: dict | None = None) -> Flask:
    load_dotenv()  # en développement, lit le fichier .env ; en production, les variables viennent de Kubernetes
    app = Flask(__name__, template_folder="gabarits", static_folder="statique")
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
    gestion_connexion.init_app(app)
    csrf.init_app(app)

    from donnees.modeles import Utilisateur

    @gestion_connexion.user_loader
    def charger_utilisateur(identifiant: str):
        """À chaque page, Flask-Login retrouve la personne connectée grâce à l'id gardé dans la session."""
        return db.session.get(Utilisateur, int(identifiant))

    from web.auth import bp as auth
    from web.pages import bp as pages
    from web.sante import bp as sante
    app.register_blueprint(auth)
    app.register_blueprint(pages)
    app.register_blueprint(sante)

    @app.errorhandler(403)
    def acces_refuse(_erreur):
        return render_template("erreur.html", titre="Accès refusé",
                               message="Vous n'avez pas le droit d'ouvrir cette page."), 403

    @app.errorhandler(404)
    def page_absente(_erreur):
        return render_template("erreur.html", titre="Page introuvable",
                               message="Cette page n'existe pas."), 404

    @app.cli.command("init-db")
    def init_db():
        """Crée les tables manquantes : flask --app app/wsgi.py init-db"""
        db.create_all()
        print("Tables créées.")

    @app.cli.command("creer-utilisateur")
    @click.argument("email")
    @click.argument("nom")
    @click.argument("role", type=click.Choice(["chauffeur", "exploitant"]))
    @click.password_option("--mot-de-passe", prompt="Mot de passe")
    def creer_utilisateur(email, nom, role, mot_de_passe):
        """Crée un compte : flask --app app/wsgi.py creer-utilisateur EMAIL NOM ROLE"""
        utilisateur = Utilisateur(email=email.strip().lower(), nom=nom, role=role)
        utilisateur.definir_mot_de_passe(mot_de_passe)
        db.session.add(utilisateur)
        db.session.commit()
        print(f"Compte {role} créé : {utilisateur.email}")

    return app
