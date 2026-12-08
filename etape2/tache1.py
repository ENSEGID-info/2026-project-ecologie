# Gabriela
import pandas as pd
import numpy as np


def charger_debits_station(stations, code_station: str) -> pd.Series:
    """Charge la chronique de débits journaliers d'une station.

    Lit le fichier HydroPortail, garde la station demandée et supprime
    les valeurs aberrantes comme les débits négatifs. On a donc les débits moyens quotidiens.
    
    Parameters
    ----------
    chemin_fichier : str
        Chemin du fichier de débits (CSV HydroPortail).
    code_station : str
        Appellation de la station (avec des nombres généralement).
        
    Returns
    -------
    debits_m3s : pd.Series
        Débits moyens journaliers en m3/s associés à leurs dates.

   
   """
   Q_sans_traitement = pd.read_csv(mettre chemin)
   
   colonne_debit = ""
   
   # On enlève les valeurs négatives:
   Q=Q_sans_traitement[Q_sans_traitement[colonne_debit] <= 0]

   
   
   
   
   
   
   
   
    pass


def calculer_periode_couverture(debits_m3s: pd.Series) -> dict:
    """Calcul de la période couverte lors d'une mesure de débits.

    Donne la première et la dernière date de mesure ainsi que la part
    de jours où il n'y a pas eu de mesure entre les deux.

    Parameters
    ----------
    debits_m3s : pd.Series
        Débits journaliers (m3/s) indexés par date.

    Returns
    -------
    couverture : dict
        Indications du début de la mesure ("debut" avec pd.Timestamp) et de la fin ("fin" avec pd.Timestamp),
        du nombre de jours sans mesure ("n_jours" (int)) et du pourcentage de jours durant lesquels il n'y a pas eu de mesure ("part_manquante" (float entre 0 et 1)).
    """
    pass


def tracer_chronique_debits(debits_m3s: pd.Series, code_station: str,
                            chemin_figure: str) -> None:
    """Trace la variation des mesures de débits journaliers d'une station au cours du temps.

    Enregistrement de la figure dans un fichier image (png).
    

    Parameters
    ----------
    debits_m3s : pd.Series
        Débits journaliers (m3/s) associés à leurs dates.
    code_station : str
        Code de la station (titre de la figure ?)
    chemin_figure : str
        Chemin du fichier image de sortie, c'est-à-dire là où sera stockée l'image.

    Returns
    -------
    None
    """
    pass



def calculer_debit_specifique(debits_m3s: pd.Series,
                              surface_bassin_km2: float) -> pd.Series:
    # ¨Plutôt mettre en argument le chemin du fichier Debits_station_.... avec la surface des bassins versants dedans?
    """Convertit des débits en débits spécifiques.

    Divise le débit par la surface du bassin versant pour pouvoir comparer
    des bassins de tailles différentes.

    Parameters
    ----------
    debits_m3s : pd.Series
        Débits journaliers en m3/s associés aux dates.
    surface_bassin_km2 : float
        Surface du bassin versant de la station en km2.

    Returns
    -------
    debits_specifiques_lskm2 : pd.Series
        Débits spécifiques journaliers associés aux dates.
    """
    pass


def calculer_regime_mensuel(debits_specifiques_lskm2: pd.Series) -> pd.Series:
    """Calcule le régime mensuel moyen d'une station.

    Fait la moyenne des débits spécifiques de tous les mois de janvier, février...

    Parameters
    ----------
    debits_specifiques_lskm2 : pd.Series
        Débits spécifiques journaliers en L/s/km2 associés aux dates.

    Returns
    -------
    regime_mensuel_lskm2 : pd.Series
        Débit spécifique moyen en L/s/km2 indexé au numéro de mois (janvier=1, février=2...).
    """
    pass