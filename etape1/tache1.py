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
    # Séparateur lu sur la ligne d'en-tête : tabulation ou point-virgule
    with open(chemin_stations, encoding="utf-8-sig") as fichier:
        separateur = "\t" if "\t" in fichier.readline() else ";"
    stations = pd.read_csv(chemin_stations, sep=separateur, dtype=str,
                           encoding="utf-8-sig")

    stations = stations.rename(columns={
        "CdStationMesureEauxSurface": "code_station",
        "LbStationMesureEauxSurface": "nom_station",
    })

    # Codes station sur 8 caractères (zéros perdus après un passage par Excel)
    stations["code_station"] = stations["code_station"].str.zfill(8)

    # Coordonnées en nombres (la virgule décimale est acceptée)
    for colonne in ["CoordXStationMesureEauxSurface",
                    "CoordYStationMesureEauxSurface"]:
        stations[colonne] = pd.to_numeric(
            stations[colonne].str.replace(",", "."), errors="coerce")

    return stations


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
    # Séparateur lu sur la ligne d'en-tête : tabulation ou point-virgule
    with open(chemin_resultats, encoding="utf-8-sig") as fichier:
        separateur = "\t" if "\t" in fichier.readline() else ";"
    resultats = pd.read_csv(chemin_resultats, sep=separateur, dtype=str,
                            encoding="utf-8-sig")
    return resultats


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
    noms = {
        "CdStationMesureEauxSurface": "code_station",
        "DateDebutOperationPrelBio": "date",
        "CdParametreResultatBiologique": "code_indice",
        "LbLongParamtre": "indice",  # faute d'orthographe d'origine Naïades
        "LbLongParametre": "indice",
        "ResIndiceResultatBiologique": "valeur",
        "SymUniteMesure": "unite",
        "LbSupport": "support",
    }
    table = resultats.rename(columns=noms)

    # Code remarque 0 = analyse non faite : la valeur n'a pas de sens
    if "CdRqIndiceResultatBiologique" in table.columns:
        table = table[table["CdRqIndiceResultatBiologique"] != "0"]

    colonnes = ["code_station", "date", "code_indice", "indice",
                "valeur", "unite", "support"]
    table = table[[c for c in colonnes if c in table.columns]].copy()
    if "indice" not in table.columns:
        table["indice"] = table["code_indice"]

    # Codes station sur 8 caractères, comme dans la table des stations
    table["code_station"] = table["code_station"].str.zfill(8)

    # Dates au format AAAA-MM-JJ ou JJ/MM/AAAA, valeurs numériques
    dates = table["date"].str[:10]
    table["date"] = pd.to_datetime(
        dates, format="%Y-%m-%d", errors="coerce"
    ).fillna(pd.to_datetime(dates, format="%d/%m/%Y", errors="coerce"))
    table["valeur"] = pd.to_numeric(
        table["valeur"].str.replace(",", "."), errors="coerce")

    # Suppression des lignes incomplètes et des doublons
    table = table.dropna(subset=["code_station", "date",
                                 "code_indice", "valeur"])
    table = table.drop_duplicates()

    return table.sort_values(
        ["code_station", "code_indice", "date"]).reset_index(drop=True)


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
    table = stations.dropna(subset=[colonne_longitude,
                                    colonne_latitude]).copy()

    # Sécurité : des mètres ne doivent pas être lus comme des degrés
    if crs_source == "EPSG:4326" and (
            table[colonne_longitude].abs().max() > 180
            or table[colonne_latitude].abs().max() > 90):
        raise ValueError("Les coordonnées ne sont pas en degrés : "
                         "utiliser crs_source='EPSG:2154' (Lambert 93).")

    points = gpd.points_from_xy(table[colonne_longitude],
                                table[colonne_latitude])
    stations_geo = gpd.GeoDataFrame(table, geometry=points, crs=crs_source)

    return stations_geo.to_crs("EPSG:2154")


