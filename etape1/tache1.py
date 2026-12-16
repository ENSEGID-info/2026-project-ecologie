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
    # 1. Ouvrir le fichier et lire la première ligne (les titres des colonnes)
    fichier = open(chemin_stations, encoding="utf-8-sig")
    premiere_ligne = fichier.readline()
    fichier.close()

    # 2. Trouver ce qui sépare les colonnes : tabulation ou point-virgule
    if "\t" in premiere_ligne:
        separateur = "\t"
    else:
        separateur = ";"

    # 3. Lire le fichier, en gardant tout en texte (pour ne pas perdre les zéros)
    stations = pd.read_csv(chemin_stations, sep=separateur, dtype=str,
                           encoding="utf-8-sig")

    # 4. Renommer les colonnes avec des noms plus courts
    stations = stations.rename(columns={
        "CdStationMesureEauxSurface": "code_station",
        "LbStationMesureEauxSurface": "nom_station",
    })

    # 5. Un code station a 8 caractères : on rajoute les zéros devant si besoin
    stations["code_station"] = stations["code_station"].str.zfill(8)

    # 6. Transformer les coordonnées X en nombres
    x = stations["CoordXStationMesureEauxSurface"]
    x = x.str.replace(",", ".")  # virgule -> point
    stations["CoordXStationMesureEauxSurface"] = pd.to_numeric(x, errors="coerce")

    # 7. Même chose pour les coordonnées Y
    y = stations["CoordYStationMesureEauxSurface"]
    y = y.str.replace(",", ".")
    stations["CoordYStationMesureEauxSurface"] = pd.to_numeric(y, errors="coerce")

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
    # 1. Ouvrir le fichier et lire la première ligne (les titres des colonnes)
    fichier = open(chemin_resultats, encoding="utf-8-sig")
    premiere_ligne = fichier.readline()
    fichier.close()

    # 2. Trouver ce qui sépare les colonnes : tabulation ou point-virgule
    if "\t" in premiere_ligne:
        separateur = "\t"
    else:
        separateur = ";"

    # 3. Lire le fichier, en gardant tout en texte (pour ne pas perdre les zéros)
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
    # 1. Renommer les colonnes avec des noms plus courts
    table = resultats.rename(columns={
        "CdStationMesureEauxSurface": "code_station",
        "DateDebutOperationPrelBio": "date",
        "CdParametreResultatBiologique": "code_indice",
        "LbLongParamtre": "indice",  # faute d'orthographe d'origine Naïades
        "LbLongParametre": "indice",
        "ResIndiceResultatBiologique": "valeur",
        "SymUniteMesure": "unite",
        "LbSupport": "support",
    })

    # 2. Enlever les analyses non faites (code remarque égal à 0)
    if "CdRqIndiceResultatBiologique" in table.columns:
        table = table[table["CdRqIndiceResultatBiologique"] != "0"]

    # 3. Garder seulement les colonnes utiles (si elles existent)
    colonnes_gardees = []
    for colonne in ["code_station", "date", "code_indice", "indice",
                    "valeur", "unite", "support"]:
        if colonne in table.columns:
            colonnes_gardees.append(colonne)
    table = table[colonnes_gardees].copy()

    # S'il n'y a pas le nom de l'indice, on met son code à la place
    if "indice" not in table.columns:
        table["indice"] = table["code_indice"]

    # 4. Codes station sur 8 caractères
    table["code_station"] = table["code_station"].str.zfill(8)

    # 5. Transformer le texte en dates (deux écritures possibles)
    texte = table["date"].str[:10]  # les 10 premiers caractères
    dates_1 = pd.to_datetime(texte, format="%Y-%m-%d", errors="coerce")  # 2022-07-12
    dates_2 = pd.to_datetime(texte, format="%d/%m/%Y", errors="coerce")  # 12/07/2022
    table["date"] = dates_1.fillna(dates_2)

    # 6. Transformer les valeurs en nombres
    valeurs = table["valeur"].str.replace(",", ".")
    table["valeur"] = pd.to_numeric(valeurs, errors="coerce")

    # 7. Enlever les lignes incomplètes et les lignes en double
    table = table.dropna(subset=["code_station", "date", "code_indice", "valeur"])
    table = table.drop_duplicates()

    # 8. Trier et renuméroter les lignes
    table = table.sort_values(["code_station", "code_indice", "date"])
    table = table.reset_index(drop=True)

    return table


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
    # 1. Enlever les stations qui n'ont pas de coordonnées
    table = stations.dropna(subset=[colonne_longitude, colonne_latitude]).copy()

    # 2. Vérifier qu'on ne prend pas des mètres pour des degrés
    if crs_source == "EPSG:4326":
        x_max = table[colonne_longitude].abs().max()
        y_max = table[colonne_latitude].abs().max()
        if x_max > 180 or y_max > 90:
            raise ValueError("Les coordonnées ne sont pas en degrés : "
                             "utiliser crs_source='EPSG:2154' (Lambert 93).")

    # 3. Créer un point pour chaque station
    points = gpd.points_from_xy(table[colonne_longitude], table[colonne_latitude])
    stations_geo = gpd.GeoDataFrame(table, geometry=points, crs=crs_source)

    # 4. Convertir en Lambert 93
    stations_geo = stations_geo.to_crs("EPSG:2154")

    return stations_geo


# Essai des fonctions : ne s'exécute que si ce fichier est lancé directement
if __name__ == "__main__":
    stations = charger_stations_naiades("stations.csv")
    print("--- Stations ---")
    print(stations.to_string())

    resultats = charger_resultats_biologiques("resultats.csv")
    print("\n--- Résultats bruts ---")
    print(resultats.to_string())

    propres = nettoyer_resultats_biologiques(resultats)
    print("\n--- Résultats nettoyés ---")
    print(propres.to_string())

    # Les fichiers de test sont en Lambert 93 (mètres)
    stations_geo = geolocaliser_stations(
        stations,
        "CoordXStationMesureEauxSurface",
        "CoordYStationMesureEauxSurface",
        crs_source="EPSG:2154",
    )
    print("\n--- Stations géolocalisées ---")
    print(stations_geo[["code_station", "nom_station", "geometry"]].to_string())
