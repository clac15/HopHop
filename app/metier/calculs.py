"""Moteur de calcul des temps de conduite.

Fonctions pures : elles reçoivent des activités et renvoient un résultat,
sans base de données ni page web. C'est ce qui permet de les tester avec pytest.
"""
from dataclasses import dataclass, field
from datetime import datetime, timedelta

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
    - un trou entre deux activités, ou depuis la dernière activité terminée jusqu'à
      maintenant, compte comme une pause (le chauffeur ne travaillait pas) ;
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
    if fin_precedente and maintenant > fin_precedente:
        ajouter("pause", duree(fin_precedente, maintenant), maintenant)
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


# ---------- RM-03 : conduite par journée ----------

@dataclass
class Journee:
    """Une journée de travail : tout ce qui se passe entre deux repos d'au moins 9h."""
    debut: datetime
    conduite: int = 0
    fin_conduite: datetime | None = None
    terminee: bool = False   # un repos de 9h l'a déjà suivie


def semaine(dt: datetime) -> tuple[int, int]:
    """Numéro de semaine (année, semaine) : la semaine va du lundi au dimanche."""
    annee, numero, _ = dt.isocalendar()
    return annee, numero


def decouper_journees(activites: list[Activite], maintenant: datetime) -> list[Journee]:
    journees: list[Journee] = []
    courante = None
    for type_, minutes, fin in _blocs(activites, maintenant):
        if type_ == "pause" and minutes >= regles.REPOS_JOURNALIER_MIN:
            if courante:
                courante.terminee = True
            courante = None
            continue
        if courante is None:
            if type_ == "pause":
                continue
            courante = Journee(debut=fin - timedelta(minutes=minutes))
            journees.append(courante)
        if type_ == "conduite":
            courante.conduite += minutes
            courante.fin_conduite = fin
    return journees


def controler_journees(journees: list[Journee]) -> list[Infraction]:
    """RM-03 : au-delà de 10h, ou au-delà de 9h une 3e fois dans la même semaine."""
    infractions: list[Infraction] = []
    prolongations: dict[tuple[int, int], int] = {}
    for j in journees:
        if j.conduite <= regles.CONDUITE_JOUR_MAX:
            continue
        sem = semaine(j.debut)
        prolongations[sem] = prolongations.get(sem, 0) + 1
        if j.conduite > regles.CONDUITE_JOUR_PROLONGEE:
            infractions.append(Infraction(
                "RM-03", f"{format_duree(j.conduite)} de conduite sur la journée (10h maximum)", j.fin_conduite))
        elif prolongations[sem] > regles.PROLONGATIONS_PAR_SEMAINE:
            infractions.append(Infraction(
                "RM-03", f"{format_duree(j.conduite)} de conduite : {prolongations[sem]}e journée à plus de 9h "
                         "cette semaine (2 maximum)", j.fin_conduite))
    return infractions


# ---------- Bilan affiché au chauffeur et à l'exploitant ----------

@dataclass
class Bilan:
    activite_en_cours: Activite | None
    conduite_continue: int            # depuis la dernière pause valide (RM-01)
    avant_pause: int                  # minutes de conduite avant la pause obligatoire
    prochaine_pause: datetime | None  # heure de la pause si le chauffeur roule en ce moment
    conduite_jour: int                # conduite de la journée en cours (RM-03)
    limite_jour: int                  # 9h, ou 10h si une prolongation est en cours d'utilisation
    conduite_restante: int            # minutes de conduite encore autorisées aujourd'hui
    prolongations_restantes: int      # journées à 10h encore possibles cette semaine
    infractions: list[Infraction] = field(default_factory=list)   # les plus récentes d'abord
    statut: str = "vert"              # vert, orange ou rouge (tableau de l'exploitant)


def bilan(activites: list[Activite], maintenant: datetime) -> Bilan:
    pauses = etat_pause(activites, maintenant)
    journees = decouper_journees(activites, maintenant)
    infractions = sorted(pauses.infractions + controler_journees(journees),
                         key=lambda i: i.quand, reverse=True)

    courante = journees[-1] if journees and not journees[-1].terminee else None
    conduite_jour = courante.conduite if courante else 0

    # Prolongations à 10h déjà utilisées cette semaine, avant la journée en cours
    deja = sum(1 for j in journees
               if j is not courante and semaine(j.debut) == semaine(maintenant)
               and j.conduite > regles.CONDUITE_JOUR_MAX)
    prolongations_restantes = max(regles.PROLONGATIONS_PAR_SEMAINE - deja, 0)
    prolongation_en_cours = conduite_jour > regles.CONDUITE_JOUR_MAX and prolongations_restantes > 0
    limite_jour = regles.CONDUITE_JOUR_PROLONGEE if prolongation_en_cours else regles.CONDUITE_JOUR_MAX

    en_cours = next((a for a in activites if a.fin is None), None)
    roule = en_cours is not None and en_cours.type == "conduite"
    prochaine_pause = maintenant + timedelta(minutes=max(pauses.avant_pause, 0)) if roule else None

    resultat = Bilan(
        activite_en_cours=en_cours,
        conduite_continue=pauses.conduite_continue,
        avant_pause=pauses.avant_pause,
        prochaine_pause=prochaine_pause,
        conduite_jour=conduite_jour,
        limite_jour=limite_jour,
        conduite_restante=limite_jour - conduite_jour,
        prolongations_restantes=prolongations_restantes,
        infractions=infractions,
    )
    resultat.statut = statut(resultat, courante)
    return resultat


def statut(b: Bilan, courante: Journee | None) -> str:
    """Rouge : infraction aujourd'hui ou limite atteinte. Orange : une limite approche. Vert sinon."""
    infraction_du_jour = courante is not None and any(i.quand >= courante.debut for i in b.infractions)
    if infraction_du_jour or b.conduite_restante <= 0 or b.avant_pause <= 0:
        return "rouge"
    if b.conduite_restante <= regles.SEUIL_ORANGE or b.avant_pause <= regles.SEUIL_ORANGE:
        return "orange"
    return "vert"
