#Charlotte

import pandas as pd
import geopandas as gpd


def charger_stations_naiades(chemin_stations: str) -> pd.DataFrame:
    """Charge le fichier de localisation des stations Naïades.

    Parameters
    ----------
    chemin_stations : str
        Chemin du fichier CSV des stations Naïades.

    Returns
    -------
    stations : pandas.DataFrame
        Table des stations avec identifiant, coordonnées et attributs disponibles.
    """
    pass


def charger_resultats_biologiques(chemin_resultats: str) -> pd.DataFrame:
    """Charge les résultats hydrobiologiques Naïades (indices biologiques).

    Parameters
    ----------
    chemin_resultats : str
        Chemin du fichier CSV des résultats biologiques Naïades.

    Returns
    -------
    resultats : pandas.DataFrame
        Résultats bruts des mesures biologiques.
    """
    pass


def nettoyer_resultats_biologiques(resultats: pd.DataFrame) -> pd.DataFrame:
    """Nettoie et harmonise les résultats biologiques, notamment les dates et valeurs.

    Parameters
    ----------
    resultats : pandas.DataFrame
        Résultats biologiques bruts chargés depuis Naïades.

    Returns
    -------
    resultats_nettoyes : pandas.DataFrame
        Table nettoyée avec les champs utiles à la synthèse.
    """
    pass


def geolocaliser_stations(stations: pd.DataFrame,
                          colonne_longitude: str,
                          colonne_latitude: str,
                          crs_source: str = "EPSG:4326") -> gpd.GeoDataFrame:
    """Convertit les coordonnées des stations en points et en Lambert 93.

    Parameters
    ----------
    stations : pandas.DataFrame
        Table des stations contenant leurs coordonnées.
    colonne_longitude : str
        Nom du champ longitude (degrés décimaux).
    colonne_latitude : str
        Nom du champ latitude (degrés décimaux).
    crs_source : str
        CRS des coordonnées d'entrée (par défaut EPSG:4326).

    Returns
    -------
    stations_geo : geopandas.GeoDataFrame
        Stations sous forme de points, reprojetées en EPSG:2154.
    """
    pass