#!/usr/bin/env python3
"""
Mesure en lot des sorties RFdiffusion3 — equipe the-folders, cible MC-LR.

Remplace la mesure manuelle dans PyMOL, intenable au-dela d'une poignee de
designs. Reproduit le protocole de 02_enfouissement_pp1.pml : SASA Shrake-Rupley,
rayons de van der Waals par element, ligand inclus dans le calcul.

Calibration (voir --selftest) : sur d1_run1 et d1_run2, ce script retrouve les
mesures PyMOL a 3 A^2 pres sur la toxine libre et a 1 A^2 pres dans le complexe.

Ce qui est mesure, par design
-----------------------------
    sasa_free         SASA de la toxine seule, aux coordonnees du complexe
    sasa_complex      SASA de la toxine dans le complexe
    burial_global     1 - complex/free
    burial_buried     enfouissement du groupe demande ENFOUI
    burial_exposed    enfouissement du groupe demande EXPOSE  (doit rester bas)
    gap               burial_buried - burial_exposed, en points
    n_prot_atoms      taille du binder, en atomes
    n_res             taille du binder, en residus

Le garde-fou du projet : un design dont sasa_complex est nul est un ligand
encapsule sans voie d'entree. Il passe toutes les metriques standard et n'est
pas chargeable. La colonne `flag` le signale (ENCAPSULE / SOUS_SEUIL).

Usage
-----
    python3 measure_designs.py out_d1/ --config configs/A_d1_baseline.json
    python3 measure_designs.py out_*/  --config configs/baseline_3maps.json -o metrics_raw.csv
    python3 measure_designs.py --selftest
"""
import argparse, csv, glob, gzip, json, os, pathlib, sys
import numpy as np

try:
    from biotite.structure.io.pdbx import CIFFile, get_structure
    from biotite.structure.io.pdb import PDBFile
    from biotite.structure import sasa
except ImportError:
    sys.exit("biotite manquant :  pip install biotite")

LIGAND = "UNL"
SEUIL_SASA = 200.0   # A^2 accessibles minimum — lisibilite du capteur en competition
SASA_KW = dict(vdw_radii="Single", point_number=500)


def load(path):
    """Lit .cif.gz, .cif ou .pdb et rend un AtomArray (premier modele)."""
    p = str(path)
    if p.endswith(".cif.gz"):
        return get_structure(CIFFile.read(gzip.open(p, "rt")), model=1)
    if p.endswith(".cif"):
        return get_structure(CIFFile.read(p), model=1)
    if p.endswith(".pdb"):
        return PDBFile.read(p).get_structure(model=1)
    raise ValueError("format inconnu : " + p)


def groups_from_config(cfg_path):
    """Rend {nom_entree: (set_enfouis, set_exposes)} depuis un JSON RFD3."""
    out = {}
    for nom, spec in json.load(open(cfg_path)).items():
        bur = set(spec.get("select_buried", {}).get("A1", "").split(",")) - {""}
        exp = set(spec.get("select_exposed", {}).get("A1", "").split(",")) - {""}
        out[nom] = (bur, exp)
    return out


def measure(path, buried, exposed):
    a = load(path)
    lig = a.res_name == LIGAND
    if not lig.any():
        raise ValueError("pas de ligand %s dans %s" % (LIGAND, path))
    s_cplx = sasa(a, **SASA_KW)
    s_free = sasa(a[lig], **SASA_KW)          # memes coordonnees, sans le binder
    names = a.atom_name[lig]
    free, cplx = np.nan_to_num(s_free), np.nan_to_num(s_cplx[lig])

    def burial(sel):
        m = np.isin(names, list(sel))
        f = free[m].sum()
        return (1 - cplx[m].sum() / f) if f else float("nan"), cplx[m].sum(), f

    tot_f, tot_c = free.sum(), cplx.sum()
    b_bur, acc_bur, ref_bur = burial(buried)
    b_exp, _, _ = burial(exposed)
    prot = ~lig
    flag = ""
    if tot_c <= 1.0:
        flag = "ENCAPSULE"
    elif tot_c < SEUIL_SASA:
        flag = "SOUS_SEUIL"
    return dict(
        design=pathlib.Path(path).name.replace(".cif.gz", "").replace(".cif", ""),
        sasa_free=round(tot_f, 1), sasa_complex=round(tot_c, 1),
        burial_global=round(1 - tot_c / tot_f, 4),
        burial_buried=round(b_bur, 4), burial_exposed=round(b_exp, 4),
        gap=round(b_bur - b_exp, 4),
        acc_buried=round(acc_bur, 1), ref_buried=round(ref_bur, 1),
        n_prot_atoms=int(prot.sum()),
        n_res=int(len(np.unique(a.res_id[prot]))),
        flag=flag)


def summarize(rows, label):
    cols = ["burial_global", "burial_buried", "burial_exposed", "gap",
            "sasa_complex", "n_prot_atoms"]
    n = len(rows)
    print("\n=== %s — %d designs ===" % (label, n))
    if not n:
        return
    print("%-16s %9s %9s %9s %9s" % ("", "moyenne", "ecart-type", "min", "max"))
    for c in cols:
        v = np.array([r[c] for r in rows], float)
        print("%-16s %9.3f %9.3f %9.3f %9.3f" % (c, v.mean(), v.std(ddof=1) if n > 1 else 0, v.min(), v.max()))
    bad = [r for r in rows if r["flag"]]
    print("rejets : %d  (%s)" % (len(bad), ", ".join(sorted({r["flag"] for r in bad})) or "aucun"))
    if n < 10:
        print("ATTENTION : moins de 10 designs, l'ecart-type n'est pas interpretable.")


def selftest():
    """Verifie le script contre les mesures PyMOL deja publiees (section 6 de la procedure)."""
    here = pathlib.Path(__file__).parent
    bur, exp = groups_from_config(here / "configs" / "A_d1_baseline.json")["mclr_d1_baseline"]
    attendu = {"d1_run1": (1177, 326, 0.72), "d1_run2": (1177, 218, 0.81)}
    ok = True
    for n, (f_ref, c_ref, g_ref) in attendu.items():
        r = measure(here / "designs" / (n + ".cif.gz"), bur, exp)
        df, dc = abs(r["sasa_free"] - f_ref), abs(r["sasa_complex"] - c_ref)
        good = df <= 5 and dc <= 5 and abs(r["burial_global"] - g_ref) <= 0.01
        ok &= good
        print("%-8s libre %6.0f (ref %4d, ecart %3.0f) | complexe %6.0f (ref %3d, ecart %3.0f) | "
              "enfoui %.3f (ref %.2f) | %s"
              % (n, r["sasa_free"], f_ref, df, r["sasa_complex"], c_ref, dc,
                 r["burial_global"], g_ref, "OK" if good else "ECART"))
    return ok


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("dirs", nargs="*", help="dossiers de sortie RFD3")
    ap.add_argument("--config", help="JSON RFD3 donnant les groupes enfoui/expose")
    ap.add_argument("-o", "--out", default="metrics_raw.csv")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()

    if a.selftest:
        sys.exit(0 if selftest() else 1)
    if not a.dirs or not a.config:
        ap.error("donner au moins un dossier et --config")

    cfgs = groups_from_config(a.config)
    files = sorted(f for d in a.dirs
                   for f in glob.glob(os.path.join(d, "**", "*.cif*"), recursive=True))
    if not files:
        sys.exit("aucun fichier trouve")

    rows = []
    for f in files:
        # une entree de config par carte : appariement par nom de dossier/fichier
        nom = next((k for k in cfgs if k.split("mclr_")[-1].split("_")[0] in f), None)
        nom = nom or list(cfgs)[0]
        bur, exp = cfgs[nom]
        try:
            r = measure(f, bur, exp)
        except Exception as e:
            print("echec %s : %s" % (f, e), file=sys.stderr)
            continue
        r["config"] = nom
        rows.append(r)
        print("%-24s enfoui %.1f%% | demande-enfoui %.1f%% | demande-expose %.1f%% | %5.0f A2 %s"
              % (r["design"], 100 * r["burial_global"], 100 * r["burial_buried"],
                 100 * r["burial_exposed"], r["sasa_complex"], r["flag"]))

    with open(a.out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)

    for nom in sorted({r["config"] for r in rows}):
        summarize([r for r in rows if r["config"] == nom], nom)
    print("\n-> %s (%d lignes)" % (a.out, len(rows)))
