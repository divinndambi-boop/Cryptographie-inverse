#!/usr/bin/env python3
"""Soumet les attaques du projet à des cibles de plus en plus difficiles.

Ce banc d'essai dit honnêtement où chaque méthode réussit et où elle échoue.
Utilise un texte français que les programmes n'ont jamais vu (différent du corpus
qui sert à leur apprentissage), pour ne pas mesurer une réussite de mémoire.
"""
import math
import os
import random
import time
from collections import Counter

from casseur import (
    CORPUS_FR, casser_substitution, casser_vigenere, ecart_au_francais, lettres,
    substitution, vigenere,
)
from spn import chercher_caracteristique

TEXTE_INCONNU = """
Chaque matin, le marche du village s'anime bien avant le lever du soleil. Les
agricultrices arrivent avec des paniers de manioc, de bananes plantains et de
legumes frais, qu'elles installent soigneusement sur de grandes nattes. Les
acheteurs circulent lentement entre les etals, comparent les prix, discutent
longuement et finissent presque toujours par trouver un accord. Plus loin, des
pecheurs vendent le poisson capture pendant la nuit dans le fleuve, tandis que
des enfants apportent de l'eau fraiche aux commercants fatigues par la chaleur.
Apres la fermeture, les responsables de la cooperative comptent les recettes et
notent dans un grand cahier les depenses de la semaine. Ils prevoient d'acheter
de nouveaux outils pour les champs et de reparer le toit du hangar avant la
saison des pluies. Le soir venu, tout le monde se retrouve pour partager un repas
simple, raconter les evenements de la journee et preparer le travail du lendemain,
dans une ambiance chaleureuse que les anciens du village disent immuable depuis
tres longtemps. Les voyageurs qui traversent la region sont toujours surpris par
cette organisation tranquille, ou chacun connait sa place et rend service sans
rien demander en retour, convaincu que la solidarite fait la force d'une communaute.
""".strip()


def justesse(attendu, obtenu):
    a, o = lettres(attendu), lettres(obtenu)
    return sum(x == y for x, y in zip(a, o)) / len(a)


def indice_de_coincidence(octets):
    n = len(octets)
    return sum(c * (c - 1) for c in Counter(octets).values()) / (n * (n - 1))


def extrait(hasard, nb_lettres):
    """Un morceau du texte inconnu, d'environ nb_lettres lettres, à un endroit au hasard."""
    longueur = int(nb_lettres * 1.2)
    debut = hasard.randrange(0, len(TEXTE_INCONNU) - longueur)
    return TEXTE_INCONNU[debut: debut + longueur]


def epreuve_vigenere(essais=40):
    print(f"1. VIGENÈRE : taux de réussite sur {essais} essais (clé et morceau de texte au hasard)")
    for taille, nb_lettres in ((5, 145), (8, 145), (14, 145), (14, 300), (14, 600), (20, 300)):
        reussis = 0
        for g in range(essais):
            hasard = random.Random(1000 * taille + nb_lettres + g)
            cle = "".join(hasard.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ") for _ in range(taille))
            trouvee, _ = casser_vigenere(vigenere(extrait(hasard, nb_lettres), cle))
            reussis += trouvee == cle
        print(f"   clé de {taille:>2} lettres, texte de ~{nb_lettres:>3} lettres : {reussis / essais:4.0%}")


def epreuve_substitution(essais=5):
    print(f"\n2. SUBSTITUTION : lettres justes en moyenne sur {essais} essais (clé et texte inconnu au hasard)")
    for nb_lettres in (60, 150, 400):
        total, debut = 0.0, time.perf_counter()
        for g in range(essais):
            hasard = random.Random(nb_lettres + g)
            cle = "".join(hasard.sample("ABCDEFGHIJKLMNOPQRSTUVWXYZ", 26))
            texte = extrait(hasard, nb_lettres)
            _, clair = casser_substitution(substitution(texte, cle), graine=g)
            total += justesse(texte, clair)
        print(f"   ~{nb_lettres:>3} lettres : {total / essais:5.1%} ({(time.perf_counter() - debut) / essais:.0f} s par essai)")


def epreuve_tours():
    print("\n3. MINI-CHIFFREMENT : l'attaque différentielle face à plus de tours")
    print("   (bloc de 16 bits : il n'existe que 65 536 messages, donc au plus 32 768 paires)")
    for tours in (4, 5, 6, 7):
        meilleur = max(chercher_caracteristique(d, garder=300, couches=tours - 1)[0] for d in (0x0B00, 0x0E00, 0x0F00))
        paires = 80 / meilleur
        verdict = "possible" if paires < 32768 else "IMPOSSIBLE (pas assez de messages)"
        print(f"   {tours} tours : probabilité {meilleur:.1e} -> environ {paires:,.0f} paires nécessaires : {verdict}")


def epreuve_aes():
    from cryptography.hazmat.primitives import padding
    from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

    print("\n4. VRAI CHIFFREMENT : AES-256 (le standard actuel)")
    donnees = (TEXTE_INCONNU * 3).encode()
    p = padding.PKCS7(128).padder()
    enc = Cipher(algorithms.AES(os.urandom(32)), modes.CBC(os.urandom(16))).encryptor()
    chiffre = enc.update(p.update(donnees) + p.finalize()) + enc.finalize()
    lettres_aes = "".join(chr(65 + b % 26) for b in chiffre)  # même alphabet que nos casseurs
    print(f"   indice de coïncidence, texte français : {indice_de_coincidence(donnees):.4f}")
    print(f"   indice de coïncidence, AES-256        : {indice_de_coincidence(chiffre):.4f}  (aléatoire pur = {1/256:.4f})")
    _, clair = casser_substitution(lettres_aes, graine=0)
    print(f"   écart au français après substitution : {ecart_au_francais(lettres(clair)):,.0f}"
          f"  (vrai français : {ecart_au_francais(lettres(TEXTE_INCONNU)):,.0f})")
    print("   Aucune fréquence à exploiter : le chiffré ressemble à du hasard.")
    vitesse = 140_000
    for tps, nom in ((vitesse, "ce programme"), (1e12, "un superordinateur imaginaire à 10^12 clés/s")):
        annees = 2 ** 255 / tps / 3.15e7
        print(f"   force brute sur 2^256 clés avec {nom} : {annees:.1e} années")


if __name__ == "__main__":
    epreuve_vigenere()
    epreuve_substitution()
    epreuve_tours()
    epreuve_aes()
