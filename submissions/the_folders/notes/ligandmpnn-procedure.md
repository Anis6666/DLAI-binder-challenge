# LigandMPNN — procédure, pièges et contrôle sans ligand

**Équipe the-folders · 7 décembre 2026 · Anis**
**Première exécution réussie sur `d1_run2`, et contrôle sans ligand dans la foulée.**

> Rien ici n'est à redécouvrir. Le détail de RFD3 est dans
> `rfd3-procedure-and-first-design.md`.

---

## 1. Le conteneur — ne rien installer

Il existe une image dédiée, documentée dans `LigandMPNN_TUTORIAL.md` à la racine
du dépôt (arrivée le 18.11.2026, après notre fork). Elle contient
`/opt/LigandMPNN/` et tous les poids dans `/opt/LigandMPNN/model_params/`.

```bash
runai submit --name mpnn-g13 \
  -i registry.rcp.epfl.ch/proteindesign-containers/ligandmpnn:2026.1 \
  --interactive --attach --node-pools default -g 1 \
  --existing-pvc claimname=make-dlai-scratch-g13,path=/scratch \
  --existing-pvc claimname=make-dlai-shared-ro,path=/shared \
  --command -- /bin/bash
```

> **Le tutoriel donne `g02`**, qui est leur exemple. Notre groupe est **`g13`**.

**Ne pas cloner le dépôt GitHub de LigandMPNN.** Nous l'avons fait avant de
trouver le tutoriel : il faut alors installer `prody`, `ml_collections`,
`dm-tree`, et corriger le `np.int` d'openfold supprimé depuis numpy 1.24. Une
demi-heure pour rien. Le conteneur dédié n'a besoin de rien.

---

## 2. La chaîne complète

```
RFD3 → .cif.gz → [transformer.py] → .pdb → [run.py] → séquences .fa
```

### 2.1 Conversion

```bash
python /shared/usefull_code/transformer.py <dossier_cif> <dossier_pdb>
```

> `transformer.py` **échoue dans le conteneur rfd3** : `No module named 'Bio'`.
> Biopython n'y est pas. Dans le conteneur ligandmpnn, il fonctionne.
> Dépannage si besoin : `pip install biopython`.

**Le contrôle à ne jamais sauter**, parce que c'est l'échec silencieux le plus
coûteux de la chaîne :

```bash
grep -c "^HETATM" <fichier>.pdb    # doit valoir 71 — les atomes de la toxine
grep -c "^ATOM"   <fichier>.pdb    # 671 pour d1_run2 — les atomes du binder
```

Si le premier donne 0, le ligand a été perdu. LigandMPNN produira alors des
séquences **sans aucune erreur**, en travaillant sur un binder sans cible.

> `grep -c "UNL"` donne 72 et non 71 : la ligne `TER` porte aussi le nom du
> résidu. C'est normal, compter les `HETATM`.

### 2.2 Conception de séquence

```bash
python /opt/LigandMPNN/run.py \
  --model_type ligand_mpnn \
  --checkpoint_ligand_mpnn /opt/LigandMPNN/model_params/ligandmpnn_v_32_010_25.pt \
  --pdb_path <complexe>.pdb \
  --out_folder <sortie> \
  --omit_AA C \
  --number_of_batches 8
```

| Drapeau | Pourquoi |
|---|---|
| `--model_type ligand_mpnn` | **Sans lui, c'est ProteinMPNN, qui ignore le ligand.** Le tutoriel officiel montre `protein_mpnn` : c'est leur exemple générique, pas notre cas. |
| `--omit_AA C` | Zéro cystéine. Contrainte du brief, Mdha électrophile. Vérifié : 0 dans les 15 séquences produites. |
| `--number_of_batches 8` | Huit séquences par squelette. |

La ligne à surveiller dans la sortie : `The number of ligand atoms parsed is
equal to: 71`. C'est la confirmation que le conditionnement est actif.

Sorties : `seqs/*.fa`, `backbones/*.pdb`, et `packed/` (vide sans empaquetage
des chaînes latérales).

---

## 3. Le contrôle sans ligand — 07.12.2026

Même squelette, même exclusion des cystéines, modèle aveugle au ligand :

```bash
python /opt/LigandMPNN/run.py \
  --model_type protein_mpnn \
  --checkpoint_protein_mpnn /opt/LigandMPNN/model_params/proteinmpnn_v_48_020.pt \
  --pdb_path <complexe>.pdb \
  --out_folder <sortie_sans_ligand> \
  --omit_AA C \
  --number_of_batches 8
```

**Objectif :** savoir si ce qu'on observe vient du ligand ou du seul squelette.
Sans ce contrôle, toute interprétation des séquences est une conjecture.

### 3.1 Le ligand agit, et sur la poche seulement

Poche = les 36 résidus dont un atome est à moins de 5 Å de la toxine.

| Zone | Positions où les deux jeux divergent |
|---|---|
| Poche (36 résidus) | **25 %** |
| Hors poche (63 résidus) | 10 % |

Deux fois et demie plus de divergence dans la poche. Le conditionnement agit là
où il doit agir.

### 3.2 Mais dans le sens inverse de l'intuition

| Poche | avec ligand | sans ligand |
|---|---|---|
| Gros hydrophobes (FWYLIM) | 31 % | **49 %** |
| Aromatiques | 5 % | **12 %** |
| Alanine | 24 % | 12 % |

**Sans ligand, la poche est plus grasse.** ProteinMPNN ne voit qu'une cavité et
la remplit d'un cœur hydrophobe. LigandMPNN sait que la place est occupée et
laisse le volume libre.

> **Erreur évitée de justesse.** Avant ce contrôle, nous avions relevé un
> tryptophane conservé dans la poche et l'avions pris pour la signature du
> conditionnement. Le contrôle montre l'inverse : en position 5, W apparaît dans
> 6 designs sur 7 **sans** ligand et dans aucun des 8 avec. C'est une propriété
> du squelette. Sans contrôle, cette affirmation serait partie dans le rendu.

### 3.3 Ce qui soutient réellement l'hypothèse d1

Aux deux atomes que nos configs déclarent accepteurs :

| Position | Près de | Avec ligand | Sans ligand |
|---|---|---|---|
| **8** | méthoxy `O7` | K E E R W W W R — **6/8 donneurs H** | L I V I L L L — **0/7** |
| **56** | carboxylate `O9`/`O12` | T A T T T T T T — **7/8 donneurs H** | I I I I I I I — **0/7** |

Le modèle informé place un donneur de liaison hydrogène là où le modèle aveugle
place un hydrophobe pur. Zéro sur sept des deux côtés : ce n'est pas du bruit.

C'est la démonstration de l'argument central de d1 — l'affinité par la surface,
la spécificité par un contact directionnel.

### 3.4 Réserves, à ne pas omettre

**Huit séquences contre sept, sur un seul squelette, une graine chacun.** La
variation entre tirages est forte : un run antérieur, graine 5834, donnait W en
position 8 dans 7 designs sur 8 ; le run graine 31398 en donne 3 sur 8. Avec si
peu d'échantillons, **seules les positions à 0/7 contre 6/8 sont solides**.

**Les confiances ne se comparent pas.** 0,448 avec ligand contre 0,382 sans,
mais ce sont deux modèles différents, pas deux conditions d'un même modèle. Ce
chiffre ne mesure pas l'apport du ligand et n'a pas sa place dans le rapport.

**Taux d'alanine global : 31 %**, contre environ 8 % naturel. C'est un effet de
la température basse (`T=0.1`, défaut) et de la surface, pas de la poche. À
tester en production : `T=0.2` ou `0.3`, et les poids `solublempnn_v_48_*`
disponibles dans `/shared/weights/`, puisque le brief exige une protéine soluble
dans *E. coli*.

---

## 4. À reporter dans le RATIONALE

Le contrôle relève de la **justification de méthode**, l'un des quatre critères
de notation. Version courte, à insérer en fin de section *Approach* :

> A ligand-blind control (ProteinMPNN on the same backbone) separates
> ligand-driven choices from backbone artefacts: pocket positions diverge
> between the two 25% of the time versus 10% elsewhere, and at both declared
> acceptors the ligand-aware model places an H-bond donor where the blind model
> places a pure hydrophobe.

**53 mots.** Le RATIONALE est à 800 mots pile, le plafond. Il faut donc retirer
53 mots ailleurs — la section *Target face*, déjà resserrée à 115 mots, peut
encore perdre son dernier paragraphe sur la réactivité croisée, qui est
redondant avec *What would prove us wrong*.

---

## 5. Pièges rencontrés

| Piège | Signature | Remède |
|---|---|---|
| Mauvais conteneur | pas de `/opt/LigandMPNN` | utiliser `ligandmpnn:2026.1`, pas `rfd3:2026.1` |
| Biopython absent | `No module named 'Bio'` dans transformer.py | conteneur ligandmpnn, ou `pip install biopython` |
| Clone inutile du dépôt | `prody`, `ml_collections`, `dm-tree` manquants, puis `np.int` supprimé depuis numpy 1.24 | ne pas cloner, le conteneur a tout |
| Ligand perdu à la conversion | aucune erreur, séquences fausses | `grep -c "^HETATM"` doit valoir 71 |
| `protein_mpnn` par défaut dans le tutoriel | aucune erreur, ligand ignoré | `--model_type ligand_mpnn` |
| Groupe du tutoriel | `claimname=...-g02` | notre groupe est **g13** |
| Job déjà existant | `Job name job with name X already exists` | `runai delete job X` avant de relancer |
| Commandes enchaînées après `exit` | la ligne suivante est avalée par le conteneur | attendre l'invite du Mac |

---

## 6. Prochaine étape

Le contrôle est fait sur un squelette. À l'échelle de la production, il faudra :

1. Les 300 designs RFD3 sur les trois cartes (`configs/baseline_3maps.json`)
2. Le filtrage géométrique par `measure_designs.py` — gratuit, sans GPU
3. LigandMPNN **sur les survivants seulement** : le repliement est le poste
   coûteux, il faut réduire le nombre de candidats avant d'y arriver
4. Validation du repliement — outil à confirmer avec les encadrants : ni Boltz
   ni AlphaFold 3 ne sont sur le cluster, seuls `alphafold` (AF2 via ColabDesign)
   et `chai` figurent dans `/shared/weights/`. Le tutoriel renvoie vers
   alphafoldserver.com. **Le RATIONALE promet Boltz + AF3 : à corriger.**
