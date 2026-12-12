#!/usr/bin/env python3
"""Mini chiffrement symétrique (réseau substitution-permutation) et son attaque.

Même squelette que l'AES, en miniature : des blocs de 16 bits, et à chaque tour
un mélange avec la clé, une substitution et une permutation des bits. Sert à voir
pourquoi retrouver la clé devient impossible quand elle grandit.
Jouet pédagogique : ne protège aucune donnée réelle.
"""
import argparse
import hashlib
import random
import time

BITS_BLOC = 16
MASQUE = (1 << BITS_BLOC) - 1

# Boîte de substitution : chaque groupe de 4 bits (0 à 15) est remplacé par un autre.
SBOX = [0xE, 0x4, 0xD, 0x1, 0x2, 0xF, 0xB, 0x8, 0x3, 0xA, 0x6, 0xC, 0x5, 0x9, 0x0, 0x7]
SBOX_INV = [SBOX.index(i) for i in range(16)]


def _substituer(etat, boite):
    """Remplace chacun des 4 groupes de 4 bits du bloc."""
    return sum(boite[(etat >> (4 * i)) & 0xF] << (4 * i) for i in range(4))


def _permuter(etat):
    """Transpose les 16 bits rangés en carré 4x4 : chaque groupe de 4 bits
    répartit ses bits dans les 4 groupes suivants (c'est la diffusion).
    Faire la transposition deux fois redonne le bloc d'origine."""
    sortie = 0
    for ligne in range(4):
        for colonne in range(4):
            bit = (etat >> (15 - (ligne * 4 + colonne))) & 1
            sortie |= bit << (15 - (colonne * 4 + ligne))
    return sortie


def cles_de_tour(cle, nb_tours):
    """Une sous-clé de 16 bits par tour, plus une finale, dérivées de la clé secrète
    avec SHA-256 (simplification : l'AES a sa propre méthode d'expansion)."""
    return [
        int.from_bytes(hashlib.sha256(f"{cle}:{t}".encode()).digest()[:2], "big")
        for t in range(nb_tours + 1)
    ]


def chiffrer_bloc(clair, cle, nb_tours=4):
    cles = cles_de_tour(cle, nb_tours)
    etat = clair & MASQUE
    for tour in range(nb_tours):
        etat = _substituer(etat ^ cles[tour], SBOX)
        if tour < nb_tours - 1:  # pas de diffusion au dernier tour (convention classique)
            etat = _permuter(etat)
    return etat ^ cles[nb_tours]


def dechiffrer_bloc(chiffre, cle, nb_tours=4):
    cles = cles_de_tour(cle, nb_tours)
    etat = (chiffre & MASQUE) ^ cles[nb_tours]
    for tour in reversed(range(nb_tours)):
        if tour < nb_tours - 1:
            etat = _permuter(etat)
        etat = _substituer(etat, SBOX_INV) ^ cles[tour]
    return etat


def casser_cle(paires, bits_cle, nb_tours=4):
    """Attaque par force brute : essaie toutes les clés de `bits_cle` bits et garde
    celles qui chiffrent chaque clair connu en son chiffré. Retourne la liste des
    clés compatibles (une seule en général, avec 2 paires ou plus)."""
    return [
        cle for cle in range(1 << bits_cle)
        if all(chiffrer_bloc(clair, cle, nb_tours) == chiffre for clair, chiffre in paires)
    ]


def avalanche(nb_tours, essais=300, graine=0):
    """Nombre moyen de bits du chiffré qui changent quand on change 1 seul bit du clair.
    Plus il y a de tours, plus le changement se propage (idéal : environ 8 sur 16)."""
    hasard = random.Random(graine)
    total = 0
    for _ in range(essais):
        cle, clair = hasard.getrandbits(32), hasard.getrandbits(BITS_BLOC)
        autre = clair ^ (1 << hasard.randrange(BITS_BLOC))
        total += bin(chiffrer_bloc(clair, cle, nb_tours) ^ chiffrer_bloc(autre, cle, nb_tours)).count("1")
    return total / essais


def annees_pour_casser(bits_cle, essais_par_seconde):
    """Durée moyenne (en années) d'une force brute : on trouve la clé après la moitié des essais."""
    return (2 ** bits_cle / 2) / essais_par_seconde / (3600 * 24 * 365)


def demo(tailles=(8, 12, 16), nb_tours=4):
    print(f"Attaque par force brute sur le mini-chiffrement ({nb_tours} tours)\n")
    vitesse = None
    for bits in tailles:
        cle = random.Random(bits).getrandbits(bits)
        paires = [(c, chiffrer_bloc(c, cle, nb_tours)) for c in (0x1234, 0xBEEF)]
        debut = time.perf_counter()
        trouvees = casser_cle(paires, bits, nb_tours)
        duree = time.perf_counter() - debut
        vitesse = (1 << bits) / duree
        print(f"  clé de {bits:>2} bits : {'retrouvée' if cle in trouvees else 'ÉCHEC'} en {duree:.2f} s")
    print(f"\nVitesse mesurée : {vitesse:,.0f} clés essayées par seconde.")
    for bits in (32, 64, 128):
        print(f"  clé de {bits:>3} bits : environ {annees_pour_casser(bits, vitesse):.3g} années")
    print("\nChaque bit de clé en plus double la durée. L'AES utilise 128 bits ou plus.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sous = parser.add_subparsers(dest="action", required=True)
    for nom in ("chiffrer", "dechiffrer"):
        p = sous.add_parser(nom, help=f"{nom} un bloc de 16 bits (entier, ex. 0x1234)")
        p.add_argument("bloc", type=lambda s: int(s, 0))
        p.add_argument("--cle", type=int, required=True)
        p.add_argument("--tours", type=int, default=4)
    sous.add_parser("demo", help="mesure le temps de la force brute selon la taille de clé")
    args = parser.parse_args()
    if args.action == "demo":
        demo()
    else:
        f = chiffrer_bloc if args.action == "chiffrer" else dechiffrer_bloc
        print(f"0x{f(args.bloc, args.cle, args.tours):04X}")


if __name__ == "__main__":
    main()
