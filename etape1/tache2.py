#Louisa
import geopandas as gpd
import pandas as pd

CRS_LAMBERT93 = "EPSG:2154"

# --- Noms de colonnes supposés (à adapter à tes données) ---
COL_NOM_BASSIN = "nom_bassin"        # colonne du nom dans le fichier des bassins
COL_STATION = "code_station"         # identifiant de station
COL_DATE = "date"                    # date de prélèvement
COL_INDICE = "indice"                # nom de l'indice biologique
COL_VALEUR = "valeur"                # valeur de l'indice
COL_VALLEE = "vallee"                # attribut créé par la fonction 2
COL_COURS_EAU = "cours_eau"          # nom du cours d'eau (BD TOPAGE)

BASSINS_ATTENDUS = ("Ossau_Oloron", "Saison_Mauleon")


def _lire_bassins(chemin_bassins: str) -> gpd.GeoDataFrame:
    """Lit les bassins et les reprojette en EPSG:2154."""
    bassins = gpd.read_file(chemin_bassins)
    if bassins.crs is None:
        raise ValueError("Le fichier des bassins n'a pas de CRS défini.")
    return bassins.to_crs(CRS_LAMBERT93)


def selectionner_stations_bassins(stations_geo: gpd.GeoDataFrame,
                                  chemin_bassins: str) -> gpd.GeoDataFrame:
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
    bassins = _lire_bassins(chemin_bassins)
    stations = stations_geo.to_crs(CRS_LAMBERT93)

    # Union des bassins pour éviter les doublons si un point est à la limite
    # de deux polygones ; "intersects" inclut les stations sur la bordure.
    contour = bassins.geometry.union_all()
    masque = stations.geometry.intersects(contour)

    return stations.loc[masque].copy()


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
    bassins = _lire_bassins(chemin_bassins)
    if COL_NOM_BASSIN not in bassins.columns:
        raise KeyError(f"Colonne '{COL_NOM_BASSIN}' absente du fichier des bassins.")

    stations = stations.to_crs(CRS_LAMBERT93)
    bassins = bassins[[COL_NOM_BASSIN, "geometry"]].rename(
        columns={COL_NOM_BASSIN: COL_VALLEE}
    )

    jointure = gpd.sjoin(stations, bassins, how="left", predicate="intersects")

    # Une station sur la limite de deux bassins peut être dupliquée :
    # on garde la première correspondance.
    jointure = jointure[~jointure.index.duplicated(keep="first")]
    jointure = jointure.drop(columns="index_right")

    # Avertissement si des noms inattendus apparaissent
    inconnus = set(jointure[COL_VALLEE].dropna().unique()) - set(BASSINS_ATTENDUS)
    if inconnus:
        print(f"Attention : noms de bassins inattendus : {inconnus}")

    return jointure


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
    troncons = gpd.read_file(chemin_bdtopage)
    if troncons.crs is None:
        raise ValueError("Le réseau BD TOPAGE n'a pas de CRS défini.")
    troncons = troncons.to_crs(CRS_LAMBERT93)
    stations = stations.to_crs(CRS_LAMBERT93)

    # Préfixe pour éviter les collisions de noms de colonnes
    troncons = troncons.add_prefix("troncon_").set_geometry("troncon_geometry")

    jointure = gpd.sjoin_nearest(
        stations,
        troncons,
        how="left",
        distance_col="distance_troncon_m",
    )

    # En cas d'ex æquo, on garde un seul tronçon par station
    jointure = jointure[~jointure.index.duplicated(keep="first")]
    jointure = jointure.drop(columns="index_right")

    return jointure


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
    # Une seule ligne par station côté référentiel, sinon la jointure
    # dupliquerait des mesures.
    infos = pd.DataFrame(stations_reseau.drop(columns="geometry"))
    infos = infos.drop_duplicates(subset=COL_STATION)

    # "inner" : on ne garde que les mesures des stations des bassins étudiés
    table = resultats.merge(infos, on=COL_STATION, how="inner",
                            validate="many_to_one")

    colonnes = [COL_STATION, COL_DATE, COL_INDICE, COL_VALEUR,
                COL_VALLEE, COL_COURS_EAU]
    manquantes = [c for c in colonnes if c not in table.columns]
    if manquantes:
        raise KeyError(f"Colonnes manquantes dans la table assemblée : {manquantes}")

    return table[colonnes].reset_index(drop=True)


def calculer_bilan_couverture(table_biologique: pd.DataFrame) -> pd.DataFrame:
    """Calcule le nombre de stations et d'années de mesure par indice et vallée.

    Parameters
    ----------
    table_biologique : pandas.DataFrame
        Table unique des mesures biologiques, avec date, station, indice et vallée.

    Returns
    -------
    bilan : pandas.DataFrame
        Bilan de couverture par indice et vallée (stations et années disponibles).
    """
    table = table_biologique.copy()
    table["annee"] = pd.to_datetime(table[COL_DATE]).dt.year

    bilan = (
        table.groupby([COL_INDICE, COL_VALLEE])
        .agg(
            nb_stations=(COL_STATION, "nunique"),
            nb_annees=("annee", "nunique"),
            annee_min=("annee", "min"),
            annee_max=("annee", "max"),
            nb_mesures=(COL_VALEUR, "count"),
        )
        .reset_index()
        .sort_values([COL_INDICE, COL_VALLEE])
        .reset_index(drop=True)
    )
    return bilan
 