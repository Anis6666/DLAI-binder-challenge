# Dossier RFD3 — à quoi sert chaque fichier

Cible : microcystine-LR. Outil : RFdiffusion3, sur le cluster RCP de l'EPFL.

---

## La chaîne, en une ligne

```
structures/mclr_ligand_1fjm.pdb → mclr_unl.pdb → [gen_cif.py] → mclr_unl.cif → RFD3 → designs/ → [measure_designs.py] → metrics_raw.csv
```

---

## Les fichiers de la toxine

| Fichier | À quoi ça sert |
|---|---|
| `../structures/mclr_ligand_1fjm.pdb` | La microcystine telle qu'elle est dans la structure 1FJM, c'est-à-dire dans la pose qu'elle adopte quand elle est liée. C'est notre point de départ. |
| `mclr_unl.pdb` | Le même fichier, avec la toxine renommée. Le nom qu'on utilisait avant était déjà pris par une autre molécule dans les bases de données, ce qui faisait planter RFD3. L'oxygène `O12` y est placé par géométrie, il est absent de la structure déposée. |
| `mclr_unl.cif` | **Le fichier que RFD3 lit réellement.** Même molécule, mais dans un format qui précise la nature de chaque liaison chimique. Sans ça, le modèle ne comprend pas la molécule. |
| `mclr_unl_v1_deux_blocs.cif` | L'ancienne version, celle qui a servi à `d1_run2`. Gardée pour la traçabilité, **à ne pas utiliser**. |
| `mclr_lig_1lcm.pdb` | La toxine en forme libre, sans partenaire. Référence seulement. **Attention : son résidu s'appelle encore `LIG`**, le nom qui fait planter RFD3. Ne jamais le passer en entrée tel quel. |

## Les outils

| Fichier | À quoi ça sert |
|---|---|
| `gen_cif.py` | Fabrique `mclr_unl.cif` à partir de `mclr_unl.pdb`. À relancer uniquement si on change le fichier de départ. Se vérifie lui-même : 71 atomes, 72 liaisons, **un seul** bloc `chem_comp_bond`. |
| `measure_designs.py` | Mesure en lot les sorties de RFD3 : enfouissement global, enfouissement du groupe demandé enfoui, du groupe demandé exposé, taille du binder. Puis moyenne et écart-type par configuration. `--selftest` revérifie la calibration contre les mesures PyMOL de novembre. |

## La configuration

| Fichier | À quoi ça sert |
|---|---|
| `configs/` | **Les six configurations, et elles seules.** `configs/README.md` donne la table lettres ↔ cartes et le mode d'emploi. Les JSON sont générés par `configs/build_configs.py`, pas écrits à la main. |

> Les anciens `mclr_d1.json` et `mclr_3v.json` ont été supprimés le 07.12.2026. Ils
> formaient un second jeu de configurations qui divergeait de `configs/`, et c'est
> cette divergence qui avait fait perdre 21 atomes sur la carte d3.

## Les résultats

| Fichier | À quoi ça sert |
|---|---|
| `designs/d1_run1.cif.gz` | Premier binder produit. Obtenu avant qu'on corrige la description chimique de la toxine — gardé pour comparaison. |
| `designs/d1_run2.cif.gz` | Deuxième binder, sur une chimie correcte. Enfouit 81 % de la surface de la toxine. |

---

## Ce qu'il faut retenir

Un design RFdiffusion est un **squelette** : la forme de la protéine, sans
séquence d'acides aminés. L'attribution des acides aminés vient ensuite, avec
LigandMPNN.

RFdiffusion est **aléatoire** : la même configuration relancée donne une
structure différente. Comparer deux configurations avec un design chacune n'a
aucune valeur — il faut d'abord connaître la dispersion à l'intérieur d'une
configuration, et donc plusieurs dizaines de designs par carte.

---

*Détail technique complet, pièges et messages d'erreur : voir
`rfd3-procedure-and-first-design.md`.*
