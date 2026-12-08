#Louisa
""Projet Écologie - SG1 : version simple et commentée.

Bibliothèques utilisées :
- pandas    : tableaux de données (DataFrame)
- geopandas : pandas + une colonne "geometry" (points, lignes, polygones)
"""
import geopandas as gpd
import pandas as pd

# Colonne qui identifie une station (à adapter à vos fichiers)"""
COL_STATION = "code_station"


# ---------------------------------------------------------------------------
# Fonction 1 : garder les stations qui sont dans les bassins
# ---------------------------------------------------------------------------
def selectionner_stations_bassins(stations_geo, chemin_bassins):
#Conserve les stations localisées dans les bassins d'Ossau et du Saison.
    # 1) On lit le fichier des contours (shapefile ou GeoPackage)
    bassins = gpd.read_file(chemin_bassins)

    # 2) On s'assure que les contours sont en Lambert 93, comme les stations.
    #    Pour comparer deux couches, elles doivent avoir le même CRS.
    bassins = bassins.to_crs("EPSG:2154")

    # 3) Jointure spatiale : on garde les stations situées DANS un bassin.
    #    how="inner" -> on ne garde que les stations qui ont un bassin
    #    predicate="within" -> le point doit être à l'intérieur du polygone
    #    On ne prend que la géométrie des bassins pour ne pas ajouter de colonnes.
    stations_bassins = gpd.sjoin(stations_geo, bassins[["geometry"]],
                                 how="inner", predicate="within")

    # 4) sjoin ajoute une colonne technique "index_right" : on l'enlève
    stations_bassins = stations_bassins.drop(columns="index_right")

    return stations_bassins


# ---------------------------------------------------------------------------
# Fonction 2 : dire dans quelle vallée est chaque station
# ---------------------------------------------------------------------------
def attribuer_vallee_stations(stations, chemin_bassins):
    """Attribue à chaque station le nom du bassin dans lequel elle se situe."""
    bassins = gpd.read_file(chemin_bassins).to_crs("EPSG:2154")

    # Petite fonction qui transforme le nom du contour en nom de vallée.
    # On suppose que le fichier a une colonne "nom" (à adapter sinon).
    def nom_vallee(nom):
        nom = nom.lower()              # tout en minuscules pour comparer
        if "ossau" in nom:
            return "Ossau_Oloron"
        elif "saison" in nom:
            return "Saison_Mauleon"
        else:
            return "Inconnu"

    # .apply() applique la fonction à chaque ligne de la colonne "nom"
    bassins["vallee"] = bassins["nom"].apply(nom_vallee)

    # Jointure spatiale : cette fois how="left" garde toutes les stations
    # (une station hors bassin aurait simplement une vallée vide)
    stations_vallee = gpd.sjoin(stations, bassins[["vallee", "geometry"]],
                                how="left", predicate="within")
    stations_vallee = stations_vallee.drop(columns="index_right")

    return stations_vallee


# ---------------------------------------------------------------------------
# Fonction 3 : trouver le tronçon de rivière le plus proche de chaque station
# ---------------------------------------------------------------------------
def rattacher_stations_reseau(stations, chemin_bdtopage):
    """Associe chaque station au tronçon hydrographique BD TOPAGE le plus proche."""
    troncons = gpd.read_file(chemin_bdtopage)

    # sjoin_nearest : pour chaque point, cherche la ligne la plus proche.
    # distance_col crée une colonne avec la distance (en mètres, car le
    # Lambert 93 est en mètres).
    stations_reseau = gpd.sjoin_nearest(stations, troncons, how="left",
                                        distance_col="distance_troncon_m")
    stations_reseau = stations_reseau.drop(columns="index_right")

    # Si une station est à égale distance de 2 tronçons, elle apparaît 2 fois.
    # On garde la première ligne de chaque station.
    stations_reseau = stations_reseau[~stations_reseau.index.duplicated(keep="first")]

    return stations_reseau


# ---------------------------------------------------------------------------
# Fonction 4 : rassembler mesures + infos de station dans une seule table
# ---------------------------------------------------------------------------
def assembler_table_biologique(resultats, stations_reseau):
    """Associe les mesures biologiques aux informations de station, vallée et cours d'eau."""
    # On enlève la géométrie : on veut un simple tableau pandas
    infos_stations = pd.DataFrame(stations_reseau.drop(columns="geometry"))

    # merge = jointure de deux tableaux sur une colonne commune (comme un RECHERCHEV).
    # how="inner" : on garde uniquement les mesures dont la station est dans les bassins.
    table_biologique = resultats.merge(infos_stations, on=COL_STATION, how="inner")

    return table_biologique


# ---------------------------------------------------------------------------
# Fonction 5 : bilan du nombre de stations et d'années par indice et vallée
# ---------------------------------------------------------------------------
def calculer_bilan_couverture(table_biologique):
    """Calcule le nombre de stations et d'années de mesure par indice et vallée."""
    table = table_biologique.copy()    # copie pour ne pas modifier l'original

    # On convertit la colonne date en vraie date, puis on extrait l'année
    table["annee"] = pd.to_datetime(table["date"]).dt.year

    # groupby : on regroupe les lignes par (indice, vallée)
    # nunique : compte les valeurs différentes (stations distinctes, années distinctes)
    bilan = table.groupby(["indice", "vallee"]).agg(
        n_stations=(COL_STATION, "nunique"),
        n_annees=("annee", "nunique"),
    ).reset_index()    # remet indice et vallée en colonnes normales

    return bilan


# ---------------------------------------------------------------------------
# Test avec des données inventées : python ecologie_sg1_simple.py
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    from shapely.geometry import Point, LineString, box

    # Deux bassins carrés (coordonnées inventées, en mètres)
    bassins = gpd.GeoDataFrame(
        {"nom": ["Gave d'Ossau", "Saison"]},
        geometry=[box(0, 0, 1000, 1000), box(1000, 0, 2000, 1000)],
        crs="EPSG:2154")
    bassins.to_file("bassins_test.gpkg", driver="GPKG")

    # Deux rivières, une par bassin
    reseau = gpd.GeoDataFrame(
        {"id_troncon": ["T1", "T2"]},
        geometry=[LineString([(0, 500), (1000, 500)]),
                  LineString([(1000, 500), (2000, 500)])],
        crs="EPSG:2154")
    reseau.to_file("reseau_test.gpkg", driver="GPKG")

    # Trois stations : S3 est hors des bassins
    stations = gpd.GeoDataFrame(
        {COL_STATION: ["S1", "S2", "S3"]},
        geometry=[Point(500, 510), Point(1500, 480), Point(5000, 5000)],
        crs="EPSG:2154")

    s = selectionner_stations_bassins(stations, "bassins_test.gpkg")
    print("Stations gardées :", list(s[COL_STATION]))          # S1, S2

    s = attribuer_vallee_stations(s, "bassins_test.gpkg")
    s = rattacher_stations_reseau(s, "reseau_test.gpkg")
    print(s[[COL_STATION, "vallee", "id_troncon", "distance_troncon_m"]])

    resultats = pd.DataFrame({
        COL_STATION: ["S1", "S1", "S2", "S3"],
        "date": ["2015-06-01", "2016-06-01", "2016-07-01", "2016-07-01"],
        "indice": ["I2M2"] * 4,
        "valeur": [0.5, 0.6, 0.7, 0.8]})

    table = assembler_table_biologique(resultats, s)
    print(table)                                   # S3 a disparu
    print(calculer_bilan_couverture(table))