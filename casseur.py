#!/usr/bin/env python3
"""Casse les chiffrements de César, de Vigenère et de substitution sur des textes en français."""
import argparse
import math
import random
import unicodedata
from collections import Counter

ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

# Fréquences approximatives des lettres en français (en %), sans accents.
FREQ_FR = dict(zip(ALPHABET, [
    8.15, 0.97, 3.15, 3.73, 17.39, 1.12, 0.97, 0.85, 7.31, 0.45, 0.02, 5.69, 2.87,
    7.12, 5.28, 2.80, 1.21, 6.64, 8.14, 7.22, 6.38, 1.64, 0.03, 0.41, 0.28, 0.15,
]))

# Petit corpus français (sans accents, pour l'entraînement des statistiques de bigrammes
# utilisées contre le chiffrement par substitution). Plus ce texte est long et varié,
# plus l'algorithme casse les textes chiffrés avec certitude.
CORPUS_FR = """
La cartographie est l'art et la science de representer la Terre sur une carte. Pour
construire une bonne carte, il faut choisir une projection adaptee, une echelle claire
et une legende lisible. Les systemes d'information geographique permettent aujourd'hui
de rassembler des donnees tres variees, de les analyser et de les presenter aux
personnes qui doivent prendre des decisions. Une formation serieuse apprend aux
participants a collecter les points sur le terrain, a verifier la qualite des mesures
et a produire des documents utiles pour tout le monde. Le formateur explique d'abord
les notions de base, puis il propose des exercices pratiques avec de vraies donnees
locales. Les stagiaires apprennent a manipuler les outils, a corriger leurs erreurs et
a presenter leurs resultats devant le groupe. La republique democratique du Congo
dispose d'un territoire immense, avec des forets, des fleuves et des villes en pleine
croissance. Kinshasa est une grande ville ou se croisent de nombreuses activites
economiques et culturelles. Les chercheurs qui travaillent sur l'environnement ont
besoin de cartes precises pour suivre les changements du paysage au fil des annees.
Une bonne cryptographie protege les messages contre les regards indiscrets, tandis
que la cryptanalyse cherche a retrouver le message cache sans connaitre la cle. Les
mathematiciens etudient depuis longtemps la frequence des lettres dans une langue
pour deviner comment un texte a ete chiffre. Chaque langue a ses propres habitudes,
et le francais privilegie certaines lettres comme le e, le a et le s. En observant
suffisamment de texte, on peut reconstruire petit a petit l'alphabet utilise par
celui qui a chiffre le message, lettre apres lettre, jusqu'a obtenir un resultat
lisible et coherent du debut a la fin du document. Beaucoup de voyageurs choisissent
de visiter plusieurs quartiers de la capitale pendant leur sejour, en profitant des
marches, des eglises et des jardins publics ouverts a tous les habitants du pays.
Chaque annee, de jeunes etudiants rejoignent les universites pour apprendre un metier
qui leur plait vraiment, avec l'espoir de trouver ensuite un travail stable et utile
a la societe. Les enseignants expliquent patiemment les exercices difficiles, corrigent
les devoirs avec soin et encouragent chaque eleve a poser des questions quand quelque
chose reste obscur. Un bon livre peut changer la vie d'un enfant curieux qui decouvre
soudain un monde nouveau, plein de personnages attachants et d'aventures passionnantes
racontees avec des mots simples et un style agreable a lire du matin jusqu'au soir.
""".strip()


def sans_accents(texte):
    """Remplace é par e, ç par c, œ par oe, etc."""
    texte = texte.replace("œ", "oe").replace("Œ", "OE").replace("æ", "ae").replace("Æ", "AE")
    decompose = unicodedata.normalize("NFD", texte)
    return "".join(c for c in decompose if not unicodedata.combining(c))


def lettres(texte):
    """Garde uniquement les lettres A-Z, en majuscules."""
    return "".join(c for c in sans_accents(texte).upper() if c in ALPHABET)


def vigenere(texte, cle, dechiffrer=False):
    """Chiffre ou déchiffre avec Vigenère. La ponctuation et la casse sont conservées."""
    decalages = [ALPHABET.index(c) for c in lettres(cle)]
    if not decalages:
        raise ValueError("La clé doit contenir au moins une lettre.")
    sens = -1 if dechiffrer else 1
    resultat, i = [], 0
    for c in sans_accents(texte):
        if c.upper() in ALPHABET and c.isascii():
            n = (ALPHABET.index(c.upper()) + sens * decalages[i % len(decalages)]) % 26
            resultat.append(ALPHABET[n] if c.isupper() else ALPHABET[n].lower())
            i += 1
        else:
            resultat.append(c)
    return "".join(resultat)


def substitution(texte, cle, dechiffrer=False):
    """Chiffre ou déchiffre par substitution monoalphabétique.

    `cle` est une permutation des 26 lettres : la lettre claire ALPHABET[i]
    devient cle[i] au chiffrement. La ponctuation et la casse sont conservées.
    """
    cle = cle.upper()
    if sorted(cle) != sorted(ALPHABET):
        raise ValueError("La clé de substitution doit contenir chacune des 26 lettres exactement une fois.")
    table = dict(zip(ALPHABET, cle)) if not dechiffrer else dict(zip(cle, ALPHABET))
    resultat = []
    for c in sans_accents(texte):
        if c.upper() in ALPHABET and c.isascii():
            n = table[c.upper()]
            resultat.append(n if c.isupper() else n.lower())
        else:
            resultat.append(c)
    return "".join(resultat)


def ecart_au_francais(texte):
    """Test du khi-deux sur les lettres seules : plus bas, plus le texte ressemble au français."""
    total = len(texte)
    if total == 0:
        return float("inf")
    compte = Counter(texte)
    return sum((compte[l] - total * f / 100) ** 2 / (total * f / 100) for l, f in FREQ_FR.items())


def meilleur_decalage(suite):
    """Trouve le décalage de César le plus probable pour une suite de lettres."""
    def score(k):
        return ecart_au_francais("".join(ALPHABET[(ALPHABET.index(c) - k) % 26] for c in suite))
    return min(range(26), key=score)


def casser_cesar(chiffre):
    """Retourne (clé, texte clair)."""
    suite = lettres(chiffre)
    if not suite:
        raise ValueError("Le texte ne contient aucune lettre.")
    cle = ALPHABET[meilleur_decalage(suite)]
    return cle, vigenere(chiffre, cle, dechiffrer=True)


def casser_vigenere(chiffre, longueur_max=20):
    """Essaie chaque longueur de clé et retourne (clé, texte clair)."""
    suite = lettres(chiffre)
    if not suite:
        raise ValueError("Le texte ne contient aucune lettre.")
    candidats = []
    for longueur in range(1, min(longueur_max, len(suite)) + 1):
        cle = "".join(ALPHABET[meilleur_decalage(suite[i::longueur])] for i in range(longueur))
        score = ecart_au_francais(lettres(vigenere(suite, cle, dechiffrer=True)))
        candidats.append((score, longueur, cle))
    # Une clé longue "colle" toujours un peu mieux : on pénalise la longueur.
    _, _, cle = min(candidats, key=lambda c: c[0] + 8 * c[1])
    # ABCABC et ABC sont la même clé.
    for n in range(1, len(cle)):
        if len(cle) % n == 0 and cle[:n] * (len(cle) // n) == cle:
            cle = cle[:n]
            break
    return cle, vigenere(chiffre, cle, dechiffrer=True)


_LOG_BIGRAMMES = None


def _log_bigrammes():
    """Fréquences des paires de lettres apprises sur CORPUS_FR (calculées une seule fois).

    Utilisées pour juger un texte par substitution : le français n'enchaîne pas ses
    lettres au hasard ("QU" et "ON" sont courants, "QZ" ne l'est jamais), alors que la
    seule fréquence des lettres isolées ne suffit pas à distinguer deux désordres
    similaires. C'est ce qui guide la recherche de la bonne clé ci-dessous.
    """
    global _LOG_BIGRAMMES
    if _LOG_BIGRAMMES is not None:
        return _LOG_BIGRAMMES
    suite = lettres(CORPUS_FR)
    compte = Counter(suite[i:i + 2] for i in range(len(suite) - 1))
    total = sum(compte.values())
    # Lissage de Laplace : une paire jamais vue reste possible, juste peu probable.
    plancher = 0.01
    _LOG_BIGRAMMES = {
        a + b: math.log((compte.get(a + b, 0) + plancher) / (total + plancher * 26 * 26))
        for a in ALPHABET for b in ALPHABET
    }
    return _LOG_BIGRAMMES


def _vraisemblance(suite, table_log):
    return sum(table_log[suite[i:i + 2]] for i in range(len(suite) - 1))


def casser_substitution(chiffre, iterations=6000, redemarrages=14, graine=None):
    """Retrouve la clé de substitution par recuit simulé.

    Part d'une clé triée par fréquence des lettres, puis essaie des permutations
    de deux lettres. Au début de chaque recherche, une permutation qui éloigne
    un peu le texte du français est quand même souvent acceptée, ce qui permet de
    sortir d'une fausse solution où plusieurs lettres seraient échangées entre
    elles ; cette tolérance diminue ensuite peu à peu, jusqu'à ne garder que les
    changements qui améliorent vraiment le résultat. Recommence plusieurs fois
    au hasard et garde le meilleur résultat obtenu sur tous les essais.
    """
    suite = lettres(chiffre)
    if len(suite) < 2:
        raise ValueError("Le texte ne contient pas assez de lettres.")
    table_log = _log_bigrammes()
    hasard = random.Random(graine)

    frequence_cible = sorted(ALPHABET, key=lambda l: -FREQ_FR[l])
    frequence_chiffre = sorted(Counter(suite), key=lambda l: -Counter(suite)[l])
    frequence_chiffre += [l for l in ALPHABET if l not in frequence_chiffre]
    depart = dict(zip(frequence_chiffre, frequence_cible))
    depart_cle = "".join(depart[l] for l in ALPHABET)

    meilleure_cle_globale, meilleur_score_global = depart_cle, _vraisemblance(
        substitution(suite, depart_cle, dechiffrer=True), table_log
    )

    temperature_depart = 3.0
    for essai in range(redemarrages):
        cle = list(depart_cle)
        if essai > 0:  # on relance depuis un point différent pour explorer plus large
            for _ in range(hasard.randint(1, 6)):
                i, j = hasard.sample(range(26), 2)
                cle[i], cle[j] = cle[j], cle[i]
        score = _vraisemblance(substitution(suite, "".join(cle), dechiffrer=True), table_log)
        meilleure_cle_essai, meilleur_score_essai = "".join(cle), score
        for etape in range(iterations):
            temperature = temperature_depart * (1 - etape / iterations) + 0.01
            i, j = hasard.sample(range(26), 2)
            cle[i], cle[j] = cle[j], cle[i]
            nouveau_score = _vraisemblance(substitution(suite, "".join(cle), dechiffrer=True), table_log)
            delta = nouveau_score - score
            if delta >= 0 or hasard.random() < math.exp(delta / temperature):
                score = nouveau_score
                if score > meilleur_score_essai:
                    meilleure_cle_essai, meilleur_score_essai = "".join(cle), score
            else:
                cle[i], cle[j] = cle[j], cle[i]  # on annule l'essai
        if meilleur_score_essai > meilleur_score_global:
            meilleure_cle_globale, meilleur_score_global = meilleure_cle_essai, meilleur_score_essai

    return meilleure_cle_globale, substitution(chiffre, meilleure_cle_globale, dechiffrer=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=[
        "chiffrer", "dechiffrer", "casser-cesar", "casser-vigenere",
        "chiffrer-substitution", "dechiffrer-substitution", "casser-substitution",
    ])
    parser.add_argument("fichier", help="fichier texte à traiter (UTF-8)")
    parser.add_argument("--cle", help="clé (mot pour Vigenère, 26 lettres pour la substitution)")
    args = parser.parse_args()

    with open(args.fichier, encoding="utf-8-sig") as f:
        texte = f.read()

    try:
        if args.action in ("chiffrer", "dechiffrer"):
            if not args.cle:
                parser.error("--cle est obligatoire pour cette action")
            print(vigenere(texte, args.cle, dechiffrer=args.action == "dechiffrer"))
        elif args.action in ("chiffrer-substitution", "dechiffrer-substitution"):
            if not args.cle:
                parser.error("--cle (26 lettres) est obligatoire pour cette action")
            print(substitution(texte, args.cle, dechiffrer=args.action == "dechiffrer-substitution"))
        elif args.action == "casser-substitution":
            cle, clair = casser_substitution(texte)
            print(f"Clé probable : {cle}\n\n{clair}")
        else:
            casser = casser_cesar if args.action == "casser-cesar" else casser_vigenere
            cle, clair = casser(texte)
            print(f"Clé probable : {cle}\n\n{clair}")
    except ValueError as erreur:
        parser.error(str(erreur))


if __name__ == "__main__":
    main()
