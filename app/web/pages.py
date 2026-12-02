"""Tableaux de bord du chauffeur (F-02 à F-04) et de l'exploitant."""
from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from donnees import activites
from metier.calculs import format_duree
from metier.regles import TYPES_ACTIVITE
from web.auth import page_d_accueil, role_requis

bp = Blueprint("pages", __name__)

LIBELLES = {"conduite": "Conduite", "pause": "Pause", "travail": "Autre travail", "dispo": "Disponibilité"}


@bp.app_template_filter("duree")
def filtre_duree(minutes: int) -> str:
    """Dans les gabarits : {{ 270 | duree }} -> 4h30"""
    return format_duree(minutes)


@bp.app_template_filter("heure")
def filtre_heure(dt) -> str:
    return dt.strftime("%H:%M") if dt else ""


@bp.get("/")
@login_required
def tableau_chauffeur():
    if current_user.role != "chauffeur":
        return redirect(page_d_accueil(current_user))
    b = activites.bilan_du_chauffeur(current_user.id)
    return render_template("tableau_chauffeur.html", b=b, libelles=LIBELLES)


@bp.post("/activites/demarrer")
@login_required
@role_requis("chauffeur")
def demarrer_activite():
    type_ = request.form.get("type", "")
    if type_ not in TYPES_ACTIVITE:
        flash("Type d'activité inconnu.", "erreur")
    else:
        activites.demarrer(current_user.id, type_)
    return redirect(url_for("pages.tableau_chauffeur"))


@bp.post("/activites/terminer")
@login_required
@role_requis("chauffeur")
def terminer_journee():
    if activites.terminer_journee(current_user.id):
        flash("Journée terminée. Bon repos !", "succes")
    return redirect(url_for("pages.tableau_chauffeur"))


@bp.get("/exploitant")
@login_required
@role_requis("exploitant")
def exploitant():
    return render_template("exploitant.html")
