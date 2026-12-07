#Louisa
def assembler_table_biologique(resultats: pd.DataFrame,
                               stations_reseau: gpd.GeoDataFrame) -> pd.DataFrame:
    """Associe les mesures biologiques aux informations de station, vallée et cours d'eau.

    Parameters
    ----------
    resultats : pandas.DataFrame
        Résultats biologiques nettoyés, avec identifiant de station et date.
    stations_reseau : geopandas.GeoDataFrame
        Stations géolocalisées, vallée attribuée et cours d'eau rattaché.

    Returns
    -------
    table_biologique : pandas.DataFrame
        Table unique, une ligne par mesure, comprenant station, date, indice,
        valeur, vallée et cours d'eau.
    """
    pass





