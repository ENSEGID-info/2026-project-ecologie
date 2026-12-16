#Louisa
#Projet Écologie - SG1 : version simple et commentée.

#Bibliothèques utilisées :
#- pandas    : tableaux de données (DataFrame)
#- geopandas : pandas + une colonne "geometry" (points, lignes, polygones)

# import geopandas as gpd
# import pandas as pd

# # Colonne qui identifie une station (à adapter à vos fichiers)
# COL_STATION = "code_station"


# # ---------------------------------------------------------------------------
# # Fonction 1 : garder les stations qui sont dans les bassins
# # ---------------------------------------------------------------------------
# def selectionner_stations_bassins(stations_geo, chemin_bassins):
#     """Conserve les stations localisées dans les bassins d'Ossau et du Saison.

#     Parameters
#     ----------
#     stations_geo : geopandas.GeoDataFrame
#         Stations géolocalisées en EPSG:2154.
#     chemin_bassins : str
#         Chemin du fichier des contours des bassins versants.

#     Returns
#     -------
#     stations_bassins : geopandas.GeoDataFrame
#         Stations situées dans les bassins étudiés, en EPSG:2154.
#     """
# #Conserve les stations localisées dans les bassins d'Ossau et du Saison.
#     # 1) On lit le fichier des contours (shapefile ou GeoPackage)
#     bassins = gpd.read_file(chemin_bassins)

#     # 2) On s'assure que les contours sont en Lambert 93, comme les stations.
#     #    Pour comparer deux couches, elles doivent avoir le même CRS.
#     bassins = bassins.to_crs("EPSG:2154")

#     # 3) Jointure spatiale : on garde les stations situées DANS un bassin.
#     #    how="inner" -> on ne garde que les stations qui ont un bassin
#     #    predicate="within" -> le point doit être à l'intérieur du polygone
#     #    On ne prend que la géométrie des bassins pour ne pas ajouter de colonnes.
#     stations_bassins = gpd.sjoin(stations_geo, bassins[["geometry"]],
#                                  how="inner", predicate="within")

#     # 4) sjoin ajoute une colonne technique "index_right" : on l'enlève
#     stations_bassins = stations_bassins.drop(columns="index_right")

#     return stations_bassins


# # ---------------------------------------------------------------------------
# # Fonction 2 : dire dans quelle vallée est chaque station
# # ---------------------------------------------------------------------------
# def attribuer_vallee_stations(stations, chemin_bassins):
#     """
#     Parameters
#     ----------
#     stations : geopandas.GeoDataFrame
#         Stations sélectionnées dans les bassins étudiés.
#     chemin_bassins : str
#         Chemin des contours des bassins, contenant le nom de chaque bassin.

#     Returns
#     -------
#     stations_vallee : geopandas.GeoDataFrame
#         Stations avec un attribut vallée (Ossau_Oloron ou Saison_Mauleon).
#     """
#     """Attribue à chaque station le nom du bassin dans lequel elle se situe."""
#     bassins = gpd.read_file(chemin_bassins).to_crs("EPSG:2154")

#     # Petite fonction qui transforme le nom du contour en nom de vallée.
#     # On suppose que le fichier a une colonne "nom" (à adapter sinon).
#     def nom_vallee(nom):
#         nom = nom.lower()              # tout en minuscules pour comparer
#         if "ossau" in nom:
#             return "Ossau_Oloron"
#         elif "saison" in nom:
#             return "Saison_Mauleon"
#         else:
#             return "Inconnu"

#     # .apply() applique la fonction à chaque ligne de la colonne "nom"
#     bassins["vallee"] = bassins["nom"].apply(nom_vallee)

#     # Jointure spatiale : cette fois how="left" garde toutes les stations
#     # (une station hors bassin aurait simplement une vallée vide)
#     stations_vallee = gpd.sjoin(stations, bassins[["vallee", "geometry"]],
#                                 how="left", predicate="within")
#     stations_vallee = stations_vallee.drop(columns="index_right")

#     return stations_vallee


# # ---------------------------------------------------------------------------
# # Fonction 3 : trouver le tronçon de rivière le plus proche de chaque station
# # ---------------------------------------------------------------------------
# def rattacher_stations_reseau(stations, chemin_bdtopage):
#     """Associe chaque station au tronçon hydrographique BD TOPAGE le plus proche.
#     Parameters
#    ----------
#    stations : geopandas.GeoDataFrame
#        Stations biologiques en points (EPSG:2154).
#    chemin_bdtopage : str
#        Chemin du réseau de tronçons BD TOPAGE (EPSG:2154).

#    Returns
#    -------
#    stations_reseau : geopandas.GeoDataFrame
#        Stations avec les attributs du tronçon hydrographique associé.
#    """
   
#     troncons = gpd.read_file(chemin_bdtopage)

#     # sjoin_nearest : pour chaque point, cherche la ligne la plus proche.
#     # distance_col crée une colonne avec la distance (en mètres, car le
#     # Lambert 93 est en mètres).
#     stations_reseau = gpd.sjoin_nearest(stations, troncons, how="left",
#                                         distance_col="distance_troncon_m")
#     stations_reseau = stations_reseau.drop(columns="index_right")

#     # Si une station est à égale distance de 2 tronçons, elle apparaît 2 fois.
#     # On garde la première ligne de chaque station.
#     stations_reseau = stations_reseau[~stations_reseau.index.duplicated(keep="first")]

#     return stations_reseau


# # ---------------------------------------------------------------------------
# # Fonction 4 : rassembler mesures + infos de station dans une seule table
# # ---------------------------------------------------------------------------
# def assembler_table_biologique(resultats, stations_reseau):
#     """Associe les mesures biologiques aux informations de station, vallée et cours d'eau.
#     Parameters
#    ----------
#    resultats : pandas.DataFrame
#        Résultats biologiques nettoyés, avec identifiant de station et date.
#    stations_reseau : geopandas.GeoDataFrame
#        Stations géolocalisées, vallée attribuée et cours d'eau rattaché.

#    Returns
#    -------
#    table_biologique : pandas.DataFrame
#        Table unique, une ligne par mesure, comprenant station, date, indice,
#        valeur, vallée et cours d'eau.
#    """
#     # On enlève la géométrie : on veut un simple tableau pandas
#     infos_stations = pd.DataFrame(stations_reseau.drop(columns="geometry"))

#     # merge = jointure de deux tableaux sur une colonne commune (comme un RECHERCHEV).
#     # how="inner" : on garde uniquement les mesures dont la station est dans les bassins.
#     table_biologique = resultats.merge(infos_stations, on=COL_STATION, how="inner")

#     return table_biologique


# # ---------------------------------------------------------------------------
# # Fonction 5 : bilan du nombre de stations et d'années par indice et vallée
# # ---------------------------------------------------------------------------
# def calculer_bilan_couverture(table_biologique):
#     """Calcule le nombre de stations et d'années de mesure par indice et vallée.
#     Parameters
#     ----------
#     table_biologique : pandas.DataFrame
#         Table unique des mesures biologiques, avec date, station, indice et vallée.

#     Returns
#     -------
#     bilan : pandas.DataFrame
#         Bilan de couverture par indice et vallée (stations et années disponibles).
#     """
#     table = table_biologique.copy()    # copie pour ne pas modifier l'original

#     # On convertit la colonne date en vraie date, puis on extrait l'année
#     table["annee"] = pd.to_datetime(table["date"]).dt.year

#     # groupby : on regroupe les lignes par (indice, vallée)
#     # nunique : compte les valeurs différentes (stations distinctes, années distinctes)
#     bilan = table.groupby(["indice", "vallee"]).agg(
#         n_stations=(COL_STATION, "nunique"),
#         n_annees=("annee", "nunique"),
#     ).reset_index()    # remet indice et vallée en colonnes normales

#     return bilan






# #creation du fichier test
# def fichier_test():
#     #Fichier test synthétique du SG1 Écologie pour le SG2 (rendu 3).

#     Fabrication à la main une petite table biologique fictive qui respecte le contrat :
#         - CSV, séparateur ";", décimale ".", UTF-8, avec en-tête
#         - dates AAAA-MM-JJ, valeur manquante = cellule vide
#         - coordonnées en Lambert 93 (EPSG:2154), en mètres
#     """
#     # 1) Les 3 stations inventées
#     #    code : (vallée, id du tronçon, cours d'eau, distance au tronçon (m), x, y)
#     stations = {
#         "S1": ("Ossau_Oloron",   "T_OSS_01", "Gave d'Ossau",        12.5, 425100.0, 6228400.0),
#         "S2": ("Ossau_Oloron",   "T_OSS_02", "Ruisseau du Valentin", 40.0, 418300.5, 6236900.0),
#         "S3": ("Saison_Mauleon", "T_SAI_01", "Saison",                8.0, 385200.0, 6261800.0),
#     }
    
#     # 2) Les mesures : (station, indice, [(année, valeur), ...])
#     #    None = valeur manquante (sera écrite comme une cellule vide)
#     mesures = [
#         # I2M2 de S1 : augmente de +0.05 par an
#         ("S1", "I2M2", [(2018, 0.50), (2019, 0.55), (2020, 0.60), (2021, 0.65), (2022, 0.70)]),
#         # I2M2 de S2 : constant à 0.60, sauf 2020 manquante
#         ("S2", "I2M2", [(2018, 0.60), (2019, 0.60), (2020, None), (2021, 0.60), (2022, 0.60)]),
#         # I2M2 de S3 : diminue de -0.10 par an
#         ("S3", "I2M2", [(2018, 0.80), (2019, 0.70), (2020, 0.60), (2021, 0.50), (2022, 0.40)]),
#         # IPR (poissons) : seulement quelques années
#         ("S1", "IPR", [(2018, 10.0), (2019, 12.0), (2020, 14.0)]),
#         ("S3", "IPR", [(2020, 25.0), (2021, 20.0)]),
#     ]
    
#     # 3) Construction du tableau, une ligne par mesure
#     lignes = []
#     for code, indice, series in mesures:
#         vallee, id_troncon, cours_eau, dist, x, y = stations[code]
#         for annee, valeur in series:
#             lignes.append({
#                 "code_station": code,
#                 "date": f"{annee}-06-15",       # format AAAA-MM-JJ
#                 "indice": indice,+
#                 "valeur": valeur,
#                 "vallee": vallee,
#                 "id_troncon": id_troncon,
#                 "nom_cours_eau": cours_eau,
#                 "distance_troncon_m": dist,
#                 "x_l93": x,
#                 "y_l93": y,
#             })
    
#     table = pd.DataFrame(lignes)
    
#     ## 4) Écriture du CSV exactement comme dans le contrat avec les bons parametres
#     table.to_csv("table_biologique_test.csv", sep=";", decimal=".",
#                  encoding="utf-8", index=False, na_rep="")
    
#     # 5) Bilan de couverture calculé À LA MAIN (sans ordinateur) :
#     #    ce que calculer_bilan_couverture doit retrouver.
#     bilan_attendu = pd.DataFrame({
#         "indice":     ["I2M2", "I2M2", "IPR", "IPR"],
#         "vallee":     ["Ossau_Oloron", "Saison_Mauleon", "Ossau_Oloron", "Saison_Mauleon"],
#         "n_stations": [2, 1, 1, 1],
#         "n_annees":   [5, 5, 3, 2],
#     })
#     bilan_attendu.to_csv("bilan_attendu_test.csv", sep=";", decimal=".",
#                          encoding="utf-8", index=False)
    
#     # 6) Vérification : on relit le CSV avec les paramètres du contrat
#     relu = pd.read_csv("table_biologique_test.csv", sep=";", decimal=".",
#                        encoding="utf-8", parse_dates=["date"])
#     assert len(relu) == 20                       # 15 mesures I2M2 + 5 mesures IPR
#     assert relu["valeur"].isna().sum() == 1      # une seule valeur manquante (S2, 2020)
#     assert str(relu["valeur"].dtype) == "float64"
#     print(relu.head(7))
#     print("Fichier test OK :", relu.shape[0], "lignes,", relu.shape[1], "colonnes")
    

# # Test
# if __name__ == "__main__":
    
#     selectionner_stations_bassins(stations_geo, chemin_bassins)
#     #donne le resultat "station_bassin"
    
#     attribuer_vallee_stations(stations, chemin_bassins)
#     #donne le resultat "station_vallees
    
#     rattacher_stations_reseau(stations, chemin_bdtopage)
#     #donne le résultat "stations_reseau"
    
#     assembler_table_biologique(resultats, stations_reseau)
#     #donne le résultat "table_biologique"
    
#     calculer_bilan_couverture(table_biologique)
#     #donne le résultat "bilan": tableau fait à l'aide des fichiers créés au fur et à mesure pour former un fichier bilan


# from pathlib import Path

# import geopandas as gpd
# import pandas as pd

# # ---------------------------------------------------------------------------
# # Paramètres à adapter à vos fichiers
# # ---------------------------------------------------------------------------
# CHEMIN_BASSINS = "bassins.gpkg"        # contours, avec le nom de chaque bassin
# CHEMIN_TOPAGE = "troncons_topage.gpkg"
# CHEMIN_STATIONS = "stations.csv"
# CHEMIN_RESULTATS = "resultats.csv"
# CHEMIN_SORTIE_TABLE = "table_biologique.csv"
# CHEMIN_SORTIE_BILAN = "bilan_couverture.csv"

# SEPARATEUR = ";"
# COL_STATION = "CdStationMesureEauxSurface"
# COL_NOM_BASSIN = "nom"
# COL_X, COL_Y = "CoordXStationMesureEauxSurface", "CoordYStationMesureEauxSurface"                # coordonnées en Lambert 93
# COL_DATE = "DateDebutOperationPrelBio"
# COL_INDICE = "LbLongParametre"
# FORMAT_DATE = "%Y-%m-%d"               # "%Y-%m-%d" pour 2024-06-30
# COL_VALEUR = "ResIndiceResultatBiologique"
# COL_COURS_EAU = "LbCoursEau"
# CRS = "EPSG:2154"


# def verifier_colonnes(table, colonnes, nom_table):
#     """Arrête le script avec un message clair s'il manque une colonne."""
#     manquantes = [c for c in colonnes if c not in table.columns]
#     if manquantes:
#         raise KeyError(f"{nom_table} : colonnes manquantes {manquantes}. "
#                        f"Colonnes présentes : {list(table.columns)}")


# def lire_couche(chemin):
#     """Lit une couche géographique et la convertit en Lambert 93."""
#     couche = gpd.read_file(chemin)
#     if couche.crs is None:
#         raise ValueError(f"{chemin} : système de coordonnées absent (.prj ?)")
#     return couche.to_crs(CRS)


# def lire_csv(chemin):
#     return pd.read_csv(chemin, sep=SEPARATEUR, dtype={COL_STATION: str})


# def nettoyer_resultats(resultats):
#     """Supprime les lignes identiques, sans valeur ou sans date."""
#     verifier_colonnes(resultats, [COL_VALEUR], "résultats")
#     n_initial = len(resultats)
#     propres = resultats.drop_duplicates()
#     n_doublons = n_initial - len(propres)
#     n_avant = len(propres)
#     propres = propres.dropna(subset=[COL_VALEUR])
#     print(f"Résultats : {n_doublons} doublon(s) et "
#           f"{n_avant - len(propres)} valeur(s) vide(s) supprimés")
#     n_avant = len(propres)
#     propres = propres.dropna(subset=[COL_DATE])
#     print(f"Résultats : {n_avant - len(propres)} mesure(s) sans date supprimée(s)")
#     return propres


# def charger_stations(chemin):
#     """Transforme le CSV des stations en points géolocalisés."""
#     df = lire_csv(chemin)
#     verifier_colonnes(df, [COL_STATION, COL_X, COL_Y], chemin)
#     sans_coord = df[df[[COL_X, COL_Y]].isna().any(axis=1)]
#     if not sans_coord.empty:
#         print("Stations écartées (sans coordonnées) :",
#               ", ".join(sans_coord[COL_STATION].astype(str)))
#     df = df.dropna(subset=[COL_STATION, COL_X, COL_Y])
#     df = df.drop_duplicates(subset=COL_STATION).reset_index(drop=True)
#     return gpd.GeoDataFrame(
#         df, geometry=gpd.points_from_xy(df[COL_X], df[COL_Y]), crs=CRS)


# def nom_vallee(nom):
#     nom = str(nom).lower()
#     if "ossau" in nom:
#         return "Ossau_Oloron"
#     if "saison" in nom:
#         return "Saison_Mauleon"
#     return "Inconnu"


# def selectionner_stations_bassins(stations_geo, chemin_bassins):
#     """Garde les stations situées dans les bassins étudiés."""
#     bassins = lire_couche(chemin_bassins)
#     stations = stations_geo.to_crs(CRS)
#     # intersects : garde aussi un point placé sur la limite d'un bassin
#     selection = gpd.sjoin(stations, bassins[["geometry"]],
#                           how="inner", predicate="intersects")
#     selection = selection.drop(columns="index_right")
#     return selection.drop_duplicates(subset=COL_STATION)


# def attribuer_vallee_stations(stations, chemin_bassins):
#     """Attribue à chaque station le nom de sa vallée."""
#     bassins = lire_couche(chemin_bassins)
#     verifier_colonnes(bassins, [COL_NOM_BASSIN], chemin_bassins)
#     bassins["vallee"] = bassins[COL_NOM_BASSIN].apply(nom_vallee)
#     # Si le fichier contient d'autres bassins, ils sont ignorés
#     bassins = bassins[bassins["vallee"] != "Inconnu"]
#     if bassins.empty:
#         raise ValueError("Aucun bassin nommé « Ossau » ou « Saison ».")
#     stations = stations.drop(columns="vallee", errors="ignore")
#     resultat = gpd.sjoin(stations, bassins[["vallee", "geometry"]],
#                          how="left", predicate="intersects")
#     resultat = resultat.drop(columns="index_right")
#     return resultat.drop_duplicates(subset=COL_STATION)


# def rattacher_stations_reseau(stations, chemin_bdtopage, distance_max=None):
#     """Associe chaque station au tronçon BD TOPAGE le plus proche."""
#     troncons = lire_couche(chemin_bdtopage)
#     # Évite que des colonnes de même nom soient renommées en _left / _right
#     communes = [c for c in troncons.columns
#                 if c in stations.columns and c != "geometry"]
#     troncons = troncons.rename(columns={c: f"{c}_troncon" for c in communes})
#     resultat = gpd.sjoin_nearest(stations, troncons, how="left",
#                                  max_distance=distance_max,
#                                  distance_col="distance_troncon_m")
#     resultat = resultat.drop(columns="index_right")
#     return resultat.drop_duplicates(subset=COL_STATION)


# def assembler_table_biologique(resultats, stations_reseau):
#     """Associe les mesures aux informations des stations."""
#     verifier_colonnes(resultats, [COL_STATION, COL_DATE, COL_INDICE],
#                       "résultats")
#     infos = pd.DataFrame(stations_reseau.drop(columns="geometry"))
#     # Les colonnes déjà présentes dans les résultats ne sont pas répétées
#     doublons = [c for c in infos.columns
#                 if c in resultats.columns and c != COL_STATION]
#     infos = infos.drop(columns=doublons)
#     table = resultats.merge(infos, on=COL_STATION, how="inner",
#                             validate="many_to_one")
#     if table.empty:
#         raise ValueError("Aucune mesure ne correspond aux stations retenues : "
#                          "comparez les codes station des deux fichiers.")
#     return table


# def calculer_bilan_couverture(table_biologique):
#     """Nombre de stations et d'années de mesure par indice et vallée."""
#     table = table_biologique.copy()
#     table["annee"] = pd.to_datetime(table[COL_DATE], format=FORMAT_DATE).dt.year
#     return table.groupby([COL_INDICE, "vallee"]).agg(
#         n_stations=(COL_STATION, "nunique"),
#         n_annees=("annee", "nunique"),
#     ).reset_index()


# def main():
#     stations = charger_stations(CHEMIN_STATIONS)

#     if Path(CHEMIN_BASSINS).exists():
#         stations = selectionner_stations_bassins(stations, CHEMIN_BASSINS)
#         stations = attribuer_vallee_stations(stations, CHEMIN_BASSINS)
#     else:
#         print("PROVISOIRE : contours absents, vallée déduite du cours d'eau")
#         verifier_colonnes(stations, [COL_COURS_EAU], CHEMIN_STATIONS)
#         stations["vallee"] = stations[COL_COURS_EAU].apply(nom_vallee)
#         stations = stations[stations["vallee"] != "Inconnu"]

#     avec_reseau = Path(CHEMIN_TOPAGE).exists()
#     if avec_reseau:
#         stations = rattacher_stations_reseau(stations, CHEMIN_TOPAGE)
#     else:
#         print("BD TOPAGE absente : rattachement aux tronçons non effectué")

#     resultats = nettoyer_resultats(lire_csv(CHEMIN_RESULTATS))
#     table = assembler_table_biologique(resultats, stations)
#     bilan = calculer_bilan_couverture(table)

#     table.to_csv(CHEMIN_SORTIE_TABLE, sep=SEPARATEUR, index=False)
#     bilan.to_csv(CHEMIN_SORTIE_BILAN, sep=SEPARATEUR, index=False)
#     print(bilan.to_string(index=False))
#     if avec_reseau:
#         print("Distance maximale station-tronçon (m) :",
#               round(stations["distance_troncon_m"].max(), 1))


# if __name__ == "__main__":
#     main()
from pathlib import Path

import geopandas as gpd
import pandas as pd


# ===========================================================================
# 1. PARAMÈTRES
# ===========================================================================

CHEMIN_BASSINS = "bassins.gpkg"
CHEMIN_TOPAGE = "troncons_topage.gpkg"
CHEMIN_STATIONS = "stations.csv"
CHEMIN_RESULTATS = "resultats.csv"

CHEMIN_SORTIE_TABLE = "table_biologique.csv"
CHEMIN_SORTIE_BILAN = "bilan_couverture.csv"

SEPARATEUR = ";"

COL_STATION = "CdStationMesureEauxSurface"
COL_NOM_BASSIN = "nom"

COL_X = "CoordXStationMesureEauxSurface"
COL_Y = "CoordYStationMesureEauxSurface"

COL_DATE = "DateDebutOperationPrelBio"
COL_INDICE = "LbLongParametre"
COL_VALEUR = "ResIndiceResultatBiologique"
COL_COURS_EAU = "LbCoursEau"

FORMAT_DATE = "%Y-%m-%d"
CRS = "EPSG:2154"

COUCHE_BASSINS = "bassins_versants"
COUCHE_TOPAGE = "troncons"

# Correspondance des indices des polygones vérifiée dans QGIS
NOMS_BASSINS = {
    0: "Ossau",
    1: "Saison"
}

# Distance maximale facultative en mètres.
# None = rattachement au tronçon le plus proche, quelle que soit la distance.
DISTANCE_MAX = None


# ===========================================================================
# 2. FONCTIONS DE CONTRÔLE
# ===========================================================================

def verifier_colonnes(table, colonnes, nom_table):
    manquantes = [c for c in colonnes if c not in table.columns]

    if manquantes:
        raise KeyError(
            f"{nom_table} : colonnes manquantes : {manquantes}\n"
            f"Colonnes disponibles : {list(table.columns)}"
        )


def lire_csv(chemin):
    return pd.read_csv(
        chemin,
        sep=SEPARATEUR,
        dtype={COL_STATION: str}
    )


def lire_couche(chemin, couche=None):
    """Lit une couche géographique et la convertit en Lambert 93."""

    if couche is None:
        donnees = gpd.read_file(chemin)
    else:
        donnees = gpd.read_file(chemin, layer=couche)

    if donnees.crs is None:
        raise ValueError(
            f"{chemin} : système de coordonnées absent."
        )

    return donnees.to_crs(CRS)


# ===========================================================================
# 3. LECTURE DES BASSINS
# ===========================================================================

def lire_bassins(chemin):

    bassins = lire_couche(chemin, COUCHE_BASSINS)

    bassins[COL_NOM_BASSIN] = bassins.index.map(NOMS_BASSINS)

    bassins = bassins.dropna(
        subset=[COL_NOM_BASSIN]
    ).copy()

    if bassins.empty:
        raise ValueError(
            "Aucun bassin correspondant aux indices indiqués "
            "dans NOMS_BASSINS."
        )

    if bassins[COL_NOM_BASSIN].duplicated().any():
        raise ValueError("Plusieurs polygones portent le même nom de bassin.")

    return bassins


def nom_vallee(nom):

    nom = str(nom).lower()

    if "ossau" in nom:
        return "Ossau_Oloron"

    if "saison" in nom:
        return "Saison_Mauleon"

    return "Inconnu"


# ===========================================================================
# 4. CHARGEMENT DES STATIONS
# ===========================================================================

def charger_stations(chemin):

    df = lire_csv(chemin)

    verifier_colonnes(
        df,
        [COL_STATION, COL_X, COL_Y],
        chemin
    )

    df[COL_X] = pd.to_numeric(df[COL_X], errors="coerce")
    df[COL_Y] = pd.to_numeric(df[COL_Y], errors="coerce")

    sans_coord = df[
        df[[COL_X, COL_Y]].isna().any(axis=1)
    ]

    if not sans_coord.empty:
        print(
            f"{len(sans_coord)} station(s) sans coordonnées écartée(s)."
        )

    df = df.dropna(
        subset=[COL_STATION, COL_X, COL_Y]
    ).copy()

    df = df.drop_duplicates(
        subset=COL_STATION,
        keep="first"
    ).reset_index(drop=True)

    stations = gpd.GeoDataFrame(
        df,
        geometry=gpd.points_from_xy(df[COL_X], df[COL_Y]),
        crs=CRS
    )

    print(f"Stations chargées : {len(stations)}")

    return stations


# ===========================================================================
# 5. SÉLECTION ET ATTRIBUTION DES BASSINS
# ===========================================================================

def attribuer_vallee_stations(stations, chemin_bassins):

    bassins = lire_bassins(chemin_bassins)

    bassins["vallee"] = bassins[COL_NOM_BASSIN].apply(nom_vallee)

    bassins = bassins[
        bassins["vallee"] != "Inconnu"
    ].copy()

    if bassins.empty:
        raise ValueError("Aucun bassin Ossau ou Saison trouvé.")

    stations = stations.drop(
        columns=["vallee"],
        errors="ignore"
    ).copy()

    # Recherche des bassins intersectant chaque station
    jointure = gpd.sjoin(
        stations,
        bassins[["vallee", "geometry"]],
        how="left",
        predicate="intersects"
    )

    # Nombre de bassins associés à chaque station
    nb_bassins = jointure.groupby(COL_STATION)["vallee"].count()

    ambigues = nb_bassins[nb_bassins > 1]

    if not ambigues.empty:
        print(
            f"Attention : {len(ambigues)} station(s) "
            "intersectent plusieurs bassins."
        )

        # Pour ces cas, priorité au bassin dont le centroïde
        # est le plus proche de la station.
        jointure["distance_centre"] = jointure.apply(
            lambda ligne: (
                ligne.geometry.distance(
                    bassins.loc[
                        ligne["index_right"], "geometry"
                    ].centroid
                )
                if pd.notna(ligne["index_right"])
                else float("inf")
            ),
            axis=1
        )

    else:
        jointure["distance_centre"] = 0

    # Une seule vallée par station
    jointure = jointure.sort_values(
        ["distance_centre"],
        kind="stable"
    )

    jointure = jointure.drop_duplicates(
        subset=COL_STATION,
        keep="first"
    )

    jointure = jointure.drop(
        columns=["index_right", "distance_centre"],
        errors="ignore"
    )

    resultat = gpd.GeoDataFrame(
        jointure,
        geometry="geometry",
        crs=CRS
    )

    resultat = resultat.dropna(
        subset=["vallee"]
    ).copy()

    print(
        f"Stations situées dans les bassins étudiés : "
        f"{len(resultat)}"
    )

    print("Répartition des stations :")
    print(resultat["vallee"].value_counts().to_string())

    return resultat


# ===========================================================================
# 6. RATTACHEMENT AUX TRONÇONS BD TOPAGE
# ===========================================================================

def rattacher_stations_reseau(
    stations,
    chemin_bdtopage,
    distance_max=None
):

    # IMPORTANT : lecture explicite de la couche des tronçons
    troncons = lire_couche(
        chemin_bdtopage,
        COUCHE_TOPAGE
    )

    if troncons.empty:
        raise ValueError("La couche TOPAGE des tronçons est vide.")

    if troncons.geometry.isna().any():
        troncons = troncons[
            troncons.geometry.notna()
        ].copy()

    troncons = troncons[
        ~troncons.geometry.is_empty
    ].copy()

    if troncons.empty:
        raise ValueError("Aucun tronçon géométrique valide.")

    # Renommer les colonnes communes pour éviter les conflits
    communes = [
        c for c in troncons.columns
        if c in stations.columns and c != "geometry"
    ]

    troncons = troncons.rename(
        columns={c: f"{c}_troncon" for c in communes}
    )

    resultat = gpd.sjoin_nearest(
        stations,
        troncons,
        how="left",
        max_distance=distance_max,
        distance_col="distance_troncon_m"
    )

    # En cas d'égalité de distance, conserver un seul tronçon
    if "index_right" in resultat.columns:

        resultat = resultat.sort_values(
            ["distance_troncon_m", "index_right"],
            na_position="last",
            kind="stable"
        )

        resultat = resultat.drop_duplicates(
            subset=COL_STATION,
            keep="first"
        )

        resultat = resultat.drop(
            columns="index_right"
        )

    sans_troncon = resultat[
        resultat["distance_troncon_m"].isna()
    ]

    if not sans_troncon.empty:
        print(
            f"Attention : {len(sans_troncon)} station(s) "
            "sans tronçon associé."
        )

    else:
        print("Toutes les stations ont un tronçon associé.")

    return resultat


# ===========================================================================
# 7. NETTOYAGE DES RÉSULTATS BIOLOGIQUES
# ===========================================================================

def nettoyer_resultats(resultats):

    verifier_colonnes(
        resultats,
        [
            COL_STATION,
            COL_DATE,
            COL_INDICE,
            COL_VALEUR
        ],
        "résultats"
    )

    n_initial = len(resultats)

    resultats = resultats.drop_duplicates().copy()

    print(
        f"Doublons supprimés : "
        f"{n_initial - len(resultats)}"
    )

    n_avant = len(resultats)

    resultats[COL_VALEUR] = pd.to_numeric(
        resultats[COL_VALEUR],
        errors="coerce"
    )

    resultats = resultats.dropna(
        subset=[COL_VALEUR]
    ).copy()

    print(
        f"Valeurs biologiques absentes ou invalides supprimées : "
        f"{n_avant - len(resultats)}"
    )

    n_avant = len(resultats)

    dates = pd.to_datetime(
        resultats[COL_DATE],
        format=FORMAT_DATE,
        errors="coerce"
    )

    resultats[COL_DATE] = dates

    resultats = resultats.dropna(
        subset=[COL_DATE]
    ).copy()

    print(
        f"Dates absentes ou invalides supprimées : "
        f"{n_avant - len(resultats)}"
    )

    print(
        f"Mesures biologiques conservées : {len(resultats)}"
    )

    return resultats


# ===========================================================================
# 8. ASSEMBLAGE DE LA TABLE BIOLOGIQUE
# ===========================================================================

def assembler_table_biologique(
    resultats,
    stations_reseau
):

    verifier_colonnes(
        resultats,
        [COL_STATION, COL_DATE, COL_INDICE],
        "résultats"
    )

    infos = pd.DataFrame(
        stations_reseau.drop(
            columns="geometry",
            errors="ignore"
        )
    )

    infos = infos.drop_duplicates(
        subset=COL_STATION
    )

    # Éviter les colonnes dupliquées
    doublons = [
        c for c in infos.columns
        if c in resultats.columns and c != COL_STATION
    ]

    infos = infos.drop(
        columns=doublons
    )

    table = resultats.merge(
        infos,
        on=COL_STATION,
        how="inner",
        validate="many_to_one"
    )

    if table.empty:
        raise ValueError(
            "Aucune mesure ne correspond aux stations retenues. "
            "Vérifier les codes station."
        )

    print(
        f"Mesures associées à une station : {len(table)}"
    )

    return table


# ===========================================================================
# 9. BILAN DE COUVERTURE
# ===========================================================================

def calculer_bilan_couverture(table_biologique):

    table = table_biologique.copy()

    table["annee"] = pd.to_datetime(
        table[COL_DATE]
    ).dt.year

    bilan = table.groupby(
        [COL_INDICE, "vallee"],
        dropna=False
    ).agg(
        n_stations=(COL_STATION, "nunique"),
        n_annees=("annee", "nunique"),
        n_mesures=(COL_STATION, "size")
    ).reset_index()

    return bilan


# ===========================================================================
# 10. PROGRAMME PRINCIPAL
# ===========================================================================

def main():

    print("\n========== DÉBUT DU TRAITEMENT ==========\n")

    # Chargement des stations
    stations = charger_stations(
        CHEMIN_STATIONS
    )

    # Attribution des vallées
    if Path(CHEMIN_BASSINS).exists():

        stations = attribuer_vallee_stations(
            stations,
            CHEMIN_BASSINS
        )

    else:

        print(
            "ATTENTION : bassins absents, "
            "vallée déduite du cours d'eau."
        )

        verifier_colonnes(
            stations,
            [COL_COURS_EAU],
            CHEMIN_STATIONS
        )

        stations["vallee"] = stations[
            COL_COURS_EAU
        ].apply(nom_vallee)

        stations = stations[
            stations["vallee"] != "Inconnu"
        ].copy()

    if stations.empty:
        raise ValueError(
            "Aucune station retenue dans les bassins étudiés."
        )

    # Rattachement au réseau hydrographique
    if Path(CHEMIN_TOPAGE).exists():

        stations = rattacher_stations_reseau(
            stations,
            CHEMIN_TOPAGE,
            distance_max=DISTANCE_MAX
        )

    else:

        print(
            "BD TOPAGE absente : rattachement non effectué."
        )

    # Lecture et nettoyage des résultats
    resultats = nettoyer_resultats(
        lire_csv(CHEMIN_RESULTATS)
    )

    # Assemblage
    table = assembler_table_biologique(
        resultats,
        stations
    )

    # Calcul du bilan
    bilan = calculer_bilan_couverture(
        table
    )

    # Export des fichiers
    table.to_csv(
        CHEMIN_SORTIE_TABLE,
        sep=SEPARATEUR,
        index=False
    )

    bilan.to_csv(
        CHEMIN_SORTIE_BILAN,
        sep=SEPARATEUR,
        index=False
    )

    # Résumé
    print("\n========== BILAN FINAL ==========\n")

    print(bilan.to_string(index=False))

    print("\nFichiers générés :")
    print(CHEMIN_SORTIE_TABLE)
    print(CHEMIN_SORTIE_BILAN)

    if "distance_troncon_m" in stations.columns:

        distances = stations[
            "distance_troncon_m"
        ].dropna()

        if not distances.empty:

            print(
                "\nDistance maximale station-tronçon :",
                round(distances.max(), 1),
                "m"
            )

            print(
                "Distance médiane station-tronçon :",
                round(distances.median(), 1),
                "m"
            )

    print("\n========== FIN DU TRAITEMENT ==========\n")


if __name__ == "__main__":
    main()