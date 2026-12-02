"""Tableaux de bord du chauffeur et de l'exploitant (contenu complété aux étapes suivantes)."""
from flask import Blueprint, redirect, render_template
from flask_login import current_user, login_required

from web.auth import page_d_accueil, role_requis

bp = Blueprint("pages", __name__)


@bp.get("/")
@login_required
def tableau_chauffeur():
    if current_user.role != "chauffeur":
        return redirect(page_d_accueil(current_user))
    return render_template("tableau_chauffeur.html")


@bp.get("/exploitant")
@login_required
@role_requis("exploitant")
def exploitant():
    return render_template("exploitant.html")
