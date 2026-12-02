"""Parcours A côté chauffeur : boutons d'activité (F-02), temps restant (F-03), infractions (F-04)."""
from datetime import datetime, timedelta

from conftest import se_connecter
from donnees import activites, db
from donnees.modeles import Activite

T0 = datetime(2026, 12, 2, 6, 0, 0)


def toutes(chauffeur_id) -> list[Activite]:
    return list(db.session.scalars(db.select(Activite).filter_by(chauffeur_id=chauffeur_id).order_by(Activite.debut)))


def test_pause_termine_la_conduite_a_la_meme_seconde(comptes):
    """F-02 : appuyer sur « Pause » termine la conduite et commence la pause au même instant."""
    paul = comptes["paul"].id
    activites.demarrer(paul, "conduite", T0)
    activites.demarrer(paul, "pause", T0 + timedelta(hours=2))
    conduite, pause = toutes(paul)
    assert conduite.fin == pause.debut == T0 + timedelta(hours=2)
    assert pause.fin is None


def test_double_appui_dans_la_meme_seconde(comptes):
    paul = comptes["paul"].id
    activites.demarrer(paul, "conduite", T0)
    activites.demarrer(paul, "pause", T0)
    assert [a.type for a in toutes(paul)] == ["pause"]


def test_fin_de_journee(comptes):
    paul = comptes["paul"].id
    activites.demarrer(paul, "conduite", T0)
    assert activites.terminer_journee(paul, T0 + timedelta(hours=3))
    assert toutes(paul)[0].fin == T0 + timedelta(hours=3)
    assert not activites.terminer_journee(paul, T0 + timedelta(hours=4))


def test_bouton_commencer_a_conduire(client, comptes):
    se_connecter(client, "paul@exemple.fr")
    r = client.post("/activites/demarrer", data={"type": "conduite"}, follow_redirects=True)
    page = r.get_data(as_text=True)
    assert "Conduite depuis" in page
    assert "Pause dans 4h30" in page


def test_type_inconnu_refuse(client, comptes):
    se_connecter(client, "paul@exemple.fr")
    r = client.post("/activites/demarrer", data={"type": "sieste"}, follow_redirects=True)
    assert "Type d&#39;activité inconnu" in r.get_data(as_text=True)
    assert toutes(comptes["paul"].id) == []


def test_ecran_affiche_pause_dans_30_min_apres_4h(client, comptes):
    """F-03 : étant donné 4h de conduite, l'écran affiche « pause dans 0h30 »."""
    activites.demarrer(comptes["paul"].id, "conduite", activites.maintenant() - timedelta(hours=4))
    se_connecter(client, "paul@exemple.fr")
    assert "Pause dans 0h30" in client.get("/").get_data(as_text=True)


def test_ecran_affiche_l_infraction_rm01(client, comptes):
    """F-04 / T-03 : 4h31 de conduite sans pause valide -> infraction RM-01 affichée."""
    activites.demarrer(comptes["paul"].id, "conduite", activites.maintenant() - timedelta(hours=4, minutes=31))
    se_connecter(client, "paul@exemple.fr")
    page = client.get("/").get_data(as_text=True)
    assert "RM-01" in page
    assert "Pause obligatoire maintenant" in page


def test_exploitant_ne_peut_pas_saisir_d_activite(client, comptes):
    se_connecter(client, "nora@exemple.fr")
    assert client.post("/activites/demarrer", data={"type": "conduite"}).status_code == 403


def test_chacun_ne_voit_que_ses_activites(client, comptes):
    """RM-08 : Léa ne voit pas la conduite de Paul."""
    activites.demarrer(comptes["paul"].id, "conduite", activites.maintenant() - timedelta(hours=1))
    se_connecter(client, "lea@exemple.fr")
    assert "Aucune activité en cours" in client.get("/").get_data(as_text=True)
