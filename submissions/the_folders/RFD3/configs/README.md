# `configs/` — les six configurations RFD3

## Lettres et cartes : deux axes, pas deux nomenclatures

Une confusion revient : les documents parlent de **A, B, C…** et les designs
s'appellent **d1, d2, d3**. Ce ne sont pas deux noms pour la même chose.

- **d1, d2, d3** sont les **trois cartes d'épitope** du RATIONALE : quelle face
  de la toxine on demande d'enfouir.
- **A à F** sont les **six runs** : chaque carte × deux longueurs de binder.

| Lettre | Carte | Longueur | Stratégie de la carte |
|---|---|---|---|
| **A** | d1 | 70-100 | Adda enfoui sur toute sa longueur, un carboxylate contacté |
| **B** | d1 | 60-80 | idem, binder plus court |
| **C** | d2 | 70-100 | Distal seul enfoui, macrocycle exposé — la carte de repli |
| **D** | d2 | 60-80 | idem, binder plus court |
| **E** | d3 | 70-100 | Proximal + diène enfouis, deux carboxylates contactés |
| **F** | d3 | 60-80 | idem, binder plus court |

`baseline_3maps.json` regroupe A, C et E dans un seul fichier à trois entrées,
pour lancer les trois cartes en un seul run.

## Ces fichiers sont générés, pas écrits à la main

`build_configs.py` est la source unique. Il part des cinq segments de la toxine
(distal, diène, proximal, et les deux carboxylates), compose les trois cartes,
et **déduit `select_exposed` par complément** : tout atome non déclaré enfoui ou
partiellement enfoui est exposé. La somme des trois classes vaut 71 par
construction.

```bash
python3 build_configs.py                 # régénère tout
python3 build_configs.py --check         # valide sans rien réécrire
python3 build_configs.py --cif <chemin>  # pointer ailleurs que le CIF partagé
```

### Le CIF est partagé, il n'y a pas de chemin par personne

Les configs pointent toutes vers `/scratch/shared_mclr/mclr_unl.cif`, un seul
fichier sur le volume de groupe g13, que tout le monde monte au même endroit.
Depuis le jumphost c'est `.../scratch-g13/shared_mclr/mclr_unl.cif`.

C'est voulu : tant que chacun avait sa copie sous son propre GASPAR, le chemin
commité cassait les lancements des autres — les six configs ont passé une
semaine à pointer vers un dossier que leur auteur était seul à posséder.

**Modifier un JSON à la main est à éviter** : la prochaine exécution du script
écrase la modification. Les cartes se changent dans `CARTES`, en haut du script.

## Ce qui était cassé (corrigé le 02.12.2026)

Les transcriptions précédentes de C à F perdaient des atomes. Un atome non
annoté n'est pas neutre : c'est un atome sur lequel RFD3 ne reçoit **aucune**
consigne.

| Fichier | Atomes annotés | Manquants |
|---|---|---|
| C, D (d2) | 70 / 71 | `O7` — déclaré accepteur de liaison H sans être classé |
| E, F (d3) | 50 / 71 | 21 atomes, dont `C21, C22, C23, C30, C31` — le distal, que d3 doit justement laisser partiellement exposé |

A et B étaient corrects : seul le chemin du CIF a changé.

Les cartes d2 et d3 viennent de `mclr_3v.json`, qui est le jeu complet et fait
référence. Les versions de `configs/` en étaient une transcription dégradée :
la classe `select_partially_buried` y avait disparu, et ses atomes avec elle.

## Le piège des trois classes

RFD3 connaît **trois** niveaux, pas deux (`rfd3/inference/input_parsing.py`) :

| Classe | `rasa_bin` | Signal |
|---|---|---|
| `select_buried` | 0 / 3 | enfouir |
| `select_partially_buried` | 1 | enfouissement **intermédiaire** |
| `select_exposed` | 2 | garder ouvert — **le signal le plus fort** |

`partially_buried` demande donc **plus** d'enfouissement que `exposed`. Sur d3,
les 18 atomes partiellement enfouis sont un choix délibéré. Si la sur-fermeture
observée sur d1 se reproduit sur d3, ce sont ces 18 atomes qu'il faut basculer
en `select_exposed`, pas l'inverse.
