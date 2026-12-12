#!/usr/bin/env python3
"""Mini chiffrement symétrique (réseau substitution-permutation) et son attaque.

Même squelette que l'AES, en miniature : des blocs de 16 bits, et à chaque tour
un mélange avec la clé, une substitution et une permutation des bits. Sert à voir
pourquoi retrouver la clé devient impossible quand elle grandit.
Jouet pédagogique : ne protège aucune donnée réelle.
Clé secrète : 32 bits.
"""
import argparse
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
    """Une sous-clé de 16 bits par tour, plus une finale, prises dans la clé secrète de 32 bits.

    Chaque sous-clé est une fenêtre de 16 bits de la clé, décalée de 4 bits à chaque
    tour. Simplification volontaire (c'est le schéma d'un tutoriel classique) et aussi
    une faiblesse : connaître une sous-clé révèle une partie de la clé. L'AES dérive
    ses sous-clés avec un calcul bien plus complexe.
    """
    cle &= 0xFFFFFFFF
    sous_cles = []
    for tour in range(nb_tours + 1):
        decalage = (4 * tour) % 32
        tournee = ((cle << decalage) | (cle >> (32 - decalage))) & 0xFFFFFFFF
        sous_cles.append(tournee >> 16)
    return sous_cles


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


# --- Attaque différentielle -------------------------------------------------------
# Idée : on chiffre des PAIRES de messages dont on choisit la différence (XOR). Certaines
# différences se propagent à travers les tours avec une probabilité nettement supérieure
# au hasard. En supposant la sous-clé du dernier tour, on « remonte » d'un cran le
# chiffré : si la différence attendue apparaît bien plus souvent que pour les autres
# suppositions, on a trouvé la sous-clé. On évite ainsi d'essayer les 2^32 clés.

# DDT[a][b] : parmi les 16 entrées x de la boîte S, combien vérifient S(x) ^ S(x^a) == b.
DDT = [[0] * 16 for _ in range(16)]
for _a in range(16):
    for _x in range(16):
        DDT[_a][SBOX[_x] ^ SBOX[_x ^ _a]] += 1


def _sorties_possibles(diff):
    """Différences possibles en sortie d'une couche de boîtes S, avec leur probabilité."""
    etats = {0: 1.0}
    for i in range(4):
        a = (diff >> (4 * i)) & 0xF
        if a == 0:
            continue
        suivants = {}
        for d, p in etats.items():
            for b in range(1, 16):
                if DDT[a][b]:
                    suivants[d | (b << (4 * i))] = p * DDT[a][b] / 16
        etats = suivants
    return etats


def chercher_caracteristique(diff_entree, garder=1000, couches=3):
    """Différence la plus probable juste avant le dernier tour (après `couches` tours,
    3 pour un chiffrement à 4 tours), pour une différence d'entrée donnée.
    Retourne (probabilité, différence). Environ 1 s."""
    distribution = {diff_entree: 1.0}
    for _ in range(couches):
        suivante = {}
        for d, p in distribution.items():
            for sortie, q in _sorties_possibles(d).items():
                u = _permuter(sortie)
                suivante[u] = suivante.get(u, 0) + p * q
        distribution = dict(sorted(suivante.items(), key=lambda kv: -kv[1])[:garder])
    diff, proba = max(distribution.items(), key=lambda kv: kv[1])
    return proba, diff


# Deux caractéristiques trouvées avec chercher_caracteristique (différence d'entrée,
# différence attendue avant le dernier tour). Ensemble, elles couvrent les 4 groupes de
# 4 bits de la dernière sous-clé : la première les groupes 0 et 2, la seconde 0, 1 et 3.
CARACTERISTIQUES = [(0x0B00, 0x0606), (0x0E00, 0x6066)]


def _retrouver_groupes(oracle, diff_entree, diff_sortie, nb_paires, hasard):
    """Devine les groupes de 4 bits de la dernière sous-clé touchés par `diff_sortie`.
    Retourne {position du groupe: valeur} avec, pour chacun, le score du vainqueur."""
    actifs = [i for i in range(4) if (diff_sortie >> (4 * i)) & 0xF]
    inactifs = [i for i in range(4) if i not in actifs]
    paires = []
    for _ in range(nb_paires):
        x = hasard.getrandbits(BITS_BLOC)
        c1, c2 = oracle(x), oracle(x ^ diff_entree)
        # Les groupes sans différence attendue doivent rester identiques : on écarte les autres paires.
        if all(((c1 ^ c2) >> (4 * i)) & 0xF == 0 for i in inactifs):
            paires.append((c1, c2))
    scores = {}
    for essai in range(16 ** len(actifs)):
        valeurs = {pos: (essai >> (4 * k)) & 0xF for k, pos in enumerate(actifs)}
        scores[essai] = sum(
            all(
                SBOX_INV[((c1 >> (4 * i)) & 0xF) ^ valeurs[i]]
                ^ SBOX_INV[((c2 >> (4 * i)) & 0xF) ^ valeurs[i]]
                == (diff_sortie >> (4 * i)) & 0xF
                for i in actifs
            )
            for c1, c2 in paires
        )
    meilleur = max(scores, key=scores.get)
    return {pos: ((meilleur >> (4 * k)) & 0xF, scores[meilleur]) for k, pos in enumerate(actifs)}


def attaque_differentielle(oracle, nb_paires=3000, graine=0):
    """Retrouve la clé de 32 bits d'un chiffrement à 4 tours dont on peut seulement
    demander le chiffrement de messages de son choix (`oracle`).

    1. Attaque différentielle : retrouve la dernière sous-clé (la moitié basse de la clé).
    2. Force brute sur la moitié haute seulement (2^16 essais au lieu de 2^32).
    Retourne (clé, nombre de chiffrements demandés), ou (None, ...) en cas d'échec.
    """
    hasard = random.Random(graine)
    sous_cle = {}
    for diff_entree, diff_sortie in CARACTERISTIQUES:
        for pos, (valeur, score) in _retrouver_groupes(oracle, diff_entree, diff_sortie, nb_paires, hasard).items():
            if pos not in sous_cle or score > sous_cle[pos][1]:
                sous_cle[pos] = (valeur, score)
    if len(sous_cle) < 4:
        return None, 4 * nb_paires
    derniere = sum(sous_cle[i][0] << (4 * i) for i in range(4))
    connues = [(x, oracle(x)) for x in (0x1234, 0xBEEF, 0x0F0F)]
    for haut in range(1 << 16):
        cle = (haut << 16) | derniere
        if all(chiffrer_bloc(x, cle) == c for x, c in connues):
            return cle, 4 * nb_paires + len(connues)
    return None, 4 * nb_paires + len(connues)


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


def demo_differentielle(graine=1):
    cle = random.Random(graine).getrandbits(32)
    print("Attaque différentielle sur le mini-chiffrement (4 tours, clé de 32 bits)\n")
    debut = time.perf_counter()
    trouvee, requetes = attaque_differentielle(lambda x: chiffrer_bloc(x, cle))
    duree = time.perf_counter() - debut
    print(f"  clé réelle     : 0x{cle:08X}")
    print(f"  clé retrouvée  : {'0x%08X' % trouvee if trouvee is not None else 'ÉCHEC'} en {duree:.1f} s")
    print(f"  messages chiffrés demandés : {requetes}")
    vitesse = mesurer_vitesse()
    heures = (2 ** 31) / vitesse / 3600
    print(f"\nForce brute sur 2^32 clés à {vitesse:,.0f} essais/s : environ {heures:.0f} heures en moyenne.")


def mesurer_vitesse(essais=20000):
    debut = time.perf_counter()
    for cle in range(essais):
        chiffrer_bloc(0x1234, cle)
    return essais / (time.perf_counter() - debut)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sous = parser.add_subparsers(dest="action", required=True)
    for nom in ("chiffrer", "dechiffrer"):
        p = sous.add_parser(nom, help=f"{nom} un bloc de 16 bits (entier, ex. 0x1234)")
        p.add_argument("bloc", type=lambda s: int(s, 0))
        p.add_argument("--cle", type=int, required=True)
        p.add_argument("--tours", type=int, default=4)
    sous.add_parser("demo", help="mesure le temps de la force brute selon la taille de clé")
    sous.add_parser("demo-differentielle", help="casse une clé de 32 bits par attaque différentielle")
    args = parser.parse_args()
    if args.action == "demo":
        demo()
    elif args.action == "demo-differentielle":
        demo_differentielle()
    else:
        f = chiffrer_bloc if args.action == "chiffrer" else dechiffrer_bloc
        print(f"0x{f(args.bloc, args.cle, args.tours):04X}")


if __name__ == "__main__":
    main()
