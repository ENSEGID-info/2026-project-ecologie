# Louis
import pandas as pd
import numpy as np

def ajuster_loi_puissance(debits_m3s: np.ndarray,
                          concentrations_mgl: np.ndarray) -> dict:
    """Ajuste la loi C = a * Q**b entre concentration en MES et débit.

    Fait une régression linéaire sur les logarithmes (numpy.polyfit) :
    log(C) = log(a) + b * log(Q).

    Parameters
    ----------
    debits_m3s : np.ndarray
        Débits du jour associés aux analyses (m3/s), strictement positifs.
    concentrations_mgl : np.ndarray
        Concentrations de MES (mg/L), strictement positives, même taille
        que debits_m3s.

    Returns
    -------
    parametres : dict
        Clés "a" (float, coefficient en mg/L pour Q en m3/s), "b"
        (float, sans unité) et "r2" (float, qualité de l'ajustement).
    """
    pass


def calculer_flux_annuel(debits_m3s: pd.Series, a: float, b: float,
                         surface_bassin_km2: float) -> pd.DataFrame:
    """Calcule le flux annuel de sédiments en suspension.

    Estime la concentration de chaque jour avec C = a * Q**b, en déduit
    le flux journalier (C * Q) puis le somme sur chaque année.

    Parameters
    ----------
    debits_m3s : pd.Series
        Débits journaliers (m3/s), indexés par date.
    a : float
        Coefficient de la loi C = a * Q**b (mg/L pour Q en m3/s).
    b : float
        Exposant de la loi (sans unité).
    surface_bassin_km2 : float
        Surface du bassin versant (km2).

    Returns
    -------
    flux : pd.DataFrame
        Une ligne par année, colonnes "annee" (int), "flux_t_an" (float,
        t/an) et "flux_t_an_km2" (float, t/an/km2).
    """
    pass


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
    pass


def tracer_relation_mes_debit(mes_debit: pd.DataFrame, a: float, b: float,
                              nom_vallee: str, chemin_figure: str) -> None:
    """Trace la relation concentration en MES / débit en échelles log.

    Affiche le nuage de points (débit, concentration) et la courbe
    ajustée C = a * Q**b, avec des axes logarithmiques.

    Parameters
    ----------
    mes_debit : pd.DataFrame
        Colonnes "debit_m3s" (m3/s) et "concentration_mgl" (mg/L).
    a : float
        Coefficient de la loi C = a * Q**b (mg/L pour Q en m3/s).
    b : float
        Exposant de la loi (sans unité).
    nom_vallee : str
        Nom de la vallée, utilisé dans le titre.
    chemin_figure : str
        Chemin du fichier image de sortie (PNG).

    Returns
    -------
    None
    """
    pass



def assembler_indicateurs_station(code_station: str, vallee: str,
                                  crues: pd.DataFrame, vcn10: pd.DataFrame,
                                  flux: pd.DataFrame) -> pd.DataFrame:
    """Assemble les indicateurs hydrologiques d'une station, par année.

    Regroupe le nombre de crues, le débit de pointe maximal, le VCN10 et
    le flux de MES de chaque année, dans le format attendu par le
    sous-groupe 3 (jointure par station et année).

    Parameters
    ----------
    code_station : str
        Code de la station hydrométrique.
    vallee : str
        Nom de la vallée de la station.
    crues : pd.DataFrame
        Tableau des crues (sortie de detecter_crues).
    vcn10 : pd.DataFrame
        VCN10 par année (sortie de calculer_vcn10).
    flux : pd.DataFrame
        Flux de MES par année (sortie de calculer_flux_annuel).

    Returns
    -------
    indicateurs : pd.DataFrame
        Une ligne par année, colonnes "station", "vallee", "annee",
        "n_crues" (int), "pointe_max_m3s" (m3/s), "vcn10_m3s" (m3/s),
        "flux_t_an_km2" (t/an/km2).
    """
    pass


def comparer_vallees(indicateurs: pd.DataFrame) -> pd.DataFrame:
    """Compare les deux vallées sur les indicateurs hydrologiques.

    Calcule, par vallée, la moyenne et l'écart-type des indicateurs
    (crues, VCN10, flux de MES).

    Parameters
    ----------
    indicateurs : pd.DataFrame
        Indicateurs de toutes les stations (sortie de
        assembler_indicateurs_station, concaténée), colonne "vallee"
        incluse.

    Returns
    -------
    synthese : pd.DataFrame
        Une ligne par vallée, avec la moyenne et l'écart-type de chaque
        indicateur (unités des colonnes d'entrée).
    """
    pass
