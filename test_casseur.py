import unittest

from casseur import (
    ALPHABET,
    CORPUS_FR,
    casser_cesar,
    casser_substitution,
    casser_vigenere,
    lettres,
    substitution,
    vigenere,
)

TEXTE = (
    "La cartographie est l'art et la science de representer la Terre sur une carte. "
    "Pour construire une bonne carte, il faut choisir une projection adaptee, une echelle "
    "claire et une legende lisible. Les systemes d'information geographique permettent "
    "aujourd'hui de rassembler des donnees tres variees, de les analyser et de les "
    "presenter aux personnes qui doivent prendre des decisions. Une formation serieuse "
    "apprend aux participants a collecter les points sur le terrain, a verifier la "
    "qualite des mesures et a produire des documents utiles pour tout le monde."
)

# Texte plus long (issu du corpus d'entraînement), nécessaire pour que la cryptanalyse
# de la substitution dispose d'assez de paires de lettres pour converger de façon fiable.
TEXTE_LONG = CORPUS_FR


class TestVigenereEtCesar(unittest.TestCase):
    def test_aller_retour(self):
        texte = "Bonjour, Kinshasa !"
        self.assertEqual(vigenere(vigenere(texte, "CLE"), "CLE", dechiffrer=True), texte)

    def test_exemple_connu(self):
        self.assertEqual(vigenere("BONJOUR", "D"), "ERQMRXU")

    def test_casse_cesar(self):
        for cle in "BDKTZ":
            self.assertEqual(casser_cesar(vigenere(TEXTE, cle)), (cle, TEXTE))

    def test_casse_vigenere(self):
        for cle in ("SOL", "CARTE", "KINSHASA"):
            self.assertEqual(casser_vigenere(vigenere(TEXTE, cle)), (cle, TEXTE))

    def test_texte_vide(self):
        with self.assertRaises(ValueError):
            casser_vigenere("123 !")


class TestSubstitution(unittest.TestCase):
    def test_aller_retour(self):
        cle = "QWERTYUIOPASDFGHJKLZXCVBNM"
        texte = "Bonjour, Kinshasa !"
        self.assertEqual(substitution(substitution(texte, cle), cle, dechiffrer=True), texte)

    def test_cle_invalide(self):
        with self.assertRaises(ValueError):
            substitution("texte", "ABC")

    def test_casse_substitution(self):
        cle = "QWERTYUIOPASDFGHJKLZXCVBNM"
        chiffre = substitution(TEXTE_LONG, cle)
        cle_trouvee, clair = casser_substitution(chiffre, graine=0)
        # On mesure la part de lettres correctement retrouvées plutôt qu'une égalité
        # stricte : avec un texte de cette taille, une lettre très rare (K, W, X...)
        # peut rester ambiguë même quand l'essentiel du message est bien lisible.
        attendu, obtenu = lettres(TEXTE_LONG), lettres(clair)
        justesse = sum(a == o for a, o in zip(attendu, obtenu)) / len(attendu)
        self.assertGreater(justesse, 0.97, f"Clé trouvée : {cle_trouvee}\n{clair}")

    def test_casse_substitution_sur_texte_inconnu(self):
        # Texte absent du corpus d'apprentissage : on mesure la vraie capacité, pas la mémoire.
        from defi import TEXTE_INCONNU
        texte = TEXTE_INCONNU[:200]
        cle = "QWERTYUIOPASDFGHJKLZXCVBNM"
        _, clair = casser_substitution(substitution(texte, cle), graine=0)
        attendu, obtenu = lettres(texte), lettres(clair)
        self.assertGreater(sum(a == o for a, o in zip(attendu, obtenu)) / len(attendu), 0.95)

    def test_texte_trop_court(self):
        with self.assertRaises(ValueError):
            casser_substitution("A")


if __name__ == "__main__":
    unittest.main()
