#Lucile LD

import pandas as pd
import geopandas as gpd
import matplotlib.pyplot as plt


def associer_bio_hydro (table_biologique : str,
                        indicateurs : str) -> pd.DataFrame :
    
    """Extrait chaque station reliée à son cours d'eau et son bassin dont la
    taille est comparée, et rassemble dans un même tableau d'association. 

    Parameters
    ----------
    table_biologique : pd.DataFrame
        Table unique, une ligne par mesure, comprenant station biologique,
        date, indice, valeur, vallée et cours d'eau.
    indicateurs : pd.DataFrame
        Colonnes "station", "vallee", "annee", "n_crues" (int), "pointe_max_m3s" (m3/s),
        "vcn10_m3s" (m3/s), "flux_t_an_km2" (t/an/km2).

    Returns
    -------
    asso_bio_hydro : pd.DataFrame
        Tableau associant chaque station biologique et la station
        hydrométrique la plus pertinente, le même cours d’eau, et la taille 
        du bassin.
    """
    
        
    table_biologique = pd.read_csv("table_biologique.csv", sep=";")
    indicateurs = pd.read_csv("indicateurs.csv", sep=";")
    
    #je garde que les colonnes de table_biologique qui m'intéressent
    asso_bio_hydro = table_biologique[["code_station", "nom_cours_eau", "vallee"]].copy()
    asso_bio_hydro = asso_bio_hydro.rename(columns={"code_station": "station_bio"})
    
    #j'ajoute la colonne station_hydro à droite de station_bio
    asso_bio_hydro.insert(asso_bio_hydro.columns.get_loc("station_bio") + 1, "station_hydro", None)
    
    #si même vallée on ajoute station hydro à la liste
    for _, ligne in asso_bio_hydro.iterrows():
        meme_vallee = indicateurs.loc[indicateurs["vallee"] == ligne["vallee"], "station"].tolist()
        asso_bio_hydro.loc[_, "station_hydro"] = meme_vallee[0]
    return asso_bio_hydro

    

def station_annee (table_biologique : str,
                   indicateurs : str,
                   asso_bio_hydro : pd.DataFrame) -> pd.DataFrame :
        
    """Extrait tous les indices et indicateurs pour chaque station et par année
    pour les regrouper dans un seul tableau.

    Parameters
    ----------
    table_biologique : pd.DataFrame
        Table unique, une ligne par mesure, comprenant station biologique,
        date, indice, valeur, vallée et cours d'eau.
    indicateurs : pd.DataFrame
        Colonnes "station", "vallee", "annee", "n_crues" (int), "pointe_max_m3s" (m3/s),
        "vcn10_m3s" (m3/s), "flux_t_an_km2" (t/an/km2).
    asso_bio_hydro : pd.DataFrame
        Tableau associant chaque station biologique et la station
        hydrométrique la plus pertinente, le même cours d’eau, et la taille 
        du bassin.

    Returns
    -------
    tab_indic_stat_annee : pd.DataFrame
        Tableau regroupant indices, indicateur crues, étiages, flux MES par
        station par année.
    """


    table_biologique = pd.read_csv("table_biologique.csv", sep=";")
    indicateurs = pd.read_csv("indicateurs.csv", sep=";")

    #je garde que les colonnes de table_biologique qui m'intéressent et renomme
    tab_indic_stat_annee = table_biologique[["code_station","annee","valeur"]].copy()
    tab_indic_stat_annee = tab_indic_stat_annee.rename(columns={"code_station": "station_bio", "valeur": "indice"})
    tab_indic_stat_annee = pd.merge(tab_indic_stat_annee, asso_bio_hydro[["station_bio", "station_hydro"]], on="station_bio")
    
    #je réduis indicateurs aux colonnes qui m'intéressent et renomme
    indicateurs1 = indicateurs[["station", "annee", "n_crues", "vcn10_m3s", "flux_t_an_km2"]].copy()
    indicateurs1 = indicateurs1.rename(columns={"station": "station_hydro"})
    
    #je combine les 2 tableaux créés avant joints sur le couple (station,année)
    tab_indic_stat_annee = pd.merge(tab_indic_stat_annee, indicateurs1, on=["station_hydro", "annee"], validate="many_to_one")
    
    return tab_indic_stat_annee

    

def resumer_indicateurs_par_vallee(indicateurs: str) -> pd.DataFrame:
    
    """Moyenne des indicateurs par vallée

    Parameters
    ----------
    indicateurs : pd.DataFrame
        Colonnes "station", "vallee", "annee", "n_crues" (int), "pointe_max_m3s" (m3/s),
        "vcn10_m3s" (m3/s), "flux_t_an_km2" (t/an/km2).
    
    Returns
    -------
    indic_resume : pd.DataFrame
        Une ligne par vallée, mêmes unités que l'entrée.
    """
    
    
    indicateurs = pd.read_csv("indicateurs.csv", sep=";")
    
    #je regroupe les indicateurs par vallée (moyenne)
    indic_resume = indicateurs.groupby("vallee")[["n_crues", "vcn10_m3s", "flux_t_an_km2"]].mean()
    return indic_resume


    
def tracer_indices_indicateurs_vallee (tab_indic_stat_annee : pd.DataFrame,
                                       table_biologique : str) -> None :
    
    """Extrait les indices et indicateurs pour tracer les figures des indices
    en fonction de ces indicateurs, par vallée, puis compare les deux vallées.

    Parameters
    ----------
    tab_indic_stat_annee : pd.DataFrame
        Tableau regroupant indices, indicateur crues, étiages, flux MES par
        station par année.
    table_biologique : pd.DataFrame
        Table unique, une ligne par mesure, comprenant station biologique,
        date, indice, valeur, vallée et cours d'eau.

    Returns
    -------
    None
        Les figures sont tracées dans la console.
    """
    
    
    table_biologique = pd.read_csv("table_biologique.csv", sep=";")
    
    #je rejoute une colonne vallée
    tab_indic_stat_annee = pd.merge(tab_indic_stat_annee, table_biologique[["vallee"]], left_on="station_bio", right_on="code_station")
    
    #création dico avec indicateurs à tracer et couleurs pour tracer
    INDICATEURS = {"n_crues": "Nombre de crues", "vcn10_m3s": "Débit minimal sur 10 jours (m³/s)", "flux_t_an_km2": "Flux MES (t/an/km²)"}
    COULEURS = {"Ossau": "blue", "Soule": "orange"}
    
    #plt.subplots() permet de créer une figure contenant plusieurs graphiques, 1 ligne, 3 colonnes, fig = toute la figure, axes = chacun des graphiques
    fig, axes = plt.subplots(1, 3, figsize=(15, 5))
    
    #INDICATEURS.items() permet de récupérer les couples clé-valeur du dictionnaire
    #axes.flat permet de parcourir les trois emplacements des graphiques les uns après les autres
    #zip() associe chaque emplacement à un indicateur
    for ax, (col, titre) in zip(axes.flat, INDICATEURS.items()):
    
        #séparer le tableau entre 2 vallées
        for vallee, ligne in tab_indic_stat_annee.groupby("vallee"):
    
            #scatter : nuage de points, col : valeurs indic hydro, indice : valeurs indic bio, alpha : transparence
            ax.scatter(ligne[col], ligne["indice"], label=vallee, color=COULEURS[vallee], alpha=0.7)
    
        # Noms des axes
        ax.set_xlabel(titre)
        ax.set_ylabel("Valeur de l'indice biologique")
    
        # Légende
        ax.legend()
    
    #titre général du graphique
    fig.suptitle("Indices biologiques en fonction des indicateurs hydrométriques, comparaison des 2 vallées")
    
    #ajuste espacement entre graphiques
    fig.tight_layout()
    
    #enregistre graph sur ordi
    fig.savefig( r"H:\TD_info\donnees\indices_indicateurs_vallee.png", dpi=150)
    
    #ferme la figure
    plt.close(fig)