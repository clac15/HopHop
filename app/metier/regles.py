"""Valeurs du règlement CE 561/2006 utilisées par HopHop.

Toutes les durées sont en minutes. Si une valeur change, on ne la modifie qu'ici.
"""

TYPES_ACTIVITE = ("conduite", "pause", "travail", "dispo")

# RM-01 : 4h30 de conduite continue maximum
CONDUITE_CONTINUE_MAX = 4 * 60 + 30

# RM-02 : une pause valide dure 45 min d'un coup, ou 15 min puis 30 min
PAUSE_COMPLETE = 45
PAUSE_PREMIERE_PARTIE = 15
PAUSE_SECONDE_PARTIE = 30

# RM-03 : 9h de conduite par jour, 10h deux fois par semaine
CONDUITE_JOUR_MAX = 9 * 60
CONDUITE_JOUR_PROLONGEE = 10 * 60
PROLONGATIONS_PAR_SEMAINE = 2

# RM-04 : un repos d'au moins 9h (repos journalier réduit) sépare deux journées de travail
REPOS_JOURNALIER_MIN = 9 * 60

# Statut affiché à l'exploitant : orange quand il reste 30 min ou moins avant une limite
SEUIL_ORANGE = 30
