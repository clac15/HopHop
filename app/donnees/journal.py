"""Écrire une ligne dans la table Journal (actions sensibles)."""
from flask import request
from flask_login import current_user

from donnees import db
from donnees.modeles import Journal


def journaliser(action: str, cible: str = "", utilisateur_id: int | None = None) -> None:
    """Enregistre qui a fait quoi, sur quoi, et depuis quelle adresse IP.

    Sans utilisateur précisé, on prend la personne connectée (s'il y en a une).
    """
    if utilisateur_id is None and current_user.is_authenticated:
        utilisateur_id = current_user.id
    db.session.add(Journal(
        utilisateur_id=utilisateur_id,
        action=action,
        cible=cible[:255],
        adresse_ip=request.remote_addr or "",
    ))
    db.session.commit()
