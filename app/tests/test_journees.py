"""Tests de RM-03 (9h par jour, 10h deux fois par semaine) et du bilan affiché."""
from datetime import datetime, timedelta

from metier.calculs import Activite, bilan

LUNDI = datetime(2026, 11, 30)


def h(hhmm: str, jour: int = 0) -> datetime:
    """'06:30', 2 -> mercredi 2/12/2026 à 6h30"""
    heures, minutes = map(int, hhmm.split(":"))
    return LUNDI + timedelta(days=jour, hours=heures, minutes=minutes)


def journee(jour: int, fin_derniere_conduite: str) -> list[Activite]:
    """Journée type : 4h de conduite, 45 min de pause, 4h, 45 min, puis conduite jusqu'à l'heure donnée."""
    return [
        Activite("conduite", h("05:00", jour), h("09:00", jour)),
        Activite("pause", h("09:00", jour), h("09:45", jour)),
        Activite("conduite", h("09:45", jour), h("13:45", jour)),
        Activite("pause", h("13:45", jour), h("14:30", jour)),
        Activite("conduite", h("14:30", jour), h(fin_derniere_conduite, jour)),
    ]


def regles(b) -> list[str]:
    return sorted(i.regle for i in b.infractions)


def test_journee_de_9h_sans_infraction():
    b = bilan(journee(0, "15:30"), h("15:30"))   # 4h + 4h + 1h = 9h
    assert b.conduite_jour == 540
    assert b.conduite_restante == 0
    assert b.infractions == []


def test_plus_de_10h_dans_la_journee():
    b = bilan(journee(0, "16:45"), h("16:45"))   # 10h15
    assert regles(b) == ["RM-03"]
    assert "10h15" in b.infractions[0].message


def test_deux_prolongations_a_10h_autorisees():
    acts = journee(0, "16:00") + journee(1, "16:00")   # 9h30 lundi et mardi
    b = bilan(acts, h("17:00", 1))
    assert b.infractions == []


def test_troisieme_prolongation_interdite():
    acts = journee(0, "16:00") + journee(1, "16:00") + journee(2, "15:45")   # 9h30, 9h30, 9h15
    b = bilan(acts, h("16:00", 2))
    assert regles(b) == ["RM-03"]
    assert "3e journée" in b.infractions[0].message


def test_prolongations_comptees_par_semaine():
    """Deux prolongations la semaine d'avant n'empêchent pas d'en prendre cette semaine."""
    acts = journee(-2, "16:00") + journee(-1, "16:00") + journee(0, "16:00")   # samedi, dimanche, lundi
    assert bilan(acts, h("17:00")).infractions == []


def test_un_repos_de_9h_commence_une_nouvelle_journee():
    acts = journee(0, "15:30") + [Activite("conduite", h("05:00", 1), h("07:00", 1))]
    b = bilan(acts, h("07:00", 1))
    assert b.conduite_jour == 120
    assert b.conduite_restante == 420


def test_temps_restant_et_prochaine_pause_en_roulant():
    """F-03 : 4h de conduite, en train de rouler -> pause dans 0h30, à 10h30."""
    b = bilan([Activite("conduite", h("06:00"))], h("10:00"))
    assert b.avant_pause == 30
    assert b.prochaine_pause == h("10:30")
    assert b.conduite_restante == 300
    assert b.statut == "orange"


def test_pas_d_heure_de_pause_si_le_chauffeur_ne_roule_pas():
    b = bilan([Activite("conduite", h("06:00"), h("08:00")), Activite("travail", h("08:00"))], h("09:00"))
    assert b.prochaine_pause is None
    assert b.activite_en_cours.type == "travail"


def test_statut_vert_en_debut_de_journee():
    assert bilan([Activite("conduite", h("06:00"))], h("07:00")).statut == "vert"


def test_statut_rouge_apres_une_infraction_du_jour():
    """F-04 / T-03 : 4h31 sans pause."""
    b = bilan([Activite("conduite", h("06:00"), h("10:31"))], h("10:31"))
    assert regles(b) == ["RM-01"]
    assert b.statut == "rouge"


def test_le_repos_de_la_nuit_remet_tout_a_zero():
    b = bilan(journee(0, "15:30"), h("06:00", 1))
    assert b.conduite_jour == 0
    assert b.conduite_continue == 0
    assert b.statut == "vert"
