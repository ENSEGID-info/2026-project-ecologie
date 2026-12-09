#Lucile LD

import pandas as pd
import geopandas as gpd

def charger_fichiers ()->:
    


def associer_bio_hydro (station_vallee : gpd.GeoDataFrame,
                        table_biologique : pd.DataFrame,
                        code_station : str,
                        surface_bassin_km2 : float) -> pd.DataFrame :
    
    
    
    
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
    
    tab_indic_stat_annee = table_biologique[["station_bio","annee","indice"]].copy()    
    indicateurs=indicateurs[["station_bio", "annee", "crues", "vcn10", "flux_MES"]]
    tab_indic_stat_annee = pd.merge(tab_indic_stat_annee, indicateurs, on=["station_bio","annee"])
    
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
    crues : pd.DataFrame
        Une ligne par crue, colonnes "date" (datetime, jour de la pointe),
        "annee" (int) et "debit_pointe_m3s" (float en m3/s).
    vcn10 : pd.DataFrame
        Une ligne par année, colonnes "annee" (int) et "vcn10_m3s"
        (float en m3/s).
    mes_debit : pd.DataFrame
        Colonnes "station", "date", "concentration_mgl" en mg/L et
        "debit_m3s" en m3/s.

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