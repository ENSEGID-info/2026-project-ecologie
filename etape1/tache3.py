"""Sous-groupe 1 : fonctions de Tom (indices biologiques, ouvrages ROE,
réseau BD TOPAGE découpé, export des livrables).

Version corrigée du 15/12/2026 (voir README_SG1.md).
"""
import os
import warnings

import numpy as np
import pandas as pd, glob
import geopandas as gpd
import matplotlib.pyplot as plt
from shapely.geometry import LineString, MultiLineString
from shapely.ops import linemerge, substring

from sanstitre0 import tracer_evolution_indices
tb = pd.read_csv("table_biologique_fictive.csv", sep=";", encoding="utf-8")
tracer_evolution_indices(tb, "figures_test")

CRS_PROJET = "EPSG:2154"

# --- Colonnes supposées : à adapter à tes données ---
COL_DATE, COL_INDICE, COL_VALEUR = "date", "indice", "valeur"
COL_VALLEE, COL_STATION = "vallee", "code_station"
COL_ID_OUVRAGE_CANDIDATS = ["CdObstEcou", "cdobstecou", "id_roe", "ID_ROE"]
COL_ID_TRONCON_CANDIDATS = ["CdTronconHydrographique", "cdtronconhydrographique",
                            "ID", "gid", "id_troncon"]
# Attributs BD TOPAGE utilisés pour construire les nœuds du réseau découpé
COL_NOEUD_INI_CANDIDATS = ["ID_ND_INI", "id_nd_ini"]
COL_NOEUD_FIN_CANDIDATS = ["ID_ND_FIN", "id_nd_fin"]
COL_SENS_CANDIDATS = ["SENS_ECOUL", "sens_ecoul"]

DISTANCE_MAX_RATTACHEMENT = 100  # mètres
TOLERANCE_COUPE = 0.1            # mètres : ouvrages plus proches = même coupure


def _trouver_colonne(gdf, candidats, defaut):
    """Retourne la première colonne existante parmi les candidats, sinon `defaut`."""
    for c in candidats:
        if c in gdf.columns:
            return c
    return defaut


def tracer_evolution_indices(table_biologique: pd.DataFrame,
                             chemin_dossier_figures: str) -> None:
    """Trace l'évolution temporelle des indices biologiques pour les deux vallées."""
    os.makedirs(chemin_dossier_figures, exist_ok=True)
    tb = table_biologique.copy()
    tb[COL_DATE] = pd.to_datetime(tb[COL_DATE], errors="coerce")
    tb[COL_VALEUR] = pd.to_numeric(tb[COL_VALEUR], errors="coerce")
    tb = tb.dropna(subset=[COL_DATE, COL_VALEUR, COL_VALLEE])
    if tb.empty:
        warnings.warn("tracer_evolution_indices : aucune ligne exploitable "
                      "(date, valeur ou vallée manquantes), aucune figure tracée.")
        return

    vallees = sorted(tb[COL_VALLEE].unique())
    for indice, sous_tb in tb.groupby(COL_INDICE):
        fig, axes = plt.subplots(1, len(vallees), figsize=(6 * len(vallees), 4),
                                 sharey=True, squeeze=False)
        for ax, vallee in zip(axes[0], vallees):
            d = sous_tb[sous_tb[COL_VALLEE] == vallee].sort_values(COL_DATE)
            for _, ds in d.groupby(COL_STATION):
                ax.plot(ds[COL_DATE], ds[COL_VALEUR], marker="o", ms=3,
                        lw=0.8, alpha=0.5)
            if not d.empty:
                med = d.groupby(COL_DATE)[COL_VALEUR].median()
                ax.plot(med.index, med.values, color="black", lw=2,
                        label="Médiane des stations")
                ax.legend()
            ax.set_title(f"{vallee}")
            ax.set_xlabel("Date")
            ax.grid(alpha=0.3)
        axes[0][0].set_ylabel(f"{indice}")
        fig.suptitle(f"Évolution de l'indice {indice}")
        fig.tight_layout()
        nom = "".join(c if c.isalnum() else "_" for c in str(indice))
        fig.savefig(os.path.join(chemin_dossier_figures, f"evolution_{nom}.png"),
                    dpi=200)
        plt.close(fig)


def charger_ouvrages_roe(chemin_roe: str,
                         chemin_bassins: str,
                         col_vallee_bassin: str = None) -> gpd.GeoDataFrame:
    """Charge les ouvrages ROE et conserve ceux présents dans les bassins étudiés.

    Si `col_vallee_bassin` est donné (nom de la colonne « vallée » du fichier de
    bassins), chaque ouvrage reçoit une colonne `vallee`.
    """
    roe = gpd.read_file(chemin_roe).to_crs(CRS_PROJET)
    bassins = gpd.read_file(chemin_bassins).to_crs(CRS_PROJET)

    # On ne garde que la géométrie des bassins (+ la vallée si demandée)
    if col_vallee_bassin is not None:
        bassins = bassins[[col_vallee_bassin, "geometry"]].rename(
            columns={col_vallee_bassin: "vallee"})
    else:
        bassins = bassins[["geometry"]]
    # "intersects" : un ouvrage posé exactement sur la limite d'un bassin est gardé
    ouvrages = gpd.sjoin(roe, bassins, how="inner", predicate="intersects")
    ouvrages = ouvrages.drop(columns="index_right", errors="ignore")

    # Un ouvrage ne doit apparaître qu'une fois (bassins qui se chevauchent)
    col_id = _trouver_colonne(ouvrages, COL_ID_OUVRAGE_CANDIDATS, None)
    if col_id is not None:
        ouvrages = ouvrages.drop_duplicates(subset=col_id)
    else:
        ouvrages = ouvrages[~ouvrages.geometry.duplicated()]
    return ouvrages.reset_index(drop=True)


def rattacher_ouvrages_reseau(ouvrages: gpd.GeoDataFrame,
                              chemin_bdtopage: str,
                              distance_max: float = DISTANCE_MAX_RATTACHEMENT
                              ) -> gpd.GeoDataFrame:
    """Rattache les ouvrages ROE aux tronçons BD TOPAGE les plus proches."""
    reseau = gpd.read_file(chemin_bdtopage).to_crs(CRS_PROJET)
    col_troncon = _trouver_colonne(reseau, COL_ID_TRONCON_CANDIDATS, None)
    if col_troncon is None:
        reseau["id_troncon"] = reseau.index
        col_troncon = "id_troncon"

    reseau_min = reseau[[col_troncon, "geometry"]].rename(
        columns={col_troncon: "id_troncon"})

    ouvrages_reseau = gpd.sjoin_nearest(
        ouvrages, reseau_min, how="inner",
        max_distance=distance_max, distance_col="dist_troncon")

    # En cas d'égalité de distance, on garde un seul tronçon par ouvrage
    ouvrages_reseau = ouvrages_reseau[~ouvrages_reseau.index.duplicated(keep="first")]
    ouvrages_reseau = ouvrages_reseau.drop(columns="index_right", errors="ignore")

    n_perdus = len(ouvrages) - len(ouvrages_reseau)
    if n_perdus > 0:
        warnings.warn(f"rattacher_ouvrages_reseau : {n_perdus} ouvrage(s) à plus de "
                      f"{distance_max} m de tout tronçon, non rattaché(s).")
    return ouvrages_reseau.reset_index(drop=True)


def _sens_inverse(valeur) -> bool:
    """True si l'attribut de sens d'écoulement BD TOPAGE vaut « Sens inverse »."""
    return isinstance(valeur, str) and "invers" in valeur.lower()


def _attribuer_vallee_segments(segments: gpd.GeoDataFrame, chemin_bassins: str,
                               col_vallee_bassin: str) -> gpd.GeoDataFrame:
    """Ajoute `vallee` à chaque segment d'après le bassin contenant son milieu."""
    bassins = gpd.read_file(chemin_bassins).to_crs(CRS_PROJET)
    bassins = bassins[[col_vallee_bassin, "geometry"]].rename(
        columns={col_vallee_bassin: "vallee"})
    milieux = gpd.GeoDataFrame(
        geometry=segments.geometry.interpolate(0.5, normalized=True),
        crs=CRS_PROJET)
    j = gpd.sjoin(milieux, bassins, how="left", predicate="intersects")
    j = j[~j.index.duplicated(keep="first")]
    segments["vallee"] = j["vallee"].reindex(segments.index)
    return segments


def decouper_reseau_ouvrages(chemin_bdtopage: str,
                             ouvrages_reseau: gpd.GeoDataFrame,
                             chemin_bassins: str = None,
                             col_vallee_bassin: str = None) -> gpd.GeoDataFrame:
    """Découpe les tronçons hydrographiques au droit des ouvrages rattachés.

    Sens : si l'attribut SENS_ECOUL vaut « Sens inverse », le tronçon est
    retourné (et ses nœuds échangés) pour que chaque segment soit orienté
    amont -> aval. Sinon on suppose le tronçon numérisé dans le sens de l'écoulement.

    Colonnes ajoutées :
      id_ouv_av  : ouvrage(s) situé(s) à l'AVAL du segment (vide si aucun ;
                   plusieurs ouvrages confondus sont séparés par une virgule)
      nd_amont / nd_aval : nœuds du segment. Ce sont les nœuds BD TOPAGE aux
                   extrémités des tronçons, et des nœuds « OUV_<id> » aux coupures.
                   À utiliser pour le graphe (ID_ND_INI / ID_ND_FIN d'origine sont
                   conservés mais identiques pour tous les segments d'un tronçon).
      longueur   : longueur du segment (m)
      id_segment : identifiant unique du segment
      vallee     : si `chemin_bassins` et `col_vallee_bassin` sont donnés.
    Un ouvrage situé au tout début d'un tronçon (à moins de TOLERANCE_COUPE m)
    ne crée pas de coupure : il est signalé par un avertissement.
    """
    reseau = gpd.read_file(chemin_bdtopage).to_crs(CRS_PROJET)
    col_troncon = _trouver_colonne(reseau, COL_ID_TRONCON_CANDIDATS, None)
    if col_troncon is None:
        reseau["id_troncon"] = reseau.index
        col_troncon = "id_troncon"
    reseau = reseau.rename(columns={col_troncon: "id_troncon"})
    col_nd_ini = _trouver_colonne(reseau, COL_NOEUD_INI_CANDIDATS, None)
    col_nd_fin = _trouver_colonne(reseau, COL_NOEUD_FIN_CANDIDATS, None)
    col_sens = _trouver_colonne(reseau, COL_SENS_CANDIDATS, None)

    col_ouv = _trouver_colonne(ouvrages_reseau, COL_ID_OUVRAGE_CANDIDATS, None)
    if col_ouv is None:
        ouvrages_reseau = ouvrages_reseau.copy()
        ouvrages_reseau["id_ouvrage"] = ouvrages_reseau.index
        col_ouv = "id_ouvrage"

    ouv_par_troncon = {k: g for k, g in ouvrages_reseau.groupby("id_troncon")}
    autres_cols = [c for c in reseau.columns if c not in ("geometry", "id_troncon")]

    lignes, ignores, non_fusionnes = [], [], []
    for _, troncon in reseau.iterrows():
        geom = troncon.geometry
        if geom is None or geom.is_empty:
            continue
        idt = troncon["id_troncon"]
        base = {"id_troncon": idt}
        base.update({c: troncon[c] for c in autres_cols})
        nd_ini = troncon[col_nd_ini] if col_nd_ini else f"ND_INI_{idt}"
        nd_fin = troncon[col_nd_fin] if col_nd_fin else f"ND_FIN_{idt}"

        if isinstance(geom, MultiLineString):
            geom = linemerge(geom)
        if isinstance(geom, MultiLineString):  # non fusionnable : on ne découpe pas
            non_fusionnes.append(idt)
            lignes.append({**base, "id_ouv_av": None, "nd_amont": nd_ini,
                           "nd_aval": nd_fin, "geometry": geom})
            continue

        # Orientation amont -> aval
        if col_sens and _sens_inverse(troncon[col_sens]):
            geom = LineString(list(geom.coords)[::-1])
            nd_ini, nd_fin = nd_fin, nd_ini

        ouvs = ouv_par_troncon.get(idt)
        if ouvs is None:
            lignes.append({**base, "id_ouv_av": None, "nd_amont": nd_ini,
                           "nd_aval": nd_fin, "geometry": geom})
            continue

        # Position de chaque ouvrage le long du tronçon, de l'amont vers l'aval
        pos = sorted(
            ((geom.project(o.geometry), o[col_ouv]) for _, o in ouvs.iterrows()),
            key=lambda x: x[0])
        coupes = []  # [distance, [ids]] ; ouvrages confondus regroupés
        for d, idv in pos:
            if d <= TOLERANCE_COUPE:
                ignores.append(idv)
            elif coupes and d - coupes[-1][0] <= TOLERANCE_COUPE:
                coupes[-1][1].append(str(idv))
            else:
                coupes.append([d, [str(idv)]])

        longueur = geom.length
        debut, nd_courant = 0.0, nd_ini
        for d, ids in coupes:
            idv = ",".join(ids)
            if d >= longueur - TOLERANCE_COUPE:  # ouvrage en bout de tronçon
                d, nd_suivant = longueur, nd_fin
            else:
                nd_suivant = f"OUV_{idv}"
            lignes.append({**base, "id_ouv_av": idv, "nd_amont": nd_courant,
                           "nd_aval": nd_suivant,
                           "geometry": substring(geom, debut, d)})
            debut, nd_courant = d, nd_suivant
        if longueur - debut > TOLERANCE_COUPE:
            lignes.append({**base, "id_ouv_av": None, "nd_amont": nd_courant,
                           "nd_aval": nd_fin,
                           "geometry": substring(geom, debut, longueur)})

    if ignores:
        warnings.warn(f"decouper_reseau_ouvrages : {len(ignores)} ouvrage(s) au tout "
                      f"début de leur tronçon, sans coupure : {ignores}")
    if non_fusionnes:
        warnings.warn(f"decouper_reseau_ouvrages : {len(non_fusionnes)} tronçon(s) "
                      "multi-parties non découpés (géométrie non fusionnable).")

    reseau_decoupe = gpd.GeoDataFrame(lignes, geometry="geometry", crs=CRS_PROJET)
    reseau_decoupe["id_segment"] = np.arange(len(reseau_decoupe))
    reseau_decoupe["longueur"] = reseau_decoupe.geometry.length.round(1)
    if chemin_bassins is not None and col_vallee_bassin is not None:
        reseau_decoupe = _attribuer_vallee_segments(
            reseau_decoupe, chemin_bassins, col_vallee_bassin)
    return reseau_decoupe


def _colonnes_shapefile(gdf):
    """Raccourcit les noms de colonnes à 10 caractères max, de façon unique."""
    nouveaux, utilises = {}, set()
    for c in gdf.columns:
        if c == "geometry":
            continue
        n = str(c)[:10]
        i = 1
        while n in utilises:
            suffixe = str(i)
            n = str(c)[:10 - len(suffixe)] + suffixe
            i += 1
        utilises.add(n)
        nouveaux[c] = n
    raccourcis = {c: n for c, n in nouveaux.items() if str(c) != n}
    if raccourcis:
        warnings.warn(f"Colonnes raccourcies dans le shapefile : {raccourcis}. "
                      "Les CSV gardent les noms complets.")
    return gdf.rename(columns=nouveaux)


def exporter_livrables(stations: gpd.GeoDataFrame,
                       table_biologique: pd.DataFrame,
                       bilan_couverture: pd.DataFrame,
                       reseau_decoupe: gpd.GeoDataFrame,
                       chemin_dossier_sortie: str,
                       encodage_csv: str = "utf-8") -> None:
    """Exporte les livrables tabulaires et géographiques du sous-groupe 1.

    Format des CSV (contrat) : séparateur « ; », décimale « . », UTF-8 sans BOM
    (mettre encodage_csv="utf-8-sig" pour ouvrir directement dans Excel),
    dates au format AAAA-MM-JJ.
    """
    os.makedirs(chemin_dossier_sortie, exist_ok=True)
    options_csv = dict(sep=";", decimal=".", index=False, encoding=encodage_csv,
                       date_format="%Y-%m-%d")

    table_biologique.to_csv(
        os.path.join(chemin_dossier_sortie, "table_biologique.csv"), **options_csv)
    bilan_couverture.to_csv(
        os.path.join(chemin_dossier_sortie, "bilan_couverture.csv"), **options_csv)

    # Une ligne par station, noms de colonnes complets (le shapefile les tronque)
    st = stations.to_crs(CRS_PROJET)
    localisation = pd.DataFrame(st.drop(columns="geometry"))
    localisation["x_l93"] = st.geometry.x.round(1)
    localisation["y_l93"] = st.geometry.y.round(1)
    localisation.to_csv(
        os.path.join(chemin_dossier_sortie, "localisation_stations.csv"), **options_csv)

    # Shapefiles en EPSG:2154
    for gdf, nom in [(stations, "stations"), (reseau_decoupe, "reseau_decoupe")]:
        g = gdf.to_crs(CRS_PROJET).copy()
        for c in g.columns:  # le shapefile ne gère pas les datetime sans heure propre
            if pd.api.types.is_datetime64_any_dtype(g[c]):
                g[c] = g[c].dt.strftime("%Y-%m-%d")
        g = _colonnes_shapefile(g)
        g.to_file(os.path.join(chemin_dossier_sortie, f"{nom}.shp"),
                  driver="ESRI Shapefile", encoding="utf-8")
        
        
plt.imshow(plt.imread("figures_test/evolution_IBD.png")); plt.axis("off"); plt.show()



for f in sorted(glob.glob("figures_test/*.png")):
    plt.figure(figsize=(12, 4))
    plt.imshow(plt.imread(f))
    plt.axis("off")
    plt.show()










#CODE CONTOUR DES BASSINS VERSANTS 


import os
import geopandas as gpd
import matplotlib.pyplot as plt

dossier = r"H:\projet info"
chemin_bv = os.path.join(dossier, "bassins_versants.shp")

# 1. Lecture des bassins versants
bassins = gpd.read_file(chemin_bv)
if bassins.crs is None:
    bassins = bassins.set_crs(2154)

# 2. Filtrage pour exclure les points (exutoires) et ne garder que les polygones
bassins_polygones = bassins[bassins.geometry.geom_type.isin(["Polygon", "MultiPolygon"])]

# 3. Tracé de la carte (même style qu'avant)
fig, ax = plt.subplots(figsize=(10, 10))
bassins_polygones.plot(ax=ax, color="#d0e1f9", edgecolor="blue", linewidth=1)

ax.set_title("Bassins versants", fontsize=13, fontweight="bold")
ax.set_axis_off()

plt.savefig(os.path.join(dossier, "figure_bassins_sans_exutoires.png"), dpi=300, bbox_inches="tight")
plt.show()









#CODE BASSIN VERSANT ET EXUTOIRES

import zipfile
import pandas as pd

with zipfile.ZipFile("H:\\projet info\\Naiades_Export_France_Entiere_HB.zip", "r") as zip_ref:
    # 1. On ouvre le fichier brut (sans argument sep ici)
    with zip_ref.open("operation.csv") as f:
        # 2. On passe le séparateur à Pandas ici
        df = pd.read_csv(f, sep=";", on_bad_lines="skip")
        

os.environ["SHAPE_RESTORE_SHX"] = "YES"   # reconstruit le .shx s'il manque

import geopandas as gpd
import matplotlib.pyplot as plt

# --- Chemins ---
dossier = r"H:\projet info"
chemin_exu = os.path.join(dossier, "exutoires_recales.shp")
chemin_bv = os.path.join(dossier, "bassins_versants.shp")

# --- 1. Chargement ---
exutoires = gpd.read_file(chemin_exu)
bassins = gpd.read_file(chemin_bv)

# --- 2. Inspection ---
print("Nombre d'exutoires :", len(exutoires))
print("Colonnes exutoires :", list(exutoires.columns))
print("Type de géométrie :", exutoires.geom_type.unique())
print("CRS exutoires :", exutoires.crs)
print("CRS bassins :", bassins.crs)
print(exutoires.head())
print("Nombre de bassins :", len(bassins))
print("Colonnes bassins :", list(bassins.columns))


# --- 3. Mise en EPSG:2154 ---
def forcer_2154(gdf):
    if gdf.crs is None:
        return gdf.set_crs(2154)
    if gdf.crs.to_epsg() != 2154:
        return gdf.to_crs(2154)
    return gdf

exutoires = forcer_2154(exutoires)
bassins = forcer_2154(bassins)

# --- 4. Rattacher chaque exutoire à son bassin versant ---
exutoires_bassins = gpd.sjoin(
    exutoires, bassins, how="left", predicate="intersects",
    lsuffix="exu", rsuffix="bv"
)

# Exutoires tombés hors de tout bassin (point sur la limite, léger décalage) :
# on les rattache au bassin le plus proche
colonne_index = "index_bv"
if colonne_index in exutoires_bassins.columns:
    sans_bassin = exutoires_bassins[colonne_index].isna()
    if sans_bassin.any():
        print(f"{sans_bassin.sum()} exutoire(s) hors bassin : rattachement au plus proche")
        proches = gpd.sjoin_nearest(
            exutoires[sans_bassin.values], bassins, how="left",
            lsuffix="exu", rsuffix="bv"
        )
        exutoires_bassins = exutoires_bassins[~sans_bassin]
        exutoires_bassins = gpd.GeoDataFrame(
            list(exutoires_bassins.itertuples(index=False)) and
            __import__("pandas").concat([exutoires_bassins, proches], ignore_index=True),
            crs=2154
        )

print(exutoires_bassins.head())

# --- 5. Carte de contrôle ---
fig, ax = plt.subplots(figsize=(8, 8))
bassins.plot(ax=ax, color="lightblue", edgecolor="blue", alpha=0.6)
exutoires.plot(ax=ax, color="red", markersize=40, zorder=3)
ax.set_title("Bassins versants et exutoires recalés (EPSG:2154)")
ax.set_xlabel("X (m)")
ax.set_ylabel("Y (m)")
plt.show()

# --- 6. Export ---
exutoires_bassins.drop(columns="geometry").to_csv(
    os.path.join(dossier, "exutoires_bassins.csv"),
    index=False, sep=";", encoding="utf-8"
)
exutoires_bassins.to_file(os.path.join(dossier, "exutoires_bassins.shp"))




chemin_gpkg = os.path.join(dossier, "projet_hydro.gpkg")
bassins.to_file(chemin_gpkg, layer="bassins_versants", driver="GPKG")
exutoires_bassins.to_file(chemin_gpkg, layer="exutoires", driver="GPKG")



print("Exports terminés dans", dossier)










#CODE TRONCONS HYDROGRAPHIQUES

os.environ["SHAPE_RESTORE_SHX"] = "YES"   # reconstruit le .shx s'il manque

import geopandas as gpd

dossier = r"H:\projet info"
chemin_shp = os.path.join(dossier, "TronconHydrographique_Topage2023.shp")

# 1. Bassins
bassins = gpd.read_file(os.path.join(dossier, "bassins_versants.shp"))
if bassins.crs is None:
    bassins = bassins.set_crs(2154)

# 2. Inspection rapide (quelques lignes seulement, très rapide)
apercu = gpd.read_file(chemin_shp, rows=5)
print("CRS TOPAGE :", apercu.crs)
print("Colonnes :", list(apercu.columns))

# 3. Lecture limitée à tes bassins
crs_topage = apercu.crs if apercu.crs is not None else "EPSG:2154"
reseau = gpd.read_file(chemin_shp, mask=bassins.to_crs(crs_topage))
if reseau.crs is None:
    reseau = reseau.set_crs(crs_topage)
reseau = reseau.to_crs(2154)
print(len(reseau), "tronçons dans les bassins")

# 4. Sauvegarde du petit réseau
reseau.to_file(os.path.join(dossier, "bdtopage_bassins.shp"))
print("Enregistré : bdtopage_bassins.shp")

import os
import geopandas as gpd
import matplotlib.pyplot as plt

dossier = r"H:\projet info"

# 1. Lecture directe des fichiers déjà découpés (très rapide)
bassins = gpd.read_file(os.path.join(dossier, "bassins_versants.shp"))
reseau = gpd.read_file(os.path.join(dossier, "bdtopage_bassins.shp"))

# 2. Tracé de la carte
fig, ax = plt.subplots(figsize=(10, 10))

bassins.plot(ax=ax, color="#f0f0f0", edgecolor="black", linewidth=1)
reseau.plot(ax=ax, color="#1f77b4", linewidth=0.8)

ax.set_title("Réseau hydrographique (BD TOPAGE) dans les bassins versants")
ax.set_axis_off()

# 3. Sauvegarde et affichage
plt.savefig(os.path.join(dossier, "figure_reseau_hydro.png"), dpi=300, bbox_inches="tight")
plt.show()

# 4. Sauvegarde au format GeoPackage (.gpkg)
chemin_gpkg = os.path.join(dossier, "bdtopage_bassins.gpkg")

bassins.to_file(chemin_gpkg, driver="GPKG", layer="bassins")
reseau.to_file(chemin_gpkg, driver="GPKG", layer="troncons")

print("Enregistré :", chemin_gpkg)










#CODE OBSTACLES A L ECOULEMENT 
os.environ["SHAPE_RESTORE_SHX"] = "YES"

import geopandas as gpd
import matplotlib.pyplot as plt

dossier = r"H:\projet info"
chemin_roe = os.path.join(dossier, "ObstEcoul_FXX.shp")
chemin_bv = os.path.join(dossier, "bassins_versants.shp")
chemin_gpkg = os.path.join(dossier, "bdtopage_bassins.gpkg")


def charger_ouvrages_roe(chemin_roe, chemin_bv, crs_cible=2154):
    """Charge les obstacles ROE situés dans les bassins versants étudiés."""
    bassins = gpd.read_file(chemin_bv)
    if bassins.crs is None:
        bassins = bassins.set_crs(crs_cible)

    # CRS du fichier ROE (sans .prj : coordonnées en degrés => WGS84)
    crs_roe = gpd.read_file(chemin_roe, rows=1).crs
    if crs_roe is None:
        crs_roe = "EPSG:4326"

    # Lecture limitée à l'emprise des bassins (évite de charger toute la France)
    zone = bassins.to_crs(crs_roe)
    roe = gpd.read_file(chemin_roe, bbox=tuple(zone.total_bounds))
    if roe.crs is None:
        roe = roe.set_crs(crs_roe)

    roe = roe.to_crs(crs_cible)
    bassins = bassins.to_crs(crs_cible)

    # Ne garder que les obstacles réellement dans un bassin
    roe = gpd.sjoin(roe, bassins, how="inner", predicate="within",
                    lsuffix="roe", rsuffix="bv")
    return roe.reset_index(drop=True)


# 1. Extraction et vérification des obstacles ROE
roe = charger_ouvrages_roe(chemin_roe, chemin_bv)

print("Nombre d'ouvrages :", len(roe))
print("CRS :", roe.crs)
print("Colonnes :", list(roe.columns))
print(roe.head())

# 2. Sauvegarde dans le GeoPackage
roe.to_file(chemin_gpkg, driver="GPKG", layer="obstacles_roe")
print("Couche 'obstacles_roe' ajoutée à :", chemin_gpkg)

# 3. Chargement des couches de fond pour la carte (CORRECTION ICI)
bassins = gpd.read_file(chemin_bv)
if bassins.crs is None:
    bassins = bassins.set_crs(2154)
else:
    bassins = bassins.to_crs(2154)

reseau = gpd.read_file(chemin_gpkg, layer="troncons")

# 4. Tracé de la carte complète
fig, ax = plt.subplots(figsize=(10, 10))

bassins.plot(ax=ax, color="#f4f4f4", edgecolor="black", linewidth=1, zorder=1)
reseau.plot(ax=ax, color="#1f77b4", linewidth=0.8, label="Cours d'eau (BD TOPAGE)", zorder=2)
roe.plot(ax=ax, color="#d62728", markersize=18, edgecolor="white", linewidth=0.4,
         label=f"Obstacles ROE ({len(roe)})", zorder=3)

ax.set_title("Obstacles à l'écoulement (ROE) sur le réseau hydrographique", fontsize=13, fontweight="bold")
ax.legend(loc="upper right", frameon=True)
ax.set_axis_off()

# 5. Sauvegarde et affichage de la figure
chemin_fig = os.path.join(dossier, "figure_obstacles_roe.png")
plt.savefig(chemin_fig, dpi=300, bbox_inches="tight")
plt.show()








#CODE RESEAU DECOUPE AVEC OUVRAGES 

import os
import numpy as np
import geopandas as gpd
import matplotlib.pyplot as plt
from shapely.ops import split, nearest_points
from shapely.geometry import MultiPoint

dossier = r"H:\projet info"
chemin_gpkg = os.path.join(dossier, "bdtopage_bassins.gpkg")

# 1. Chargement des couches depuis ton GeoPackage
bassins = gpd.read_file(chemin_gpkg, layer="bassins")
bassins = bassins[bassins.geometry.geom_type.isin(["Polygon", "MultiPolygon"])]

reseau = gpd.read_file(chemin_gpkg, layer="troncons")
roe = gpd.read_file(chemin_gpkg, layer="obstacles_roe")

# Optionnel mais conseillé : filtrer les ouvrages détruits si la colonne état existe
# print(roe.columns)  # Décommente pour vérifier le nom exact de la colonne d'état
# roe = roe[~roe["NomEtatOuv"].isin(["Détruit entièrement", "En projet"])]

# 2. Rattachement des ouvrages au tronçon BD TOPAGE le plus proche (max 50 mètres)
roe_rattaches = gpd.sjoin_nearest(
    roe, 
    reseau[["geometry"]], 
    how="inner", 
    max_distance=50, 
    distance_col="dist_riviere"
)

# 3. Découpage des tronçons au droit des ouvrages
morceaux = []

for idx_troncon, row in reseau.iterrows():
    ligne = row.geometry
    # Récupérer les ouvrages rattachés à ce tronçon précis
    ouvrages_du_troncon = roe_rattaches[roe_rattaches["index_right"] == idx_troncon]
    
    if len(ouvrages_du_troncon) == 0:
        # Aucun ouvrage sur ce tronçon : on le garde tel quel
        nouvelle_ligne = row.copy()
        nouvelle_ligne["nb_coupures"] = 0
        morceaux.append(nouvelle_ligne)
    else:
        # Projeter chaque point d'ouvrage EXACTEMENT sur la géométrie de la ligne
        points_sur_ligne = [nearest_points(ligne, pt)[0] for pt in ouvrages_du_troncon.geometry]
        
        # Découper la ligne avec l'ensemble des points projetés
        resultat_split = split(ligne, MultiPoint(points_sur_ligne))
        
        for geom_segment in resultat_split.geoms:
            if geom_segment.length > 0.1:  # Ignore les micro-segments artefacts (< 10 cm)
                nouvelle_ligne = row.copy()
                nouvelle_ligne.geometry = geom_segment
                nouvelle_ligne["nb_coupures"] = len(points_sur_ligne)
                morceaux.append(nouvelle_ligne)

# Création du GeoDataFrame final du réseau découpé
reseau_decoupe = gpd.GeoDataFrame(morceaux, crs=reseau.crs).reset_index(drop=True)
reseau_decoupe["id_segment"] = reseau_decoupe.index

# Attribution d'une couleur aléatoire par segment pour bien visualiser les coupures
np.random.seed(42)
reseau_decoupe["couleur_alea"] = np.random.randint(0, 20, size=len(reseau_decoupe))

print(f"Tronçons initiaux : {len(reseau)} -> Segments après découpage : {len(reseau_decoupe)}")

# Sauvegarde dans le GeoPackage (utile pour le sous-groupe 3 !)
reseau_decoupe.to_file(chemin_gpkg, driver="GPKG", layer="reseau_decoupe_roe")

# 4. Tracé de la carte de contrôle (Vue d'ensemble + Zoom automatique sur une zone dense)
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 8))

# --- Panneau gauche : Vue globale ---
bassins.plot(ax=ax1, color="#d0e1f9", edgecolor="#08306b", linewidth=1, zorder=1)
reseau_decoupe.plot(ax=ax1, column="couleur_alea", cmap="tab20", linewidth=1.2, zorder=2)
roe_rattaches.plot(ax=ax1, color="red", markersize=15, edgecolor="black", linewidth=0.4, label="Ouvrages ROE rattachés", zorder=3)
ax1.set_title("Vue globale du réseau découpé", fontsize=12, fontweight="bold")
ax1.legend(loc="upper right")
ax1.set_axis_off()

# --- Panneau droit : Zoom sur la zone avec le plus d'ouvrages ---
# On centre le zoom autour du barycentre d'un tronçon très découpé
troncon_test = reseau_decoupe[reseau_decoupe["nb_coupures"] > 0].iloc[0]
cx, cy = troncon_test.geometry.centroid.x, troncon_test.geometry.centroid.y
rayon_zoom = 3000  # Zoom de 6 km x 6 km (3000 m autour du point)

bassins.plot(ax=ax2, color="#f0f4f8", edgecolor="#08306b", linewidth=1, zorder=1)
reseau_decoupe.plot(ax=ax2, column="couleur_alea", cmap="tab20", linewidth=3.5, zorder=2)
roe_rattaches.plot(ax=ax2, color="red", markersize=70, edgecolor="white", linewidth=1, label="Point de coupure (ROE)", zorder=3)

ax2.set_xlim(cx - rayon_zoom, cx + rayon_zoom)
ax2.set_ylim(cy - rayon_zoom, cy + rayon_zoom)
ax2.set_title("Zoom de contrôle (chaque segment change de couleur aux ouvrages)", fontsize=12, fontweight="bold")
ax2.legend(loc="upper right")
ax2.set_axis_off()

# Cadre rouge sur la carte globale pour montrer où se situe le zoom
rect = plt.Rectangle((cx - rayon_zoom, cy - rayon_zoom), rayon_zoom*2, rayon_zoom*2,
                     fill=False, edgecolor="red", linewidth=1.5, linestyle="--", zorder=4)
ax1.add_patch(rect)

plt.tight_layout()
plt.savefig(os.path.join(dossier, "figure_controle_decoupage_roe.png"), dpi=300, bbox_inches="tight")
plt.show()

from shapely.geometry import Point

# 1. Créer un GeoDataFrame des points projetés exactement sur les rivières avec l'ID de l'ouvrage
# (Remplace 'CdObstEcou' par le nom exact de la colonne ID dans ta table roe)
col_id_roe = "CdObstEcou" 

ouvrages_projetes = roe_rattaches.copy()
ouvrages_projetes["geometry"] = [
    nearest_points(reseau.loc[row["index_right"], "geometry"], row.geometry)[0]
    for _, row in roe_rattaches.iterrows()
]

# 2. Extraire l'extrémité aval (dernier point) de chaque segment découpé
extremites_aval = gpd.GeoDataFrame(
    {"id_segment": reseau_decoupe["id_segment"]},
    geometry=[Point(geom.coords[-1]) for geom in reseau_decoupe.geometry],
    crs=reseau_decoupe.crs
)

# 3. Associer l'ouvrage situé exactement à l'extrémité aval (tolérance 1 mètre)
jointure_aval = gpd.sjoin_nearest(
    extremites_aval,
    ouvrages_projetes[[col_id_roe, "geometry"]],
    how="left",
    max_distance=1.0
)

# Éviter les doublons si deux ouvrages sont au même point
jointure_aval = jointure_aval.drop_duplicates(subset=["id_segment"])

# 4. Ajouter la colonne 'ouvrage_aval' au réseau découpé et sauvegarder en shapefile
reseau_decoupe["ouvrage_aval"] = jointure_aval[col_id_roe].values
reseau_decoupe.to_file(os.path.join(dossier, "reseau_decoupe_roe.shp"))

print("Nombre de segments bornés par un ouvrage à l'aval :", reseau_decoupe["ouvrage_aval"].notna().sum())
# Afficher l'identifiant ROE à côté de chaque point sur le zoom
for _, row in ouvrages_projetes.iterrows():
    x, y = row.geometry.x, row.geometry.y
    if (cx - rayon_zoom <= x <= cx + rayon_zoom) and (cy - rayon_zoom <= y <= cy + rayon_zoom):
        ax2.annotate(str(row[col_id_roe]), (x, y), xytext=(5, 5), textcoords="offset points", fontsize=8, fontweight="bold", color="darkred")
        
        
        
        
        
        
        
        
        
#CODE DISTRIBUTION IPR 

import os
import pandas as pd
import geopandas as gpd
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator
from shapely.geometry import Point

dossier = r"H:\projet info"
dossier_poissons = os.path.join(dossier, "Poissons_Fictif")

# 1. Lecture directe et rapide
df_sta = pd.read_csv(os.path.join(dossier_poissons, "station.csv.gz"), sep=";", usecols=["sta_id", "sta_code", "sta_coord_x", "sta_coord_y"])
df_ope = pd.read_csv(os.path.join(dossier_poissons, "operation.csv.gz"), sep=";", usecols=["ope_id", "sta_id", "ope_date"])
df_ind = pd.read_csv(os.path.join(dossier_poissons, "indicateur.csv.gz"), sep=";", usecols=["ope_id", "ind_code", "ind_valeur"])

# 2. Chargement des 2 grands bassins principaux (> 300 km² pour ignorer le sous-bassin Ste-Engrâce)
bassins = gpd.read_file(os.path.join(dossier, "bdtopage_bassins.gpkg"), layer="bassins")
bassins = bassins[bassins.geometry.geom_type.isin(["Polygon", "MultiPolygon"])].copy()
bassins = bassins[bassins.geometry.area > 300e6]  # Garde uniquement Ossau (~492 km²) et Saison (~471 km²)

# Tri d'Ouest en Est : Saison (Haute-Soule) à l'Ouest, Ossau à l'Est
bassins["x_centre"] = bassins.geometry.centroid.x
bassins = bassins.sort_values("x_centre").reset_index(drop=True)

noms_vallees = ["Haute-Soule (Saison)", "Vallée d'Ossau"]
polys = [(noms_vallees[i], r.geometry) for i, r in bassins.iterrows()]

df_sta["vallee"] = [next((nom for nom, p in polys if p.contains(Point(x, y))), None) for x, y in zip(df_sta["sta_coord_x"], df_sta["sta_coord_y"])]
df_sta = df_sta.dropna(subset=["vallee"])

# 3. Fusion et sauvegarde en CSV léger
df = df_ind[df_ind["ind_code"] == "IPR"].merge(df_ope, on="ope_id").merge(df_sta[["sta_id", "sta_code", "vallee"]], on="sta_id")
df["annee"] = df["ope_date"].astype(str).str[:4].astype(int)

chemin_csv_leger = os.path.join(dossier, "resultats_ipr_poissons.csv")
df[["sta_code", "ope_date", "ind_code", "ind_valeur", "vallee"]].to_csv(chemin_csv_leger, sep=";", index=False)

# 4. Graphique complet et lisible
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5.5), gridspec_kw={"width_ratios": [2.2, 1]})
vallees = ["Vallée d'Ossau", "Haute-Soule (Saison)"]
couleurs = ["#d95f02", "#1b9e77"]

# --- Panneau gauche : Évolution temporelle ---
for v, c in zip(vallees, couleurs):
    sub = df[df["vallee"] == v]
    for _, grp in sub.groupby("sta_code"):
        grp = grp.sort_values("annee")
        ax1.plot(grp["annee"].to_numpy(), grp["ind_valeur"].to_numpy(), color=c, alpha=0.2, lw=1)
    moy = sub.groupby("annee")["ind_valeur"].mean()
    ax1.plot(moy.index.to_numpy(), moy.values, color=c, lw=2.5, marker="o", markersize=5, label=f"Moyenne {v}")

# Ajout d'une entrée de légende explicative pour les traits fins
ax1.plot([], [], color="gray", alpha=0.4, lw=1, label="Stations individuelles")

ax1.axhline(7, color="green", ls="--", lw=1.2, label="Seuil Très Bon / Bon (IPR = 7)")
ax1.axhline(16, color="orange", ls="--", lw=1.2, label="Seuil Bon / Moyen (IPR = 16)")

ax1.set_title("Évolution de l'Indice Poissons Rivière (IPR) par vallée", fontsize=12, fontweight="bold")
ax1.set_xlabel("Année de prélèvement", fontsize=10)
ax1.set_ylabel("Score IPR (plus faible = meilleur état écologique)", fontsize=10)
ax1.xaxis.set_major_locator(MaxNLocator(integer=True))  # Années en nombres entiers
ax1.legend(loc="upper right", fontsize=8.5, frameon=True)
ax1.grid(True, ls=":", alpha=0.5)

# --- Panneau droit : Boxplot comparatif (correction tick_labels) ---
donnees_box = [df[df["vallee"] == v]["ind_valeur"].to_numpy() for v in vallees]
bp = ax2.boxplot(donnees_box, tick_labels=["Ossau", "Haute-Soule"], patch_artist=True, widths=0.45)

for patch, c in zip(bp["boxes"], couleurs):
    patch.set_facecolor(c)
    patch.set_alpha(0.65)
for median in bp["medians"]:
    median.set_color("black")
    median.set_linewidth(1.5)

ax2.axhline(7, color="green", ls="--", lw=1.2)
ax2.axhline(16, color="orange", ls="--", lw=1.2)
ax2.set_title("Distribution globale de l'IPR", fontsize=12, fontweight="bold")
ax2.set_ylabel("Score IPR", fontsize=10)
ax2.grid(True, axis="y", ls=":", alpha=0.5)

plt.tight_layout()
plt.savefig(os.path.join(dossier, "figure_evolution_ipr_vallees.png"), dpi=300, bbox_inches="tight")
plt.show()