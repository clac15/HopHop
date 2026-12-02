"""Moteur de calcul des temps de conduite.

Fonctions pures : elles reçoivent des activités et renvoient un résultat,
sans base de données ni page web. C'est ce qui permet de les tester avec pytest.
"""
from dataclasses import dataclass
from datetime import datetime

from metier import regles


@dataclass
class Activite:
    type: str                    # conduite, pause, travail ou dispo
    debut: datetime
    fin: datetime | None = None  # None = activité en cours


@dataclass
class Infraction:
    regle: str     # identifiant du cahier des charges, par exemple "RM-01"
    message: str
    quand: datetime


@dataclass
class EtatPause:
    conduite_continue: int        # minutes conduites depuis la dernière pause valide
    avant_pause: int              # minutes avant la pause obligatoire (négatif = limite dépassée)
    infractions: list[Infraction]


# ---------- Outils ----------

def duree(debut: datetime, fin: datetime) -> int:
    """Durée en minutes entre deux instants."""
    return int((fin - debut).total_seconds() // 60)


def format_duree(minutes: int) -> str:
    """270 -> '4h30'"""
    signe = "-" if minutes < 0 else ""
    minutes = abs(minutes)
    return f"{signe}{minutes // 60}h{minutes % 60:02d}"


def _blocs(activites: list[Activite], maintenant: datetime) -> list[tuple[str, int, datetime]]:
    """Met les activités bout à bout, dans l'ordre, sous forme de blocs (type, durée, fin).

    - une activité en cours se termine « maintenant » ;
    - un trou entre deux activités compte comme une pause (le chauffeur ne travaillait pas) ;
    - deux pauses qui se suivent forment une seule pause.
    """
    blocs: list[tuple[str, int, datetime]] = []
    fin_precedente = None

    def ajouter(type_: str, minutes: int, fin: datetime) -> None:
        if blocs and blocs[-1][0] == type_ == "pause":
            blocs[-1] = ("pause", blocs[-1][1] + minutes, fin)
        else:
            blocs.append((type_, minutes, fin))

    for a in sorted(activites, key=lambda a: a.debut):
        fin = a.fin or maintenant
        if fin_precedente and a.debut > fin_precedente:
            ajouter("pause", duree(fin_precedente, a.debut), a.debut)
        ajouter(a.type, duree(a.debut, fin), fin)
        fin_precedente = fin
    return blocs


# ---------- RM-01 et RM-02 ----------

def etat_pause(activites: list[Activite], maintenant: datetime) -> EtatPause:
    """Conduite continue depuis la dernière pause valide, et infractions RM-01.

    Seule une pause valide (RM-02) remet le compteur à zéro. Le travail et la
    disponibilité ne sont pas de la conduite, mais ne sont pas non plus une pause :
    ils ne remettent pas le compteur à zéro.
    """
    compteur = 0
    premiere_partie_prise = False   # une pause de 15 min a déjà été prise (RM-02)
    fin_derniere_conduite = maintenant
    infractions: list[Infraction] = []

    def verifier_serie() -> None:
        if compteur > regles.CONDUITE_CONTINUE_MAX:
            infractions.append(Infraction(
                "RM-01", f"{format_duree(compteur)} de conduite sans pause valide", fin_derniere_conduite))

    for type_, minutes, fin in _blocs(activites, maintenant):
        if type_ == "conduite":
            compteur += minutes
            fin_derniere_conduite = fin
        elif type_ == "pause":
            pause_valide = minutes >= regles.PAUSE_COMPLETE or (
                premiere_partie_prise and minutes >= regles.PAUSE_SECONDE_PARTIE)
            if pause_valide:
                verifier_serie()
                compteur = 0
                premiere_partie_prise = False
            elif minutes >= regles.PAUSE_PREMIERE_PARTIE:
                premiere_partie_prise = True
    verifier_serie()

    return EtatPause(compteur, regles.CONDUITE_CONTINUE_MAX - compteur, infractions)
