# Cryptographie inversée

Retrouver un message chiffré **sans connaître la clé** (cryptanalyse), pour trois
méthodes classiques appliquées à des textes en français : César, Vigenère et la
substitution monoalphabétique.

## Utilisation (Python 3, aucune installation supplémentaire)

```bash
# César et Vigenère (la clé chiffrante est un mot)
python3 casseur.py chiffrer message.txt --cle CARTE > secret.txt
python3 casseur.py casser-vigenere secret.txt
python3 casseur.py casser-cesar secret.txt      # si la clé n'a qu'une lettre
python3 casseur.py dechiffrer secret.txt --cle CARTE

# Substitution (la clé est une permutation des 26 lettres)
python3 casseur.py chiffrer-substitution message.txt --cle QWERTYUIOPASDFGHJKLZXCVBNM > secret.txt
python3 casseur.py casser-substitution secret.txt
python3 casseur.py dechiffrer-substitution secret.txt --cle QWERTYUIOPASDFGHJKLZXCVBNM
```

## Principe

En français, certaines lettres (E, A, S) reviennent beaucoup plus souvent que
d'autres, et certaines paires de lettres (ON, QU, ES...) reviennent beaucoup plus
souvent que d'autres paires.

- **César** : le programme essaie les 26 décalages possibles et garde celui dont
  les fréquences de lettres ressemblent le plus au français.
- **Vigenère** : il teste des longueurs de clé de 1 à 20, et pour chacune
  applique la méthode de César à chaque groupe de lettres concerné par la même
  lettre de la clé.
- **Substitution** : contrairement à César, il y a ici 26! (environ 4·10²⁶)
  clés possibles, bien trop pour toutes les essayer. Le programme part d'une
  clé construite à partir des fréquences de lettres, puis l'améliore pas à pas
  en échangeant deux lettres à la fois, en gardant celle des deux clés qui
  rapproche le texte déchiffré du français (mesuré avec les paires de lettres,
  apprises sur un petit corpus intégré au programme). Il accepte même, au
  début et de moins en moins souvent, un échange qui l'éloigne un peu du
  français, pour ne pas rester bloqué sur une solution où plusieurs lettres
  seraient mélangées entre elles (un « recuit simulé »). Cette dernière
  méthode est la même idée que la substitution utilisée dans des algorithmes
  modernes comme l'AES (la fameuse « boîte S ») : sur un seul tour, inverser
  une substitution de ce genre sans la clé est faisable ; l'AES, lui, répète
  cette étape des dizaines de fois en la mélangeant à chaque tour avec
  d'autres transformations dérivées de la clé secrète, ce qui rend la même
  démarche impraticable.

## Mini chiffrement symétrique et son attaque (`spn.py`)

Un petit chiffrement construit comme l'AES : blocs de 16 bits, et à chaque tour un
mélange avec la clé, une substitution (boîte S) et une permutation des bits. Puis
l'attaque inverse : retrouver la clé sans la connaître, en les essayant toutes
(force brute) à partir de quelques paires clair/chiffré connues.

```bash
python3 spn.py chiffrer 0x1234 --cle 2748     # un bloc de 16 bits
python3 spn.py dechiffrer 0x.... --cle 2748
python3 spn.py demo                           # temps de la force brute selon la taille de clé
python3 -m unittest test_spn
```

Ce que montre la démonstration :

- **La longueur de la clé** protège contre la force brute : chaque bit en plus double
  le temps. Une clé de 16 bits tombe en moins d'une seconde ; à 128 bits, on estime
  plus de 10²⁵ années avec ce programme.
- **Le nombre de tours** protège contre les raccourcis plus malins que la force brute
  (attaques différentielle et linéaire, non programmées ici). Il fait que changer un
  seul bit du message modifie la moitié du chiffré (fonction `avalanche`).

Limites : jouet pédagogique. Les blocs de 16 bits sont bien trop petits, la clé est
dérivée avec SHA-256 pour simplifier, et il n'y a pas de mode d'enchaînement des blocs.
À ne jamais utiliser pour protéger de vraies données : utilisez AES via une bibliothèque
reconnue.

## Limites

- Il faut un texte assez long : quelques phrases pour César, plusieurs centaines
  de lettres pour Vigenère (davantage si la clé est longue), et plusieurs
  centaines de lettres également pour la substitution (sinon certaines lettres
  rares peuvent rester confondues entre elles).
- Les accents sont retirés.
- Ces méthodes ne cassent pas les chiffrements modernes (AES, RSA...).

## Tests

```bash
python3 -m unittest
```
