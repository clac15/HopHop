"""Tests de RM-01 (4h30 maximum) et RM-02 (pause valide)."""
from datetime import datetime, timedelta

from metier.calculs import Activite, etat_pause

LUNDI = datetime(2026, 11, 30)


def h(hhmm: str) -> datetime:
    """'06:30' -> lundi 30/11/2026 à 6h30"""
    heures, minutes = map(int, hhmm.split(":"))
    return LUNDI + timedelta(hours=heures, minutes=minutes)


def a(type_: str, debut: str, fin: str) -> Activite:
    return Activite(type_, h(debut), h(fin))


def regles(etat) -> list[str]:
    return [i.regle for i in etat.infractions]


def test_4h_de_conduite_pause_dans_30_min():
    """F-03 : après 4h de conduite, l'écran affiche « pause dans 0h30 »."""
    etat = etat_pause([a("conduite", "06:00", "10:00")], h("10:00"))
    assert etat.avant_pause == 30
    assert etat.infractions == []


def test_4h31_sans_pause_donne_rm01():
    """T-03"""
    etat = etat_pause([a("conduite", "06:00", "10:31")], h("10:31"))
    assert regles(etat) == ["RM-01"]
    assert "4h31" in etat.infractions[0].message


def test_pause_de_45_min_remet_a_zero():
    """T-04 : 4h de conduite, pause 45 min, 4h de conduite."""
    acts = [a("conduite", "06:00", "10:00"), a("pause", "10:00", "10:45"), a("conduite", "10:45", "14:45")]
    etat = etat_pause(acts, h("14:45"))
    assert etat.infractions == []
    assert etat.avant_pause == 30


def test_pause_de_30_min_seule_ne_suffit_pas():
    acts = [a("conduite", "06:00", "10:00"), a("pause", "10:00", "10:30"), a("conduite", "10:30", "11:30")]
    assert regles(etat_pause(acts, h("11:30"))) == ["RM-01"]


def test_pause_en_deux_fois_15_puis_30():
    acts = [
        a("conduite", "06:00", "08:00"), a("pause", "08:00", "08:15"),
        a("conduite", "08:15", "10:15"), a("pause", "10:15", "10:45"),
        a("conduite", "10:45", "14:45"),
    ]
    etat = etat_pause(acts, h("14:45"))
    assert etat.infractions == []
    assert etat.avant_pause == 30


def test_pause_en_deux_fois_dans_le_mauvais_ordre():
    """30 min puis 15 min : la seconde partie doit durer au moins 30 min."""
    acts = [
        a("conduite", "06:00", "08:00"), a("pause", "08:00", "08:30"),
        a("conduite", "08:30", "10:30"), a("pause", "10:30", "10:45"),
        a("conduite", "10:45", "11:45"),
    ]
    assert regles(etat_pause(acts, h("11:45"))) == ["RM-01"]


def test_un_trou_de_45_min_compte_comme_une_pause():
    acts = [a("conduite", "06:00", "10:00"), a("conduite", "10:45", "14:45")]
    assert etat_pause(acts, h("14:45")).infractions == []


def test_le_travail_ne_remet_pas_a_zero():
    acts = [a("conduite", "06:00", "09:00"), a("travail", "09:00", "10:00"), a("conduite", "10:00", "12:00")]
    etat = etat_pause(acts, h("12:00"))
    assert etat.conduite_continue == 300
    assert regles(etat) == ["RM-01"]


def test_conduite_en_cours():
    etat = etat_pause([Activite("conduite", h("06:00"))], h("08:00"))
    assert etat.conduite_continue == 120
    assert etat.avant_pause == 150
