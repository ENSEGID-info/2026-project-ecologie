#Tom


#fonction1 tom
def tracer_evolution_indices(table_biologique: pd.DataFrame,
                              chemin_dossier_figures: str) -> None:
    """Trace l'évolution temporelle des indices biologiques pour les deux vallées.

    Parameters
    ----------
    table_biologique : pandas.DataFrame
        Table unique des mesures biologiques avec dates, indices, valeurs et vallée.
    chemin_dossier_figures : str
        Dossier de destination des figures (PNG).

    Returns
    -------
    None
        Les figures sont enregistrées dans le dossier indiqué.
    """
    pass



def charger_ouvrages_roe(chemin_roe: str,
                          chemin_bassins: str) -> gpd.GeoDataFrame:
    """Charge les ouvrages ROE et conserve ceux présents dans les bassins étudiés.

    Parameters
    ----------
    chemin_roe : str
        Chemin du fichier géographique des obstacles à l'écoulement (ROE).
    chemin_bassins : str
        Chemin du fichier des contours des bassins versants.

    Returns
    -------
    ouvrages : geopandas.GeoDataFrame
        Ouvrages ROE sélectionnés dans les bassins, en EPSG:2154.
    """
    pass