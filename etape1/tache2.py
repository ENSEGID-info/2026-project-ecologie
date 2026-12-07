#Louisa
def rattacher_stations_reseau(stations: gpd.GeoDataFrame,
                              chemin_bdtopage: str) -> gpd.GeoDataFrame:
    """Associe chaque station au tronçon hydrographique BD TOPAGE le plus proche.

    Parameters
    ----------
    stations : geopandas.GeoDataFrame
        Stations biologiques en points (EPSG:2154).
    chemin_bdtopage : str
        Chemin du réseau de tronçons BD TOPAGE (EPSG:2154).

    Returns
    -------
    stations_reseau : geopandas.GeoDataFrame
        Stations avec les attributs du tronçon hydrographique associé.
    """
    pass





