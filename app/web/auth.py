"""Connexion, déconnexion et contrôle des rôles (F-01, RM-08)."""
from functools import wraps

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user
from flask_wtf import FlaskForm
from wtforms import EmailField, PasswordField
from wtforms.validators import DataRequired

from donnees import db
from donnees.journal import journaliser
from donnees.modeles import Utilisateur

bp = Blueprint("auth", __name__)


class FormulaireConnexion(FlaskForm):
    email = EmailField("Email", validators=[DataRequired()])
    mot_de_passe = PasswordField("Mot de passe", validators=[DataRequired()])


def page_d_accueil(utilisateur: Utilisateur) -> str:
    """Chaque rôle arrive sur son propre tableau de bord."""
    return url_for("pages.exploitant") if utilisateur.role == "exploitant" else url_for("pages.tableau_chauffeur")


def role_requis(role: str):
    """À placer sous @login_required : refuse (403) et journalise si le rôle ne correspond pas."""
    def decorateur(vue):
        @wraps(vue)
        def verifiee(*args, **kwargs):
            if current_user.role != role:
                journaliser("acces_refuse", request.path)
                abort(403)
            return vue(*args, **kwargs)
        return verifiee
    return decorateur


@bp.route("/connexion", methods=["GET", "POST"])
def connexion():
    if current_user.is_authenticated:
        return redirect(page_d_accueil(current_user))

    formulaire = FormulaireConnexion()
    if formulaire.validate_on_submit():
        email = formulaire.email.data.strip().lower()
        utilisateur = db.session.scalar(db.select(Utilisateur).filter_by(email=email))
        if utilisateur and utilisateur.actif and utilisateur.verifier_mot_de_passe(formulaire.mot_de_passe.data):
            login_user(utilisateur)
            journaliser("connexion")
            return redirect(page_d_accueil(utilisateur))
        # Même message que l'email existe ou non : on ne révèle pas quels comptes existent
        journaliser("connexion_refusee", email, utilisateur.id if utilisateur else None)
        flash("Identifiants incorrects", "erreur")
    return render_template("connexion.html", formulaire=formulaire)


@bp.post("/deconnexion")
@login_required
def deconnexion():
    journaliser("deconnexion")
    logout_user()
    return redirect(url_for("auth.connexion"))
