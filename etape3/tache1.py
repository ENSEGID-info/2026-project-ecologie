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

    #je garde que les colonnes de table_biologique qui m'intéressent et renomme
    tab_indic_stat_annee = table_biologique[["code_station","annee","valeur"]].copy()
    tab_indic_stat_annee = tab_indic_stat_annee.rename(columns={"code_station": "station_bio"})
    tab_indic_stat_annee = pd.merge(tab_indic_stat_annee, tab_asso_stat_bio_hydro[["station_bio", "station_hydro"]], on="station_bio")
    
    #je réduis indicateurs aux colonnes qui m'intéressent et renomme
    indicateurs1 = indicateurs[["station", "annee", "n_crues", "vcn10_m3s", "flux_t_an_km2"]].copy()
    indicateurs1 = indicateurs1.rename(columns={"station": "station_hydro"})
    
    #je combine les 2 tableaux créés avant joints sur le couple (station,année)
    tab_indic_stat_annee = pd.merge(tab_indic_stat_annee, indicateurs1, on=["station_hydro", "annee"], validate="many_to_one")
    
    return tab_indic_stat_annee

    

def resumer_indicateurs_par_vallee(indicateurs: pd.DataFrame) -> pd.DataFrame:
    
    """Moyenne des indicateurs par vallée

    Parameters
    ----------
    indicateurs : pd.DataFrame
        Colonnes "station", "vallee", "annee", "n_crues" (int), "pointe_max_m3s" (m3/s),
        "vcn10_m3s" (m3/s), "flux_t_an_km2" (t/an/km2).
    
    Returns
    -------
    indic_resume : pd.DataFrame
        Une ligne par vallée, mêmes unités que l'entrée.
    """
    
    #je regroupe les indicateurs par vallée (moyenne)
    indic_resume = indicateurs.groupby("vallee")[["n_crues", "vcn10_m3s", "flux_t_an_km2"]].mean()
    return indic_resume


    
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
    
    