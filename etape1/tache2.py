#Louisa
def attribuer_vallee_stations(stations: gpd.GeoDataFrame,
                               chemin_bassins: str) -> gpd.GeoDataFrame:
    """Attribue à chaque station le nom du bassin dans lequel elle se situe.

    Parameters
    ----------
    stations : geopandas.GeoDataFrame
        Stations sélectionnées dans les bassins étudiés.
    chemin_bassins : str
        Chemin des contours des bassins, contenant le nom de chaque bassin.

    Returns
    -------
    stations_vallee : geopandas.GeoDataFrame
        Stations avec un attribut vallée (Ossau_Oloron ou Saison_Mauleon).
    """
    pass





