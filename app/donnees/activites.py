"""Démarrer et terminer les activités d'un chauffeur (F-02, RM-06)."""
from datetime import datetime, timedelta

from donnees import db
from donnees.modeles import Activite
from metier import calculs

HISTORIQUE_JOURS = 15   # assez pour couvrir la semaine en cours et la précédente


def maintenant() -> datetime:
    """Heure locale, à la seconde près."""
    return datetime.now().replace(microsecond=0)


def activite_en_cours(chauffeur_id: int) -> Activite | None:
    return db.session.scalar(db.select(Activite).filter_by(chauffeur_id=chauffeur_id, fin=None))


def demarrer(chauffeur_id: int, type_: str, quand: datetime | None = None) -> Activite:
    """RM-06 : démarrer une activité termine la précédente, à la même seconde.

    Si l'activité en cours vient de commencer à cette seconde précise (double appui),
    on change simplement son type au lieu d'en créer une de durée nulle.
    """
    quand = quand or maintenant()
    precedente = activite_en_cours(chauffeur_id)
    if precedente and precedente.debut >= quand:
        precedente.type = type_
        db.session.commit()
        return precedente
    if precedente:
        precedente.fin = quand
    nouvelle = Activite(chauffeur_id=chauffeur_id, type=type_, debut=quand)
    db.session.add(nouvelle)
    db.session.commit()
    return nouvelle


def terminer_journee(chauffeur_id: int, quand: datetime | None = None) -> bool:
    """Termine l'activité en cours. Renvoie False s'il n'y en avait pas."""
    quand = quand or maintenant()
    en_cours = activite_en_cours(chauffeur_id)
    if not en_cours:
        return False
    if en_cours.debut >= quand:          # activité commencée à l'instant : on l'annule
        db.session.delete(en_cours)
    else:
        en_cours.fin = quand
    db.session.commit()
    return True


def bilan_du_chauffeur(chauffeur_id: int, quand: datetime | None = None) -> calculs.Bilan:
    """Charge les activités récentes du chauffeur et calcule son bilan avec le moteur."""
    quand = quand or maintenant()
    lignes = db.session.scalars(
        db.select(Activite)
        .filter(Activite.chauffeur_id == chauffeur_id,
                Activite.debut >= quand - timedelta(days=HISTORIQUE_JOURS))
        .order_by(Activite.debut)
    )
    activites = [calculs.Activite(a.type, a.debut, a.fin) for a in lignes]
    return calculs.bilan(activites, quand)
