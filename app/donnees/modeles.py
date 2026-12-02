"""Tables de la base (section 04 du cahier des charges).

Les règles importantes sont aussi écrites dans la base (contraintes CHECK, unicité) :
même si le code avait un bug, PostgreSQL refuserait une donnée incohérente.
Les dates sont enregistrées en heure locale (Europe/Paris).
"""
from datetime import datetime

from flask_login import UserMixin
from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, func, text
from sqlalchemy.orm import Mapped, mapped_column
from werkzeug.security import check_password_hash, generate_password_hash

from donnees import db
from metier.regles import TYPES_ACTIVITE

ROLES = ("chauffeur", "exploitant")


def _liste_sql(valeurs: tuple[str, ...]) -> str:
    """('a', 'b') -> "'a', 'b'" pour écrire une contrainte CHECK ... IN (...)"""
    return ", ".join(f"'{v}'" for v in valeurs)


class Utilisateur(UserMixin, db.Model):
    __tablename__ = "utilisateur"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True)
    nom: Mapped[str] = mapped_column(String(100))
    mot_de_passe_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(20))
    actif: Mapped[bool] = mapped_column(default=True)
    cree_le: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    __table_args__ = (CheckConstraint(f"role IN ({_liste_sql(ROLES)})", name="role_valide"),)

    def definir_mot_de_passe(self, mot_de_passe: str) -> None:
        """On ne garde jamais le mot de passe lui-même, seulement son empreinte (hachage)."""
        self.mot_de_passe_hash = generate_password_hash(mot_de_passe)

    def verifier_mot_de_passe(self, mot_de_passe: str) -> bool:
        return check_password_hash(self.mot_de_passe_hash, mot_de_passe)

    @property
    def is_active(self) -> bool:
        """Flask-Login refuse la connexion d'un compte désactivé."""
        return self.actif


class Activite(db.Model):
    __tablename__ = "activite"

    id: Mapped[int] = mapped_column(primary_key=True)
    chauffeur_id: Mapped[int] = mapped_column(ForeignKey("utilisateur.id", ondelete="CASCADE"))
    type: Mapped[str] = mapped_column(String(20))
    debut: Mapped[datetime] = mapped_column(DateTime)
    fin: Mapped[datetime | None] = mapped_column(DateTime)   # vide = activité en cours
    cree_le: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    modifie_le: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())

    __table_args__ = (
        CheckConstraint(f"type IN ({_liste_sql(TYPES_ACTIVITE)})", name="type_valide"),
        CheckConstraint("fin IS NULL OR fin > debut", name="fin_apres_debut"),          # RM-07
        # RM-06 : une seule activité sans fin par chauffeur (index unique partiel)
        Index("une_activite_en_cours", "chauffeur_id", unique=True, postgresql_where=text("fin IS NULL")),
    )


class Journal(db.Model):
    """Trace des actions sensibles : connexions, créations, modifications, refus d'accès."""
    __tablename__ = "journal"

    id: Mapped[int] = mapped_column(primary_key=True)
    # vide pour une tentative de connexion avec un email inconnu
    utilisateur_id: Mapped[int | None] = mapped_column(ForeignKey("utilisateur.id", ondelete="SET NULL"))
    action: Mapped[str] = mapped_column(String(50))
    cible: Mapped[str] = mapped_column(String(255), default="")
    date: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    adresse_ip: Mapped[str] = mapped_column(String(45), default="")
