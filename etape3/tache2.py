# Mathilde

import pandas as pd
import geopandas as gpd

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
                   crues : pd.DataFrame,
                   vcn10 : pd.DataFrame,
                   mes_debit : pd.DataFrame) -> pd.DataFrame :
    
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


def tracer_reseau (ouvrages_reseau : gpd.GeoDataFrame,
                   reseau_decoupe : gpd.GeoDataFrame,
                   IPR : pd.DataFrame) -> None :
    """Trace le graphe du réseau avec les ouvrages

    Parameters
    ----------
    ouvrages_reseau : gpd.GeoDataFrame
        Ouvrages associés aux tronçons du réseau, avec identifiant de tronçon.
    reseau_decoupe : gpd.GeoDataFrame
        Tronçons découpés, chaque segment indiquant l'ouvrage qui le borne à l'aval.
    IPR : pd.DataFrame
        Indice poissons rivière associé aux stations du réseau

    Returns
    -------
    None
        Le graphe est tracé.
        
    """
    pass


def comparer_poisson_station (IPR : pd.DataFrame,
                              stations_reseau : gpd.GeoDataFrame) -> pd.DataFrame :
    
    """Extrait IPR associé à une station puis compare valeur en fonction de la 
    position dans le réseau fragmenté.

    Parameters
    ----------
    IPR : pd.DataFrame
        Indice poissons rivière associé aux stations du réseau
    stations_reseau : gpd.GeoDataFrame
        Stations avec les attributs du tronçon hydrographique associé.

    Returns
    -------
    comparaison_IPR_station : pd.DataFrame
        Tableau comparant l'IPR de chaque station à sa position dans le réseau.
        
    """
    pass