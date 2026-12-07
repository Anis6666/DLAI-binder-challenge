#!/usr/bin/env python3
"""
Source unique des configurations RFD3 — equipe the-folders, cible MC-LR.

Pourquoi ce fichier existe
--------------------------
Deux jeux de configs concurrents coexistaient dans RFD3/ (mclr_3v.json d'un
cote, configs/A..F.json de l'autre). Ils ne decrivaient pas les memes cartes et
les transcriptions A..F perdaient des atomes : 1 orphelin sur d2, 21 sur d3.
Un atome non annote est un atome sur lequel RFD3 ne recoit aucune consigne.

Regle de fermeture : tout atome non declare enfoui ou partiellement enfoui est
declare expose. La somme des trois classes vaut toujours 71, par construction.

Usage
-----
    python3 build_configs.py                 # ecrit A..F + baseline_3maps.json
    python3 build_configs.py --check         # valide sans rien reecrire
    python3 build_configs.py --cif <chemin>  # pointer ailleurs que le CIF partage

Le CIF
------
Un seul fichier pour toute l'equipe, sur le volume de groupe g13 :
    /scratch/shared_mclr/mclr_unl.cif          depuis le conteneur
    .../scratch-g13/shared_mclr/mclr_unl.cif   depuis le jumphost
Il n'y a donc pas de chemin par personne a regenerer, et plus de risque qu'un
chemin commite casse les lancements de quelqu'un d'autre. Produit par gen_cif.py
le 07.12.2026 : 71 atomes, 72 liaisons, un seul bloc chem_comp_bond.
"""
import argparse, json, pathlib, sys

# --- univers des 71 atomes lourds de MC-LR, nommage du CIF UNL (1FJM) --------
# Verifie contre chem_comp_bond de mclr_unl.cif : correspondance exacte.
SEGMENTS = {
    "distal":      "C21,C22,C23,C24,C25,C26,C27,C28,C29,C30,C31,O7",  # phenyle C24-C29 + methoxy O7
    "diene":       "C32,C33,C34,C35,C36",
    "proximal":    "C37,C38,C39,C40",
    "coo_glu":     "C42,O9,O12",
    "coo_measp":   "C10,O3,O4",
}
RESTE = ("N1,C1,C2,C3,O1,N2,C4,C5,O2,C6,C7,C8,C9,C11,N3,C12,C13,C14,O5,N4,"
         "C15,C16,O6,C17,C18,C19,N5,C20,N6,N7,N8,O8,N9,C41,C43,C44,C45,O10,"
         "N10,C46,C47,C48,C49,O11")

def atoms(*keys):
    out = []
    for k in keys:
        out += SEGMENTS[k].split(",")
    return out

UNIVERS = set(atoms(*SEGMENTS) + RESTE.split(","))
assert len(UNIVERS) == 71, len(UNIVERS)

# --- les trois cartes d'epitope (RATIONALE_v3, tableau des designs) ----------
# Transcrites depuis mclr_3v.json, qui est le jeu complet et fait reference.
CARTES = {
    "d1": {  # gouttiere pleine longueur + un contact polaire
        "buried":    atoms("distal", "diene", "proximal", "coo_glu"),
        "partially": [],
        "hbond_acceptor": ["O9", "O12", "O7"],
    },
    "d2": {  # poche distale, macrocycle expose — la carte de repli
        "buried":    atoms("distal"),
        "partially": atoms("diene"),
        "hbond_acceptor": ["O7"],
    },
    "d3": {  # proximal + diene enfouis, distal partiellement, deux carboxylates
        "buried":    atoms("proximal", "diene"),
        "partially": atoms("distal", "coo_glu", "coo_measp"),
        "hbond_acceptor": ["O9", "O12", "O3", "O4"],
    },
}

CIF_PARTAGE = "/scratch/shared_mclr/mclr_unl.cif"

LONGUEURS = {"baseline": "70-100", "shorter": "60-80"}
LETTRES = {("d1","baseline"):"A", ("d1","shorter"):"B",
           ("d2","baseline"):"C", ("d2","shorter"):"D",
           ("d3","baseline"):"E", ("d3","shorter"):"F"}


def build(carte, variante, cif):
    c = CARTES[carte]
    buried, partially = list(c["buried"]), list(c["partially"])
    exposed = sorted(UNIVERS - set(buried) - set(partially),
                     key=lambda a: (a[0], int(a[1:])))
    spec = {"input": cif, "ligand": "UNL", "length": LONGUEURS[variante],
            "select_buried": {"A1": ",".join(buried)}}
    if partially:
        spec["select_partially_buried"] = {"A1": ",".join(partially)}
    spec["select_exposed"] = {"A1": ",".join(exposed)}
    spec["select_hbond_acceptor"] = {"A1": ",".join(c["hbond_acceptor"])}
    return spec


def check(spec, nom):
    cls = {k: set(spec.get("select_" + k, {}).get("A1", "").split(",")) - {""}
           for k in ("buried", "partially_buried", "exposed")}
    tot = set().union(*cls.values())
    errs = []
    if tot != UNIVERS:
        errs.append("orphelins %s / hors-univers %s"
                    % (sorted(UNIVERS - tot), sorted(tot - UNIVERS)))
    if sum(map(len, cls.values())) != len(tot):
        errs.append("atome declare dans deux classes")
    hb = set(spec["select_hbond_acceptor"]["A1"].split(","))
    if hb - UNIVERS:
        errs.append("accepteur inconnu %s" % sorted(hb - UNIVERS))
    print("%-22s bur %2d  pbur %2d  exp %2d  total %2d  %s"
          % (nom, len(cls["buried"]), len(cls["partially_buried"]),
             len(cls["exposed"]), len(tot), "OK" if not errs else "ECHEC: " + "; ".join(errs)))
    return not errs


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--cif", default=CIF_PARTAGE, help="chemin du CIF (defaut : le CIF partage)")
    ap.add_argument("--check", action="store_true", help="valider sans ecrire")
    a = ap.parse_args()
    cif = a.cif
    here = pathlib.Path(__file__).parent
    ok = True
    for (carte, variante), lettre in sorted(LETTRES.items(), key=lambda x: x[1]):
        nom = "mclr_%s_%s" % (carte, variante)
        spec = build(carte, variante, cif)
        ok &= check(spec, "%s_%s_%s" % (lettre, carte, variante))
        if not a.check:
            (here / ("%s_%s_%s.json" % (lettre, carte, variante))).write_text(
                json.dumps({nom: spec}, indent=2) + "\n")
    lot = {"mclr_%s_baseline" % c: build(c, "baseline", cif) for c in CARTES}
    ok &= all(check(s, "lot/" + n) for n, s in lot.items())
    if not a.check:
        (here / "baseline_3maps.json").write_text(json.dumps(lot, indent=2) + "\n")
    print("\nCIF :", cif)
    sys.exit(0 if ok else 1)
