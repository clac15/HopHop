"""Les contraintes de la base refusent les données incohérentes (section 04, RM-06, RM-07)."""
from datetime import datetime

import pytest
from sqlalchemy.exc import IntegrityError

from donnees import db
from donnees.modeles import Activite, Utilisateur


def creer_chauffeur(email="paul@exemple.fr") -> Utilisateur:
    u = Utilisateur(email=email, nom="Paul", role="chauffeur")
    u.definir_mot_de_passe("secret-de-test")
    db.session.add(u)
    db.session.commit()
    return u


def enregistrer(objet) -> None:
    db.session.add(objet)
    db.session.commit()


def test_mot_de_passe_hache(app_base):
    u = creer_chauffeur()
    assert u.mot_de_passe_hash != "secret-de-test"
    assert u.verifier_mot_de_passe("secret-de-test")
    assert not u.verifier_mot_de_passe("mauvais")


def test_email_unique(app_base):
    creer_chauffeur()
    with pytest.raises(IntegrityError):
        creer_chauffeur()


def test_role_inconnu_refuse(app_base):
    u = Utilisateur(email="x@exemple.fr", nom="X", role="patron", mot_de_passe_hash="x")
    with pytest.raises(IntegrityError):
        enregistrer(u)


def test_fin_avant_debut_refusee(app_base):
    """RM-07 : la fin est après le début."""
    u = creer_chauffeur()
    a = Activite(chauffeur_id=u.id, type="conduite", debut=datetime(2026, 12, 2, 10), fin=datetime(2026, 12, 2, 9))
    with pytest.raises(IntegrityError):
        enregistrer(a)


def test_type_inconnu_refuse(app_base):
    u = creer_chauffeur()
    with pytest.raises(IntegrityError):
        enregistrer(Activite(chauffeur_id=u.id, type="sieste", debut=datetime(2026, 12, 2, 10)))


def test_une_seule_activite_en_cours_par_chauffeur(app_base):
    """RM-06 : deux activités sans fin pour le même chauffeur sont refusées."""
    u = creer_chauffeur()
    enregistrer(Activite(chauffeur_id=u.id, type="conduite", debut=datetime(2026, 12, 2, 6)))
    with pytest.raises(IntegrityError):
        enregistrer(Activite(chauffeur_id=u.id, type="pause", debut=datetime(2026, 12, 2, 8)))


def test_deux_chauffeurs_peuvent_rouler_en_meme_temps(app_base):
    paul, lea = creer_chauffeur(), creer_chauffeur("lea@exemple.fr")
    enregistrer(Activite(chauffeur_id=paul.id, type="conduite", debut=datetime(2026, 12, 2, 6)))
    enregistrer(Activite(chauffeur_id=lea.id, type="conduite", debut=datetime(2026, 12, 2, 6)))
    assert Activite.query.filter(Activite.fin.is_(None)).count() == 2
