# Louis
"""Fonctions MES / debits / indicateurs annuels (projet Ecologie).

Chaque ligne est commentee. Les tests en bas du fichier (bloc __main__)
utilisent de petits jeux inventes dont la reponse est connue a la main.
"""

import numpy as np                 # calcul numerique (tableaux, logarithmes)
import pandas as pd                # tableaux de donnees (DataFrame, Series)
import matplotlib.pyplot as plt    # figures


# %% 1. Ajustement de la loi C = a * Q**b
def ajuster_loi_puissance(debits_m3s: np.ndarray,
                          concentrations_mgl: np.ndarray) -> dict:
    """Ajuste la loi C = a * Q**b entre concentration en MES et debit.

    Fait une regression lineaire sur les logarithmes (numpy.polyfit) :
    log(C) = log(a) + b * log(Q).

    Parameters
    ----------
    debits_m3s : np.ndarray
        Debits du jour associes aux analyses (m3/s), strictement positifs.
    concentrations_mgl : np.ndarray
        Concentrations de MES (mg/L), strictement positives, meme taille
        que debits_m3s.

    Returns
    -------
    parametres : dict
        Cles "a" (float, coefficient en mg/L pour Q en m3/s), "b"
        (float, sans unite) et "r2" (float, qualite de l'ajustement).
    """
    q = np.asarray(debits_m3s, dtype=float)             # convertit l'entree en tableau numpy de flottants
    c = np.asarray(concentrations_mgl, dtype=float)     # idem pour les concentrations
    # Le log n'existe que pour des valeurs > 0 : on garde les couples valides.
    masque = (q > 0) & (c > 0) & np.isfinite(q) & np.isfinite(c)  # True si le couple (Q, C) est exploitable
    q, c = q[masque], c[masque]                         # on ne garde que les couples valides
    if len(q) < 3:                                      # moins de 3 points : l'ajustement n'a pas de sens
        raise ValueError("Pas assez de couples (debit, MES) valides pour ajuster la loi.")
    log_q = np.log(q)                                   # logarithme neperien des debits
    log_c = np.log(c)                                   # logarithme neperien des concentrations
    b, log_a = np.polyfit(log_q, log_c, 1)              # droite log_c = b*log_q + log_a (degre 1) : renvoie pente puis ordonnee
    log_c_pred = log_a + b * log_q                      # valeurs de log(C) predites par la droite
    ss_res = np.sum((log_c - log_c_pred) ** 2)          # somme des carres des residus (ce que la droite n'explique pas)
    ss_tot = np.sum((log_c - log_c.mean()) ** 2)        # variance totale de log(C) autour de sa moyenne
    r2 = 1 - ss_res / ss_tot if ss_tot > 0 else float("nan")  # R2 = part de variance expliquee (nan si tous les C sont egaux)
    return {"a": float(np.exp(log_a)),                  # a = exp(ordonnee a l'origine), pour revenir hors logarithme
            "b": float(b),                              # b = pente de la droite en echelle log-log
            "r2": float(r2)}                            # qualite de l'ajustement (R2 calcule sur les logs)


# %% 2. Flux annuel de sediments en suspension
def calculer_flux_annuel(debits_m3s: pd.Series, a: float, b: float,
                         surface_bassin_km2: float) -> pd.DataFrame:
    """Calcule le flux annuel de sediments en suspension.

    Estime la concentration de chaque jour avec C = a * Q**b, en deduit
    le flux journalier (C * Q) puis le somme sur chaque annee.

    Parameters
    ----------
    debits_m3s : pd.Series
        Debits journaliers (m3/s), indexes par date.
    a : float
        Coefficient de la loi C = a * Q**b (mg/L pour Q en m3/s).
    b : float
        Exposant de la loi (sans unite).
    surface_bassin_km2 : float
        Surface du bassin versant (km2).

    Returns
    -------
    flux : pd.DataFrame
        Une ligne par annee, colonnes "annee" (int), "flux_t_an" (float,
        t/an) et "flux_t_an_km2" (float, t/an/km2).
    """
    q = debits_m3s.dropna().astype(float)               # retire les jours sans mesure
    q.index = pd.to_datetime(q.index)                   # s'assure que l'index est bien de type date
    q = q[q >= 0]                                       # un debit negatif est une erreur : on l'ecarte
    # Unites : 1 mg/L = 1 g/m3, donc C (g/m3) * Q (m3/s) = flux en g/s.
    # Un jour = 86400 s, et 1 t = 1 000 000 g.
    flux_jour_t = a * q ** b * q * 86400 / 1e6          # flux de chaque jour en tonnes : C * Q * duree / conversion
    flux_an_t = flux_jour_t.groupby(q.index.year).sum() # somme des flux journaliers pour chaque annee
    flux = pd.DataFrame({"annee": flux_an_t.index.astype(int),         # annee (entier)
                         "flux_t_an": flux_an_t.to_numpy(),            # flux annuel (t/an)
                         "flux_t_an_km2": flux_an_t.to_numpy() / surface_bassin_km2})  # flux specifique (t/an/km2)
    return flux.reset_index(drop=True)                  # numerotation propre des lignes 0, 1, 2...


# %% 3. Export CSV des MES
def exporter_mes_csv(mes: pd.DataFrame, chemin_csv: str) -> None:
    """Enregistre les analyses de MES d'une station dans un fichier CSV.

    Parameters
    ----------
    mes : pd.DataFrame
        Colonnes "station" (str), "date" (datetime) et
        "concentration_mgl" (float, mg/L).
    chemin_csv : str
        Chemin du fichier CSV de sortie.

    Returns
    -------
    None
    """
    sortie = mes[["station", "date", "concentration_mgl"]].copy()   # ne garde que les 3 colonnes du contrat (copie pour ne pas modifier l'original)
    sortie["date"] = pd.to_datetime(sortie["date"]).dt.strftime("%Y-%m-%d")  # dates au format AAAA-MM-JJ
    # Contrat a valider avec le SG3 : separateur ";", decimale ".", encodage UTF-8, avec en-tete.
    sortie.to_csv(chemin_csv, sep=";", decimal=".", encoding="utf-8", index=False)  # index=False : pas de colonne de numeros de ligne


# %% 4. Figure concentration / debit
def tracer_relation_mes_debit(mes_debit: pd.DataFrame, a: float, b: float,
                              nom_vallee: str, chemin_figure: str) -> None:
    """Trace la relation concentration en MES / debit en echelles log.

    Affiche le nuage de points (debit, concentration) et la courbe
    ajustee C = a * Q**b, avec des axes logarithmiques.

    Parameters
    ----------
    mes_debit : pd.DataFrame
        Colonnes "debit_m3s" (m3/s) et "concentration_mgl" (mg/L).
    a : float
        Coefficient de la loi C = a * Q**b (mg/L pour Q en m3/s).
    b : float
        Exposant de la loi (sans unite).
    nom_vallee : str
        Nom de la vallee, utilise dans le titre.
    chemin_figure : str
        Chemin du fichier image de sortie (PNG).

    Returns
    -------
    None
    """
    d = mes_debit[(mes_debit["debit_m3s"] > 0) & (mes_debit["concentration_mgl"] > 0)]  # echelle log : valeurs > 0 uniquement
    fig, ax = plt.subplots(figsize=(6, 5))              # cree la figure et son unique graphique
    ax.scatter(d["debit_m3s"], d["concentration_mgl"],  # nuage de points : x = debit, y = concentration
               s=15, alpha=0.6, label="analyses")       # petits points semi-transparents
    q_courbe = np.logspace(np.log10(d["debit_m3s"].min()),  # 100 debits regulierement espaces en echelle log,
                           np.log10(d["debit_m3s"].max()), 100)  # du plus petit au plus grand debit observe
    ax.plot(q_courbe, a * q_courbe ** b, color="red",   # courbe de la loi ajustee C = a * Q**b
            label=f"C = {a:.2f} Q^{b:.2f}")             # legende avec les valeurs de a et b
    ax.set_xscale("log")                                # axe des x logarithmique
    ax.set_yscale("log")                                # axe des y logarithmique
    ax.set_xlabel("Debit (m3/s)")                       # titre de l'axe x avec l'unite
    ax.set_ylabel("Concentration en MES (mg/L)")        # titre de l'axe y avec l'unite
    ax.set_title(f"MES et debit - {nom_vallee}")        # titre avec le nom de la vallee
    ax.grid(which="both", alpha=0.3)                    # quadrillage leger
    ax.legend()                                         # affiche la legende
    fig.tight_layout()                                  # ajuste les marges pour que rien ne soit coupe
    fig.savefig(chemin_figure, dpi=150)                 # enregistre l'image en PNG
    plt.close(fig)                                      # libere la memoire (utile si on trace beaucoup de figures)


# %% 5. Indicateurs annuels d'une station
def assembler_indicateurs_station(code_station: str, vallee: str,
                                  crues: pd.DataFrame, vcn10: pd.DataFrame,
                                  flux: pd.DataFrame) -> pd.DataFrame:
    """Assemble les indicateurs hydrologiques d'une station, par annee.

    Regroupe le nombre de crues, le debit de pointe maximal, le VCN10 et
    le flux de MES de chaque annee, dans le format attendu par le
    sous-groupe 3 (jointure par station et annee).

    Hypotheses sur les entrees (a verifier avec detecter_crues et calculer_vcn10) :
    crues a les colonnes "date" et "debit_pointe_m3s" ; vcn10 a "annee" et
    "vcn10_m3s" ; flux a "annee" et "flux_t_an_km2".

    Parameters
    ----------
    code_station : str
        Code de la station hydrometrique.
    vallee : str
        Nom de la vallee de la station.
    crues : pd.DataFrame
        Tableau des crues (sortie de detecter_crues).
    vcn10 : pd.DataFrame
        VCN10 par annee (sortie de calculer_vcn10).
    flux : pd.DataFrame
        Flux de MES par annee (sortie de calculer_flux_annuel).

    Returns
    -------
    indicateurs : pd.DataFrame
        Une ligne par annee, colonnes "station", "vallee", "annee",
        "n_crues" (int), "pointe_max_m3s" (m3/s), "vcn10_m3s" (m3/s),
        "flux_t_an_km2" (t/an/km2).
    """
    annee_crue = pd.to_datetime(crues["date"]).dt.year  # annee de chaque crue, extraite de sa date
    crues_an = (crues.assign(annee=annee_crue)          # ajoute la colonne annee (sans modifier le tableau d'origine)
                .groupby("annee")                       # regroupe les crues par annee
                .agg(n_crues=("debit_pointe_m3s", "size"),          # nombre de crues de l'annee
                     pointe_max_m3s=("debit_pointe_m3s", "max"))    # plus forte pointe de l'annee
                .reset_index())                         # "annee" redevient une colonne normale
    res = (vcn10[["annee", "vcn10_m3s"]]                # part du tableau des VCN10...
           .merge(flux[["annee", "flux_t_an_km2"]], on="annee", how="outer")   # ...ajoute les flux de MES (outer : garde toutes les annees)
           .merge(crues_an, on="annee", how="outer"))   # ...ajoute les crues
    res["n_crues"] = res["n_crues"].fillna(0).astype(int)   # une annee sans crue detectee = 0 crue (et non "inconnu")
    res.insert(0, "station", code_station)              # ajoute la colonne station en 1re position
    res.insert(1, "vallee", vallee)                     # ajoute la colonne vallee en 2e position
    res = res.sort_values("annee").reset_index(drop=True)   # tri chronologique et numerotation propre
    return res[["station", "vallee", "annee", "n_crues",    # ordre exact des colonnes du contrat
                "pointe_max_m3s", "vcn10_m3s", "flux_t_an_km2"]]


# %% 6. Comparaison des vallees
def comparer_vallees(indicateurs: pd.DataFrame) -> pd.DataFrame:
    """Compare les deux vallees sur les indicateurs hydrologiques.

    Calcule, par vallee, la moyenne et l'ecart-type des indicateurs
    (crues, VCN10, flux de MES).

    Parameters
    ----------
    indicateurs : pd.DataFrame
        Indicateurs de toutes les stations (sortie de
        assembler_indicateurs_station, concatenee), colonne "vallee"
        incluse.

    Returns
    -------
    synthese : pd.DataFrame
        Une ligne par vallee, avec la moyenne et l'ecart-type de chaque
        indicateur (unites des colonnes d'entree).
    """
    colonnes = ["n_crues", "pointe_max_m3s", "vcn10_m3s", "flux_t_an_km2"]  # indicateurs a comparer
    synthese = indicateurs.groupby("vallee")[colonnes].agg(["mean", "std"])  # moyenne et ecart-type par vallee
    synthese.columns = [f"{col}_{'moy' if stat == 'mean' else 'std'}"        # aplatit les noms de colonnes :
                        for col, stat in synthese.columns]                   # ("vcn10_m3s", "mean") -> "vcn10_m3s_moy"
    return synthese.reset_index()                       # "vallee" redevient une colonne normale


# %% Tests sur donnees inventees (reponse connue a la main)
if __name__ == "__main__":
    # Test 1 : donnees parfaites C = 10 * Q**0.5 -> on doit retrouver a=10, b=0.5, r2=1
    q_test = np.array([1.0, 2.0, 4.0, 8.0])
    p = ajuster_loi_puissance(q_test, 10 * q_test ** 0.5)
    assert abs(p["a"] - 10) < 1e-6 and abs(p["b"] - 0.5) < 1e-6 and abs(p["r2"] - 1) < 1e-9

    # Test 2 : 365 jours a Q = 1 m3/s, C = 10 mg/L constante (a=10, b=0), bassin de 100 km2
    # flux = 10 g/m3 * 1 m3/s * 86400 s * 365 j / 1e6 = 315.36 t ; /100 km2 = 3.1536 t/km2
    serie = pd.Series(1.0, index=pd.date_range("2023-01-01", periods=365))
    f = calculer_flux_annuel(serie, a=10, b=0, surface_bassin_km2=100)
    assert abs(f.loc[0, "flux_t_an"] - 315.36) < 1e-6
    assert abs(f.loc[0, "flux_t_an_km2"] - 3.1536) < 1e-6

    # Test 3 : 2 crues en 2020 (max 80), 1 en 2021, aucune en 2022
    crues_t = pd.DataFrame({"date": ["2020-03-01", "2020-05-01", "2021-01-01"],
                            "debit_pointe_m3s": [50.0, 80.0, 40.0]})
    vcn_t = pd.DataFrame({"annee": [2020, 2021, 2022], "vcn10_m3s": [2.0, 1.5, 1.0]})
    flux_t = pd.DataFrame({"annee": [2020, 2021, 2022], "flux_t_an_km2": [3.0, 2.0, 1.0]})
    ind = assembler_indicateurs_station("Q0000000", "Ossau", crues_t, vcn_t, flux_t)
    assert list(ind["n_crues"]) == [2, 1, 0] and ind.loc[0, "pointe_max_m3s"] == 80.0
    print(comparer_vallees(ind))
    print("Tests OK")