import unittest

from spn import (
    SBOX, _permuter, avalanche, casser_cle, chiffrer_bloc, dechiffrer_bloc,
)


class TestMiniSPN(unittest.TestCase):
    def test_sbox_est_une_permutation(self):
        self.assertEqual(sorted(SBOX), list(range(16)))

    def test_permutation_est_son_propre_inverse(self):
        for x in (0, 1, 0xFFFF, 0x1234, 0xA5C3):
            self.assertEqual(_permuter(_permuter(x)), x)

    def test_aller_retour(self):
        for tours in (1, 2, 4, 8):
            for cle in (0, 7, 123456):
                for bloc in range(0, 0x10000, 4099):
                    self.assertEqual(dechiffrer_bloc(chiffrer_bloc(bloc, cle, tours), cle, tours), bloc)

    def test_chiffrement_est_une_permutation_des_blocs(self):
        sortie = {chiffrer_bloc(b, 42) for b in range(0x10000)}
        self.assertEqual(len(sortie), 0x10000)

    def test_mauvaise_cle_ne_dechiffre_pas(self):
        self.assertNotEqual(dechiffrer_bloc(chiffrer_bloc(0x1234, 1), 2), 0x1234)

    def test_force_brute_retrouve_la_cle(self):
        cle = 0xA7C
        paires = [(c, chiffrer_bloc(c, cle)) for c in (0x1234, 0xBEEF)]
        self.assertIn(cle, casser_cle(paires, 12))

    def test_plus_de_tours_diffusent_mieux(self):
        self.assertLess(avalanche(1), 4)
        self.assertGreater(avalanche(4), 6)


if __name__ == "__main__":
    unittest.main()
