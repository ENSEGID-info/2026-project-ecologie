#Tom


#fonction1 tom

# def tracer_evolution_indices(table_biologique: pd.DataFrame,
#                               chemin_dossier_figures: str) -> None:
#     """Trace l'évolution temporelle des indices biologiques pour les deux vallées.

#     Parameters
#     ----------
#     table_biologique : pandas.DataFrame
#         Table unique des mesures biologiques avec dates, indices, valeurs et vallée.
#     chemin_dossier_figures : str
#         Dossier de destination des figures (PNG).

#     Returns
#     -------
#     None
#         Les figures sont enregistrées dans le dossier indiqué.
#     """
#     pass




import os
import numpy as np
import pandas as pd
import geopandas as gpd
import matplotlib.pyplot as plt
from shapely.geometry import MultiLineString
from shapely.ops import linemerge, substring




# Noms des colonnes de la table biologique (à adapter si besoin)
COL_DATE = "date"
COL_INDICE = "indice"
COL_VALEUR = "valeur"
COL_VALLEE = "vallee"






CRS_PROJET = "EPSG:2154"

# --- Colonnes supposées : à adapter à tes données ---
COL_DATE, COL_INDICE, COL_VALEUR = "date", "indice", "valeur"
COL_VALLEE, COL_STATION = "vallee", "code_station"
COL_ID_OUVRAGE_CANDIDATS = ["CdObstEcou", "cdobstecou", "id_roe", "ID_ROE"]
COL_ID_TRONCON_CANDIDATS = ["CdTronconHydrographique", "cdtronconhydrographique",
                            "ID", "gid", "id_troncon"]
DISTANCE_MAX_RATTACHEMENT = 100  # mètres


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
    tb = tb.dropna(subset=[COL_DATE, COL_VALEUR])

    vallees = sorted(tb[COL_VALLEE].dropna().unique())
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
                         chemin_bassins: str) -> gpd.GeoDataFrame:
    """Charge les ouvrages ROE et conserve ceux présents dans les bassins étudiés."""
    roe = gpd.read_file(chemin_roe).to_crs(CRS_PROJET)
    bassins = gpd.read_file(chemin_bassins).to_crs(CRS_PROJET)

    # On ne garde que la géométrie des bassins pour ne pas polluer les colonnes
    bassins = bassins[["geometry"]]
    ouvrages = gpd.sjoin(roe, bassins, how="inner", predicate="within")
    ouvrages = ouvrages.drop(columns="index_right")

    # Un ouvrage ne doit apparaître qu'une fois (bassins qui se chevauchent)
    col_id = _trouver_colonne(ouvrages, COL_ID_OUVRAGE_CANDIDATS, None)
    if col_id is not None:
        ouvrages = ouvrages.drop_duplicates(subset=col_id)
    else:
        ouvrages = ouvrages[~ouvrages.geometry.duplicated()]
    return ouvrages.reset_index(drop=True)


def rattacher_ouvrages_reseau(ouvrages: gpd.GeoDataFrame,
                              chemin_bdtopage: str) -> gpd.GeoDataFrame:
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
        max_distance=DISTANCE_MAX_RATTACHEMENT, distance_col="dist_troncon")

    # En cas d'égalité de distance, on garde un seul tronçon par ouvrage
    ouvrages_reseau = ouvrages_reseau[~ouvrages_reseau.index.duplicated(keep="first")]
    ouvrages_reseau = ouvrages_reseau.drop(columns="index_right", errors="ignore")
    return ouvrages_reseau.reset_index(drop=True)


def decouper_reseau_ouvrages(chemin_bdtopage: str,
                             ouvrages_reseau: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """Découpe les tronçons hydrographiques au droit des ouvrages rattachés.

    Hypothèse : les tronçons BD TOPAGE sont numérisés dans le sens de l'écoulement.
    Chaque segment est donc borné à l'aval par l'ouvrage situé à sa fin
    (NaN pour le dernier segment d'un tronçon, sans ouvrage à son aval).
    """
    reseau = gpd.read_file(chemin_bdtopage).to_crs(CRS_PROJET)
    col_troncon = _trouver_colonne(reseau, COL_ID_TRONCON_CANDIDATS, None)
    if col_troncon is None:
        reseau["id_troncon"] = reseau.index
        col_troncon = "id_troncon"
    reseau = reseau.rename(columns={col_troncon: "id_troncon"})

    col_ouv = _trouver_colonne(ouvrages_reseau, COL_ID_OUVRAGE_CANDIDATS, None)
    if col_ouv is None:
        ouvrages_reseau = ouvrages_reseau.copy()
        ouvrages_reseau["id_ouvrage"] = ouvrages_reseau.index
        col_ouv = "id_ouvrage"

    ouv_par_troncon = {k: g for k, g in ouvrages_reseau.groupby("id_troncon")}
    autres_cols = [c for c in reseau.columns if c not in ("geometry", "id_troncon")]

    lignes = []
    for _, troncon in reseau.iterrows():
        geom = troncon.geometry
        if geom is None or geom.is_empty:
            continue
        base = {"id_troncon": troncon["id_troncon"]}
        base.update({c: troncon[c] for c in autres_cols})

        ouvs = ouv_par_troncon.get(troncon["id_troncon"])
        if ouvs is None:
            lignes.append({**base, "id_ouvrage_aval": None, "geometry": geom})
            continue

        if isinstance(geom, MultiLineString):
            geom = linemerge(geom)
        if isinstance(geom, MultiLineString):  # non fusionnable : on ne découpe pas
            lignes.append({**base, "id_ouvrage_aval": None, "geometry": geom})
            continue

        # Position de chaque ouvrage le long du tronçon, triée de l'amont vers l'aval
        pos = sorted(
            ((geom.project(o.geometry), o[col_ouv]) for _, o in ouvs.iterrows()),
            key=lambda x: x[0])
        # Retire les ouvrages confondus (même position) ou aux extrémités
        coupes, vus = [], set()
        for d, idv in pos:
            cle = round(d, 1)
            if cle in vus or d <= 0.1:
                continue
            vus.add(cle)
            coupes.append((d, idv))

        debut = 0.0
        for d, idv in coupes:
            if d >= geom.length:  # ouvrage en bout de tronçon : segment entier
                d = geom.length
            if d - debut > 0.1:
                lignes.append({**base, "id_ouvrage_aval": idv,
                               "geometry": substring(geom, debut, d)})
            debut = d
        if geom.length - debut > 0.1:
            lignes.append({**base, "id_ouvrage_aval": None,
                           "geometry": substring(geom, debut, geom.length)})

    reseau_decoupe = gpd.GeoDataFrame(lignes, geometry="geometry", crs=CRS_PROJET)
    reseau_decoupe["id_segment"] = np.arange(len(reseau_decoupe))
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
    return gdf.rename(columns=nouveaux)


def exporter_livrables(stations: gpd.GeoDataFrame,
                       table_biologique: pd.DataFrame,
                       bilan_couverture: pd.DataFrame,
                       reseau_decoupe: gpd.GeoDataFrame,
                       chemin_dossier_sortie: str) -> None:
    """Exporte les livrables tabulaires et géographiques du sous-groupe 1."""
    os.makedirs(chemin_dossier_sortie, exist_ok=True)

    # CSV (séparateur ; et utf-8-sig pour une ouverture correcte dans Excel FR)
    table_biologique.to_csv(
        os.path.join(chemin_dossier_sortie, "table_biologique.csv"),
        sep=";", index=False, encoding="utf-8-sig")
    bilan_couverture.to_csv(
        os.path.join(chemin_dossier_sortie, "bilan_couverture.csv"),
        sep=";", index=False, encoding="utf-8-sig")

    # Shapefiles en EPSG:2154
    for gdf, nom in [(stations, "stations"), (reseau_decoupe, "reseau_decoupe")]:
        g = gdf.to_crs(CRS_PROJET).copy()
        for c in g.columns:  # le shapefile ne gère pas les datetime sans heure propre
            if pd.api.types.is_datetime64_any_dtype(g[c]):
                g[c] = g[c].dt.strftime("%Y-%m-%d")
        g = _colonnes_shapefile(g)
        g.to_file(os.path.join(chemin_dossier_sortie, f"{nom}.shp"),
                  driver="ESRI Shapefile", encoding="utf-8")