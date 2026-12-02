"""F-01 (connexion), RM-08 (droits) et journalisation : scénarios T-01 et T-02."""
from conftest import se_connecter
from donnees import db
from donnees.modeles import Journal


def actions_journal() -> list[str]:
    return [j.action for j in db.session.scalars(db.select(Journal).order_by(Journal.id))]


def test_bon_mot_de_passe_chauffeur_arrive_sur_sa_journee(client, comptes):
    r = se_connecter(client, "paul@exemple.fr")
    assert r.status_code == 302 and r.headers["Location"] == "/"
    assert "Ma journée" in client.get("/").get_data(as_text=True)
    assert actions_journal() == ["connexion"]


def test_exploitant_arrive_sur_son_tableau(client, comptes):
    r = se_connecter(client, "nora@exemple.fr")
    assert r.headers["Location"] == "/exploitant"


def test_email_en_majuscules_accepte(client, comptes):
    assert se_connecter(client, "  Paul@Exemple.FR ").status_code == 302


def test_mauvais_mot_de_passe_refuse(client, comptes):
    """T-01 : accès refusé avec un message, tentative journalisée."""
    r = se_connecter(client, "paul@exemple.fr", "mauvais")
    assert r.status_code == 200
    assert "Identifiants incorrects" in r.get_data(as_text=True)
    assert actions_journal() == ["connexion_refusee"]
    assert client.get("/").status_code == 302  # toujours pas connecté


def test_email_inconnu_meme_message(client, comptes):
    r = se_connecter(client, "inconnu@exemple.fr")
    assert "Identifiants incorrects" in r.get_data(as_text=True)


def test_compte_desactive_refuse(client, comptes):
    comptes["paul"].actif = False
    db.session.commit()
    assert "Identifiants incorrects" in se_connecter(client, "paul@exemple.fr").get_data(as_text=True)


def test_page_protegee_renvoie_vers_connexion(client, comptes):
    r = client.get("/")
    assert r.status_code == 302 and r.headers["Location"].startswith("/connexion")


def test_chauffeur_sur_page_exploitant_refuse(client, comptes):
    """T-02 : erreur 403 et action journalisée."""
    se_connecter(client, "paul@exemple.fr")
    r = client.get("/exploitant")
    assert r.status_code == 403
    assert "Accès refusé" in r.get_data(as_text=True)
    assert actions_journal()[-1] == "acces_refuse"


def test_deconnexion(client, comptes):
    se_connecter(client, "paul@exemple.fr")
    client.post("/deconnexion")
    assert client.get("/").status_code == 302
    assert actions_journal() == ["connexion", "deconnexion"]


def test_mot_de_passe_jamais_stocke_en_clair(comptes):
    assert "secret-de-test" not in comptes["paul"].mot_de_passe_hash


def test_formulaire_sans_jeton_csrf_refuse(app_base, comptes):
    """Avec la protection active (comme en vrai), un formulaire sans jeton est rejeté."""
    app_base.config["WTF_CSRF_ENABLED"] = True
    r = se_connecter(app_base.test_client(), "paul@exemple.fr")
    assert r.status_code == 400
    assert actions_journal() == []
