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

## Mini chiffrement symétrique et ses attaques (`spn.py`)

Un petit chiffrement construit comme l'AES : blocs de 16 bits, clé de 32 bits, et à
chaque tour un mélange avec la clé, une substitution (boîte S) et une permutation des
bits. Deux attaques sans connaître la clé, à partir de messages que l'on peut faire
chiffrer :

```bash
python3 spn.py chiffrer 0x1234 --cle 2748     # un bloc de 16 bits
python3 spn.py dechiffrer 0x.... --cle 2748
python3 spn.py demo                           # force brute : temps selon la taille de clé
python3 spn.py demo-differentielle            # attaque différentielle sur une clé de 32 bits
python3 -m unittest test_spn
```

**1. Force brute** : on essaie toutes les clés. Chaque bit de clé en plus double le
temps. Une clé de 16 bits tombe en moins d'une seconde ; à 128 bits, on estime plus de
10²⁵ années avec ce programme.

**2. Attaque différentielle** (le « raccourci intelligent ») : on chiffre des *paires*
de messages dont on choisit la différence (XOR). Certaines différences traversent les
tours avec une probabilité bien supérieure au hasard (par exemple changer `0x0B00` dans
le message produit `0x0606` avant le dernier tour dans 2,7 % des cas, contre 1/65536
au hasard). Pour chaque supposition sur la dernière sous-clé, on « remonte » le dernier
tour et on compte combien de paires donnent la différence attendue : la bonne
supposition ressort nettement. Ensuite il ne reste que 2¹⁶ essais pour l'autre moitié
de la clé.

| Clé de 32 bits | Messages chiffrés | Temps |
|---|---|---|
| Force brute | jusqu'à 2³² essais | environ 4 heures (en moyenne) |
| Attaque différentielle | 12 000 | environ 0,5 s |

Mesuré sur 100 clés aléatoires : 100 retrouvées. La fonction `chercher_caracteristique`
calcule ces différences probables à partir de la table de la boîte S.

**Ce que ça montre** : la longueur de la clé ne suffit pas. Ici le chiffrement n'a que
4 tours et sa dérivation de sous-clés est faible (connaître la dernière sous-clé donne la
moitié de la clé). L'AES répète plus de tours et dérive ses sous-clés de façon complexe,
justement pour que de tels raccourcis ne marchent pas. La fonction `avalanche` montre
l'effet des tours : changer 1 bit du message modifie environ la moitié du chiffré dès 4
tours, mais pas avec 1 seul.

Limites : jouet pédagogique. Les blocs de 16 bits sont bien trop petits et il n'y a pas
de mode d'enchaînement des blocs. À ne jamais utiliser pour protéger de vraies données :
utilisez l'AES via une bibliothèque reconnue.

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
