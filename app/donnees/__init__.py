"""Accès aux données : l'objet `db` partagé par les modèles SQLAlchemy."""
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()
