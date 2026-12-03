#Louisa
def selectionner_stations_bassins(stations_geo: gpd.GeoDataFrame, chemin_bassins: str) -> gpd.GeoDataFrame:
    """Conserve les stations localisées dans les bassins d'Ossau et du Saison.

    Parameters
    ----------
    stations_geo : geopandas.GeoDataFrame
        Stations géolocalisées en EPSG:2154.
    chemin_bassins : str
        Chemin du fichier des contours des bassins versants.

    Returns
    -------
    stations_bassins : geopandas.GeoDataFrame
        Stations situées dans les bassins étudiés, en EPSG:2154.
    """
    pass

