"""Parser 'an_commission' : même convention de locuteur que la séance AN.

Les comptes rendus de commission (AN/Sénat) et de séance du Sénat suivent la
même structure « M./Mme <Nom>[, <rôle>]. <texte> » (le Sénat insère parfois
un séparateur « . - » absorbé par le nettoyage). On réutilise donc le moteur
de an_seance, conformément au choix d'un genre unique (délibération entre élus).
"""
from .an_seance import parse  # noqa: F401
