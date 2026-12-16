#Lucile LD

import pandas as pd
import geopandas as gpd

def charger_fichiers ()->:
    pass


def associer_bio_hydro (table_biologique : pd.DataFrame,
                        station_vallee : gpd.GeoDataFrame,
                        code_station : str,
                        surface_bassin_km2 : float) -> pd.DataFrame :
    
    #je garde que les 3 colonnes de table_biologique qui m'intéressent
    tab_asso_stat_bio_hydro = table_biologique[["code_station", "nom_cours_eau", "vallee"]].copy()
    #je garde que les colonnes de  qui m'intéressent
    
    #associer les bassins
    
    
    """Extrait chaque station reliée à son cours d'eau et son bassin dont la
    taille est comparée, et rassemble dans un même tableau d'association. 

    Parameters
    ----------
    station_vallee : gpd.GeoDataFrame
        Stations biologique avec un attribut bassin.
    table_biologique : pd.DataFrame
        Table unique, une ligne par mesure, comprenant station biologique,
        date, indice, valeur, vallée et cours d'eau.
    code_station : str
        Code de la station hydrométrique.
    surface_bassin_km2 : float
        Surface du bassin versant de la station en km2.

    Returns
    -------
    tab_asso_stat_bio_hydro : pd.DataFrame
        Tableau associant chaque station biologique et la station
        hydrométrique la plus pertinente, le même cours d’eau, et la taille 
        du bassin.
    """
    pass

    
def station_annee (table_biologique : pd.DataFrame,
                   indicateurs : pd.DataFrame) -> pd.DataFrame :
    
    #je garde que les 3 colonnes de table_biologique qui m'intéressent
    tab_indic_stat_annee = table_biologique[["code_station","annee","valeur"]].copy()
    #je réduis indicateurs aux colonnes qui m'intéressent
    indicateurs1=indicateurs[["station", "annee", "n_crues", "vcn10_m3s", "flux_t_an_km2"]].copy()
    #je combine les 2 tableaux créés avant joints sur le couple (station,année)
    tab_indic_stat_annee = pd.merge(tab_indic_stat_annee, indicateurs1, left_on=["code_station","annee"], right_on=["station","annee"]
    return tab_indic_stat_annee
    
    
    #for station in tab_indic_stat_annee["station_bio"]:
        #for annee in tab_indic_stat_annee["annee"].unique():
            #tab_indic_stat_annee["crues"][(tab_indic_stat_annee["station_bio"] == station) & (tab_indic_stat_annee["annee"]) == annee] = indicateurs["crues"][(indicateurs["station_bio"] == station) & (indicateurs["annee"]) == annee]
    
    """Extrait tous les indices et indicateurs pour chaque station et par année
    pour les regrouper dans un seul tableau.

    Parameters
    ----------
    table_biologique : pd.DataFrame
        Table unique, une ligne par mesure, comprenant station biologique,
        date, indice, valeur, vallée et cours d'eau.
    indicateurs : pd.DataFrame
        Colonnes "station", "vallee", "annee", "n_crues" (int), "pointe_max_m3s" (m3/s),
        "vcn10_m3s" (m3/s), "flux_t_an_km2" (t/an/km2).

    Returns
    -------
    tab_indic_stat_annee : pd.DataFrame
        Tableau regroupant indices, indicateur crues, étiages, flux MES par
        station par année.
    """
    pass

    
def tracer_indices_indicateurs_vallee (bilan : pd.DataFrame,
                                       tab_indic_stat_annee : pd.DataFrame,
                                       station_vallee : gpd.GeoDataFrame) -> None :
    
    """Extrait les indices et indicateurs pour tracer les figures des indices
    en fonction de ces indicateurs, par vallée, puis compare les deux vallées.

    Parameters
    ----------
    bilan : pd.DataFrame
        Bilan de couverture par indice et vallée (stations et années disponibles).
    tab_indic_stat_annee : pd.DataFrame
        Tableau regroupant indices, indicateur crues, étiages, flux MES par
        station par année.
    station_vallee : gpd.GeoDataFrame
        Stations biologique avec un attribut bassin.

    Returns
    -------
    None
        Les figures sont tracées dans la console.
    """
    pass