# Mathilde 

from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
import networkx as nx
import pandas as pd
from matplotlib.lines import Line2D

# Noms de colonnes : à adapter à vos données
COL_TRONCON = "id_troncon"    # dans les 3 tables
COL_OUVRAGE = "CdObstEcou"   # dans ouvrages_reseau
COL_OUVRAGE_AVAL = "id_ouv_av"  # dans reseau_decoupe
COL_IPR = "ipr"               # dans IPR

# Classes IPR : (borne haute, libellé, couleur)
CLASSES_IPR = [
    (7, "Très bon", "#1f77b4"),
    (16, "Bon", "#2ca02c"),
    (25, "Moyen", "#e6c700"),
    (36, "Médiocre", "#ff7f0e"),
    (float("inf"), "Mauvais", "#d62728"),
]
SANS_DONNEE = "#9e9e9e"


def _couleur_ipr(valeur: float) -> str:
    """Couleur de la classe IPR (gris si pas de mesure)."""
    if pd.isna(valeur):
        return SANS_DONNEE
    return next(couleur for borne, _, couleur in CLASSES_IPR if valeur <= borne)


def tracer_reseau(ouvrages_reseau: gpd.GeoDataFrame,
                  reseau_decoupe: gpd.GeoDataFrame,
                  IPR: pd.DataFrame) -> None:
    """Trace le graphe du réseau avec les ouvrages

    Parameters
    ----------
    ouvrages_reseau : gpd.GeoDataFrame
        Ouvrages associés aux tronçons du réseau, avec identifiant de tronçon.
    reseau_decoupe : gpd.GeoDataFrame
        Tronçons découpés, chaque segment indiquant l'ouvrage qui le borne à l'aval.
    IPR : pd.DataFrame
        Indice poissons rivière associé aux stations du réseau

    Returns
    -------
    None
        Le graphe est tracé.

    Notes
    -----
    Les lignes doivent être numérisées de l'amont vers l'aval.
    S'il y a plusieurs mesures IPR sur un tronçon, leur moyenne est utilisée.
    """
    if ouvrages_reseau.crs and reseau_decoupe.crs:
        ouvrages_reseau = ouvrages_reseau.to_crs(reseau_decoupe.crs)

    ipr_troncon = IPR.groupby(COL_TRONCON)[COL_IPR].mean()

    # Graphe orienté : noeuds = extrémités des segments, arêtes = segments
    graphe = nx.MultiDiGraph()
    segments = reseau_decoupe.explode(index_parts=False)
    for _, seg in segments.iterrows():
        coords = list(seg.geometry.coords)
        # arrondi pour raccorder les extrémités quasi confondues
        amont = tuple(round(c, 2) for c in coords[0][:2])
        aval = tuple(round(c, 2) for c in coords[-1][:2])
        graphe.add_edge(amont, aval,
                        coords=coords,
                        ouvrage_aval=seg[COL_OUVRAGE_AVAL],
                        ipr=ipr_troncon.get(seg[COL_TRONCON]))

    fig, ax = plt.subplots(figsize=(11, 8))

    # Segments (géométrie réelle) avec une flèche dans le sens d'écoulement
    for _, _, data in graphe.edges(data=True):
        x, y = zip(*[c[:2] for c in data["coords"]])
        couleur = _couleur_ipr(data["ipr"])
        ax.plot(x, y, color=couleur, linewidth=2.5, zorder=1)
        i = (len(x) - 1) // 2
        milieu = ((x[i] + x[i + 1]) / 2, (y[i] + y[i + 1]) / 2)
        ax.annotate("", xy=milieu, xytext=(x[i], y[i]),
                    arrowprops={"arrowstyle": "-|>", "color": couleur},
                    zorder=2)

    positions = {noeud: noeud for noeud in graphe.nodes}
    nx.draw_networkx_nodes(graphe, positions, ax=ax,
                           node_size=15, node_color="black")

    # Ouvrages
    if not ouvrages_reseau.empty:
        points = ouvrages_reseau.geometry.representative_point()
        ax.scatter(points.x, points.y, marker="s", s=80,
                   color="black", edgecolor="white", zorder=3)
        for identifiant, point in zip(ouvrages_reseau[COL_OUVRAGE], points):
            ax.annotate(str(identifiant), (point.x, point.y),
                        xytext=(6, 6), textcoords="offset points", fontsize=8)

    legende = [Line2D([], [], color=c, lw=3, label=nom)
               for _, nom, c in CLASSES_IPR]
    legende += [
        Line2D([], [], color=SANS_DONNEE, lw=3, label="Sans IPR"),
        Line2D([], [], color="black", marker="s", ls="", label="Ouvrage"),
    ]
    ax.legend(handles=legende, title="Classe IPR", loc="best")
    ax.set_title("Réseau hydrographique et ouvrages")
    ax.set_aspect("equal")
    ax.set_axis_off()
    fig.tight_layout()
    plt.show()


def _classe_ipr(valeur: float) -> str:
    """Nom de la classe IPR."""
    if pd.isna(valeur):
        return "Sans IPR"
    return next(nom for borne, nom, _ in CLASSES_IPR if valeur <= borne)


def comparer_poisson_station (IPR : pd.DataFrame,
                              stations_reseau : gpd.GeoDataFrame,
                              reseau_decoupe : gpd.GeoDataFrame,
                              chemin_csv = "comparaison_IPR_station.csv"
                              ) -> pd.DataFrame :
    """Extrait IPR associé à une station puis compare valeur en fonction de la 
    position dans le réseau fragmenté.

    Parameters
    ----------
    IPR : pd.DataFrame
        Indice poissons rivière associé aux stations du réseau
    stations_reseau : gpd.GeoDataFrame
        Stations avec les attributs du tronçon hydrographique associé.
    reseau_decoupe : gpd.GeoDataFrame
        Tronçons découpés, nécessaires pour situer les ouvrages.
    chemin_csv : str ou Path
        Emplacement du tableau CSV à écrire.

    Returns
    -------
    comparaison : pd.DataFrame
        Une ligne par station : IPR moyen, classe, nombre d'ouvrages à l'aval
        et à l'amont, distance au premier ouvrage aval (m). Le même tableau
        est enregistré en CSV.
    """
    segments = reseau_decoupe.explode(index_parts=False).reset_index(drop=True)
    stations = stations_reseau.to_crs(segments.crs).rename(
        columns={"code_stat": "code_station", "nom_stat": "nom_station"})

    # Extrémités de chaque segment (amont = début, aval = fin)
    debut = [tuple(round(c, 2) for c in g.coords[0][:2]) for g in segments.geometry]
    fin = [tuple(round(c, 2) for c in g.coords[-1][:2]) for g in segments.geometry]

    def ouvrages_de(i):
        valeur = segments.at[i, COL_OUVRAGE_AVAL]
        if pd.isna(valeur) or valeur == "":
            return []
        return str(valeur).split(",")

    lignes = []
    for _, station in stations.iterrows():
        # Segment de son tronçon le plus proche de la station
        candidats = segments[segments[COL_TRONCON] == station[COL_TRONCON]]
        if candidats.empty:
            print("Station sans segment, ignorée :", station["code_station"])
            continue
        depart = candidats.distance(station.geometry).idxmin()

        # Vers l'aval : on suit l'eau, segment après segment
        aval, distance_ouvrage = [], None
        parcouru = -segments.geometry[depart].project(station.geometry)
        i, vus = depart, set()
        while i is not None and i not in vus:
            vus.add(i)
            parcouru += segments.geometry[i].length
            if ouvrages_de(i):
                if distance_ouvrage is None:
                    distance_ouvrage = round(parcouru)
                aval += ouvrages_de(i)
            i = next((j for j in segments.index if debut[j] == fin[i]), None)

        # Vers l'amont : toutes les branches qui arrivent à la station
        amont, a_voir, vus = [], [depart], {depart}
        while a_voir:
            i = a_voir.pop()
            for j in segments.index:
                if fin[j] == debut[i] and j not in vus:
                    vus.add(j)
                    a_voir.append(j)
                    amont += ouvrages_de(j)

        # IPR de la station
        valeurs = IPR.loc[IPR["code_station"] == station["code_station"],
                          COL_IPR].dropna()
        moyenne = round(valeurs.mean(), 1) if len(valeurs) else float("nan")

        lignes.append({
            "code_station": station["code_station"],
            "nom_station": station.get("nom_station"),
            "vallee": station.get("vallee"),
            "cours_eau": station.get("cours_eau"),
            "n_mesures_ipr": len(valeurs),
            "ipr_moyen": moyenne,
            "classe_ipr": _classe_ipr(moyenne),
            "n_ouvrages_aval": len(set(aval)),
            "n_ouvrages_amont": len(set(amont)),
            "premier_ouvrage_aval": aval[0] if aval else "aucun",
            "distance_ouvrage_aval_m": distance_ouvrage,
        })

    comparaison = pd.DataFrame(lignes)
    Path(chemin_csv).parent.mkdir(parents=True, exist_ok=True)
    comparaison.to_csv(chemin_csv, sep=";", index=False, encoding="utf-8-sig")
    return comparaison


def charger_ipr(dossier: Path, stations: gpd.GeoDataFrame) -> pd.DataFrame:
    """Lit la table biologique, garde l'IPR et ajoute le tronçon de chaque station."""
    vide = pd.DataFrame(columns=["code_station", "id_troncon", "ipr"]).astype({"ipr": float})
    fichiers = sorted(dossier.rglob("table_biologique*.csv"))
    if not fichiers:
        print("Aucun fichier table_biologique*.csv trouvé : réseau tracé en gris.")
        return vide
    print("Table biologique utilisée :", fichiers[0])
    table = pd.read_csv(fichiers[0], sep=";", encoding="utf-8-sig", dtype=str)

    # Noms Naïades -> noms courts
    table = table.rename(columns={
        "CdStationMesureEauxSurface": "code_station",
        "LbLongParametre": "indice",
        "ResIndiceResultatBiologique": "valeur",
    })

    est_ipr = table["indice"].str.contains("IPR|poisson", case=False, na=False)
    ipr = table.loc[est_ipr, ["code_station", "valeur"]].copy()
    ipr["ipr"] = pd.to_numeric(ipr["valeur"].str.replace(",", "."),
                               errors="coerce")

    # Le shapefile raccourcit "code_station" en "code_stat"
    stations = stations.rename(columns={"code_stat": "code_station"})
    ipr = ipr.merge(stations[["code_station", "id_troncon"]], on="code_station")
    if ipr.empty:
        print("Aucune mesure IPR reliée à une station : réseau tracé en gris.")
        return vide
    print(ipr.groupby(["code_station", "id_troncon"])["ipr"].mean())
    return ipr[["code_station", "id_troncon", "ipr"]]



# Chargement des données puis tracé
# H:/TD_info, deux dossiers au-dessus de etape3
dossier_td = Path(__file__).resolve().parents[2]
dossier_donnees = dossier_td / "donnees" / "donnees_fausses" / "sorties_SG1"
ouvrages_reseau = gpd.read_file(dossier_donnees / "ouvrages_reseau.shp")
reseau_decoupe = gpd.read_file(dossier_donnees / "reseau_decoupe.shp")
stations = gpd.read_file(dossier_donnees / "stations.shp")

IPR = charger_ipr(dossier_td / "donnees" / "donnees_fausses", stations)

tracer_reseau(ouvrages_reseau, reseau_decoupe, IPR)

comparaison = comparer_poisson_station(
    IPR, stations, reseau_decoupe,
    dossier_td / "donnees" / "donnees_calculees" / "comparaison_IPR_station.csv")
print(comparaison.T.to_string())