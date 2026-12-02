"""Adresses de santé : surveillées par Kubernetes et par scripts/verifier.sh."""
from flask import Blueprint, current_app, jsonify
from sqlalchemy import text

from donnees import db

bp = Blueprint("sante", __name__)


@bp.get("/sante/vivant")
def vivant():
    """Le processus répond. Ne touche pas la base : une panne de PostgreSQL ne doit pas relancer l'application."""
    return jsonify(application="ok")


@bp.get("/sante")
def sante():
    """L'application et la base répondent (T-20 : « base KO » si PostgreSQL est arrêté)."""
    try:
        db.session.execute(text("SELECT 1"))
        return jsonify(application="ok", base="ok")
    except Exception:
        db.session.rollback()
        current_app.logger.exception("Base de données injoignable")
        return jsonify(application="ok", base="KO"), 503
