"""Passerelle d'actions : SEUL module autorisé à produire des effets externes (phase 5).

Envoyer un e-mail, soumettre un formulaire ou écrire à un tiers passe uniquement par ce module.
Chaque action exige une validation explicite de l'utilisateur, portant sur le contenu exact
identifié par son empreinte SHA-256.
"""
