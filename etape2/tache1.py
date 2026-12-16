# Gabriela
import math
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.dates as mdates


def charger_debits_station(chemin_fichier) -> pd.Series:
    """Charge la chronique de débits journaliers d'une station.

    Lit le fichier Excel, garde la station demandée et supprime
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
    Q_sans_traitement = pd.read_csv(chemin_fichier, sep= ";", usecols=["Debit (m3/s)", "Date"])
   
    colonne_debit = "Debit (m3/s)"
   
        # On enlève les valeurs négatives:
    Q=Q_sans_traitement[Q_sans_traitement[colonne_debit] > 0]
   
    debits_m3s = pd.Series(Q[colonne_debit].values, index=Q["Date"])
  
    return debits_m3s
       


def calculer_periode_couverture(debits_m3s) -> dict:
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
    
    
    mesures = debits_m3s.dropna()
    
    # Dates de mesure (sans heure, sans doublon)
    dates_mesurees = pd.DatetimeIndex(mesures.index).normalize().unique()
    
    debut = dates_mesurees.min()
    fin = dates_mesurees.max()

    # Nombre de jours calendaires entre le début et la fin (inclus)
    n_jours_total = (fin - debut).days + 1

    # Jours sans mesure = jours de la période - jours avec mesure
    n_jours_sans_mesure = n_jours_total - len(dates_mesurees)
    part_manquante = n_jours_sans_mesure / n_jours_total
    
   
    return {
        "debut": debut,
        "fin": fin,
        "n_jours_sans_mesure": int(n_jours_sans_mesure),
        "part_manquante": float(part_manquante),
        }



def tracer_chronique_debits(debits_m3s, chemin_figure, code_station) -> None:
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
    
    ########fig, ax = plt.subplots(figsize=(12, 5))

    # Les NaN créent des "trous" dans la courbe : les jours sans mesure ne sont donc pas reliés
    #######ax.plot(debits_m3s.index, debits_m3s.values, linewidth=0.8)

    ######ax.set_title(f"Chronique des débits journaliers - Station {code_station}")
    #####ax.set_xlabel("Date")
    ####ax.set_ylabel("Débit (m³/s)")
    ###ax.grid(True, alpha=0.3)
    
    ##ax.xaxis.set_major_locator(mdates.MonthLocator(interval=3))
    #ax.xaxis.set_major_formatter(mdates.DateFormatter("%m/%Y"))
    

    #fig.autofmt_xdate()  # incline les dates pour les rendre lisibles
    ##fig.tight_layout()

    #fig.savefig(chemin_figure, dpi=150)
    
    
    intervalle_mois = 6
    
    debits = debits_m3s.copy()
    debits.index = pd.to_datetime(debits.index, utc=True).tz_localize(None)
    debits = debits.sort_index()

    fig, ax = plt.subplots(figsize=(14, 5))
    ax.plot(debits.index, debits.values, linewidth=0.6)

    ax.set_title(f"Chronique des débits journaliers - Station {code_station}")
    ax.set_xlabel("Date (MM/AAAA)")
    ax.set_ylabel("Débit (m³/s)")
    ax.grid(True, alpha=0.3)

    # Graduations au 1er janvier et 1er juillet (si intervalle = 6), format MM/AAAA
    ax.xaxis.set_major_locator(mdates.MonthLocator(interval=intervalle_mois))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%m/%Y"))
    ax.xaxis.set_minor_locator(mdates.MonthLocator())  # petits traits mensuels

    for label in ax.get_xticklabels():
        label.set_rotation(45)
        label.set_ha("right")

    fig.tight_layout()
    fig.savefig(chemin_figure, dpi=150)
    plt.show()
    plt.close(fig)

    return
    




def calculer_debit_specifique(debits_m3s, surface_bassin_km2) -> pd.Series:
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
    
    
    # 1 m3/s = 1000 L/s, donc : (m3/s * 1000) / km2 = L/s/km2
    debits_specifiques_lskm2 = pd.Series(
    data=debits_m3s.values * 1000 / surface_bassin_km2,
    index=debits_m3s.index,
    name="debit_specifique_lskm2",)

    return debits_specifiques_lskm2
    
    
    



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
    
    mois = debits_specifiques_lskm2.index.month
    regime_mensuel_lskm2 = debits_specifiques_lskm2.groupby(mois).mean()
    regime_mensuel_lskm2.index.name = "mois"
    
    

    return regime_mensuel_lskm2.rename("regime_mensuel_lskm2")
    
    



debits_m3s = charger_debits_station("H:\\TD_info\\donnees\\Fichiers_Excel\\Debits\\Debits_station_6142920.csv")
debits_m3s = charger_debits_station("H:\\TD_info\\donnees\\Fichiers_Excel\\Debits\\Debits_station_6142920.csv")
debits_m3s.index = pd.to_datetime(debits_m3s.index)







calculer_periode_couverture(debits_m3s)
tracer_chronique_debits(debits_m3s, "H:\\TD_info\\donnees\\Figures\\Figures_variations_debits_temps{code_station}", "6142920")
debits_specifiques_lskm2 = calculer_debit_specifique(debits_m3s, 418)

regime_mensuel_lskm2 = calculer_regime_mensuel(debits_specifiques_lskm2)


print(regime_mensuel_lskm2)




