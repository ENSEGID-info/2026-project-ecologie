# Clara
import pandas as pd
import matplotlib.pyplot as plt

def tracer_comparaison_stations(regimes_mensuels_par_station: dict,
                                chemin_figure: str) -> None:
    """Trace la comparaison des stations en débit spécifique.

    Superpose le régime mensuel moyen de chaque station pour comparer les
    deux vallées.

    Parameters
    ----------
    regimes_mensuels_par_station : dict
        Clés : codes de station (str). Valeurs : régimes mensuels
        (pd.Series, L/s/km2, indexés par mois de 1 à 12).
    chemin_figure : str
        Chemin du fichier image de sortie (PNG).

    Returns
    -------
    None
    """
    # Étape 1 : préparer les étiquettes de l'axe des abscisses
    # (on affichera "Jan", "Fév"... au lieu de 1, 2...)
    noms_mois = ["Jan", "Fév", "Mar", "Avr", "Mai", "Juin",
                 "Juil", "Août", "Sep", "Oct", "Nov", "Déc"]

    # Étape 2 : créer la figure (la feuille) et les axes (le graphique)
    # figsize = (largeur, hauteur) en pouces
    fig, ax = plt.subplots(figsize=(10, 6))

    # Étape 3 : tracer une courbe par station
    # .items() donne, à chaque tour de boucle, un couple (clé, valeur)
    for code_station, regime in regimes_mensuels_par_station.items():
        # regime.index = les mois (1 à 12), regime.values = les débits
        # marker="o" met un point sur chaque mois
        # label sert à écrire le nom de la station dans la légende
        ax.plot(regime.index, regime.values, marker="o", label=code_station)

    # Étape 4 : mettre les noms de mois sous l'axe des abscisses
    ax.set_xticks(range(1, 13))        # 12 graduations, de 1 à 12
    ax.set_xticklabels(noms_mois)      # on remplace les chiffres par les noms

    # Étape 5 : ajouter les titres, avec l'unité sur l'axe vertical
    ax.set_xlabel("Mois")
    ax.set_ylabel("Débit spécifique moyen (L/s/km²)")
    ax.set_title("Régime mensuel moyen des stations")

    # Étape 6 : ajouter la légende et une grille légère (alpha = transparence)
    ax.legend(title="Station")
    ax.grid(True, alpha=0.3)

    # Étape 7 : ajuster les marges pour que rien ne soit coupé
    fig.tight_layout()

    # Étape 8 : enregistrer l'image (dpi = netteté)
    fig.savefig(chemin_figure, dpi=150)

    # Étape 9 : fermer la figure pour libérer la mémoire
    plt.close(fig)



def detecter_crues(debits_m3s: pd.Series, seuil_m3s: float,
                   duree_min_entre_crues_j: int) -> pd.DataFrame:
    """Détecte les crues d'une station.

    Une crue est une période où le débit dépasse le seuil ; deux
    dépassements séparés de moins de duree_min_entre_crues_j jours
    comptent pour une seule crue. On garde la date et le débit de pointe.

    Parameters
    ----------
    debits_m3s : pd.Series
        Débits journaliers (m3/s), indexés par date.
    seuil_m3s : float
        Débit au-delà duquel on parle de crue (m3/s).
    duree_min_entre_crues_j : int
        Nombre minimal de jours entre deux crues distinctes (jours).

    Returns
    -------
    crues : pd.DataFrame
        Une ligne par crue, colonnes "date" (datetime, jour de la pointe),
        "annee" (int) et "debit_pointe_m3s" (float, m3/s).
    """
    # Étape 1 : ne garder que les jours où le débit dépasse le seuil
    # debits_m3s > seuil_m3s donne vrai/faux pour chaque jour,
    # et debits_m3s[...] ne garde que les jours "vrai".
    # dropna() enlève les jours sans mesure.
    depassements = debits_m3s[debits_m3s > seuil_m3s].dropna()

    # Étape 2 : cas particulier, aucune crue détectée
    # On renvoie un tableau vide, mais avec les bonnes colonnes,
    # pour que la suite du programme (et le SG3) ne plante pas.
    if depassements.empty:
        return pd.DataFrame(columns=["date", "annee", "debit_pointe_m3s"])

    # Étape 3 : calculer le nombre de jours entre deux jours de dépassement
    # consécutifs. diff() fait "date suivante - date précédente",
    # .dt.days convertit cet écart en nombre de jours.
    # Exemple : 1 janv., 2 janv., 20 janv. -> écarts : vide, 1, 18
    ecarts_j = depassements.index.to_series().diff().dt.days

    # Étape 4 : repérer le début de chaque nouvelle crue
    # Un écart >= durée minimale signifie "nouvelle crue" (vrai).
    # cumsum() additionne les vrai (vrai = 1) au fil des jours :
    # on obtient un numéro de crue pour chaque jour (0, 0, 0, 1, 1, 2...).
    numero_crue = (ecarts_j >= duree_min_entre_crues_j).cumsum()

    # Étape 5 : regrouper les jours de dépassement par numéro de crue
    groupes = depassements.groupby(numero_crue.values)

    # Étape 6 : pour chaque crue, relever la date et la valeur de la pointe
    # idxmax() = date du débit le plus élevé du groupe
    # max() = valeur de ce débit
    crues = pd.DataFrame({
        "date": groupes.idxmax(),
        "debit_pointe_m3s": groupes.max(),
    }).reset_index(drop=True)   # on remet un numérotage simple 0, 1, 2...

    # Étape 7 : ajouter l'année de chaque crue (utile pour le sous-groupe 3,
    # qui fait un merge par station et par année)
    crues["annee"] = crues["date"].dt.year

    # Étape 8 : renvoyer les colonnes dans l'ordre annoncé dans la docstring
    return crues[["date", "annee", "debit_pointe_m3s"]]


def calculer_vcn10(debits_m3s: pd.Series) -> pd.DataFrame:
    """Calcule l'indicateur d'étiage VCN10 de chaque année.

    Pour chaque année, calcule la moyenne glissante du débit sur 10 jours
    consécutifs, puis garde la valeur minimale.

    Parameters
    ----------
    debits_m3s : pd.Series
        Débits journaliers (m3/s), indexés par date.

    Returns
    -------
    vcn10 : pd.DataFrame
        Une ligne par année, colonnes "annee" (int) et "vcn10_m3s"
        (float, m3/s).
    """
    # Étape 1 : trier par date et rendre la série "continue"
    # asfreq("D") ajoute une ligne (valeur vide) pour chaque jour manquant.
    # Ainsi, 10 lignes consécutives = vraiment 10 jours consécutifs.
    debits_continus = debits_m3s.sort_index().asfreq("D")

    # Étape 2 : moyenne glissante sur 10 jours
    # Pour chaque jour, rolling(window=10).mean() fait la moyenne de ce jour
    # et des 9 jours précédents. Si un jour de la fenêtre est vide,
    # le résultat est vide (on évite de calculer avec des données incomplètes).
    moyenne_10j = debits_continus.rolling(window=10).mean()

    # Étape 3 : garder le minimum de ces moyennes pour chaque année
    # groupby(...index.year) regroupe les jours par année,
    # min() prend la plus petite moyenne sur 10 jours de l'année.
    vcn10_par_annee = moyenne_10j.groupby(moyenne_10j.index.year).min()

    # Étape 4 : supprimer les années sans aucune fenêtre complète
    vcn10_par_annee = vcn10_par_annee.dropna()

    # Étape 5 : mettre en forme le tableau final (colonnes annee et vcn10_m3s)
    # rename_axis donne un nom à l'index, reset_index le transforme en colonne.
    vcn10 = vcn10_par_annee.rename_axis("annee").reset_index(name="vcn10_m3s")

    return vcn10



def extraire_mes_station(chemin_fichier_naiades: str, code_station: str,
                         taille_morceau_lignes: int) -> pd.DataFrame:
    """Extrait les analyses de MES d'une station depuis le gros fichier Naïades.

    Lit le fichier par morceaux (option chunksize de pandas.read_csv),
    ne garde que la station et le paramètre MES, et les concatène.

    Parameters
    ----------
    chemin_fichier_naiades : str
        Chemin du CSV Naïades physico-chimie.
    code_station : str
        Code de la station de qualité de l'eau.
    taille_morceau_lignes : int
        Nombre de lignes lues à chaque morceau (lignes).

    Returns
    -------
    mes : pd.DataFrame
        Une ligne par analyse, colonnes "station" (str), "date" (datetime)
        et "concentration_mgl" (float, mg/L).
    """
    # Étape 1 : noms des colonnes du fichier Naïades et code du paramètre MES
    # ATTENTION : à vérifier dans TON fichier (voir la remarque plus bas).
    col_station = "CdStationMesureEauxSurface"
    col_date = "DatePrelevement"
    col_parametre = "CdParametre"
    col_resultat = "RsAna"
    code_parametre_mes = "1305"     # code SANDRE des matières en suspension

    # Étape 2 : lire le fichier morceau par morceau
    # chunksize = nombre de lignes par morceau : pandas ne charge jamais
    # tout le fichier en mémoire. usecols = on ne lit que les 4 colonnes utiles.
    # dtype=str = tout est lu comme du texte, pour éviter les mauvaises surprises.
    morceaux = pd.read_csv(chemin_fichier_naiades, sep=";", dtype=str,
                           chunksize=taille_morceau_lignes,
                           usecols=[col_station, col_date,
                                    col_parametre, col_resultat])

    # Étape 3 : dans chaque morceau, ne garder que notre station ET les MES
    lignes_gardees = []
    for morceau in morceaux:
        filtre = ((morceau[col_station] == code_station)
                  & (morceau[col_parametre] == code_parametre_mes))
        lignes_gardees.append(morceau[filtre])

    # Étape 4 : recoller les morceaux filtrés en un seul tableau
    brut = pd.concat(lignes_gardees)

    # Étape 5 : cas particulier, aucune analyse trouvée
    if brut.empty:
        return pd.DataFrame(columns=["station", "date", "concentration_mgl"])

    # Étape 6 : convertir les types et renommer les colonnes
    # - la date (texte) devient une vraie date (errors="coerce" : date invalide = vide)
    # - le résultat (texte, parfois avec une virgule "12,5") devient un nombre
    mes = pd.DataFrame({
        "station": brut[col_station],
        "date": pd.to_datetime(brut[col_date], errors="coerce"),
        "concentration_mgl": pd.to_numeric(
            brut[col_resultat].str.replace(",", "."), errors="coerce"),
    })

    # Étape 7 : supprimer les lignes incomplètes, trier par date, renuméroter
    mes = mes.dropna().sort_values("date").reset_index(drop=True)

    return mes


def associer_mes_debit(mes: pd.DataFrame, debits_m3s: pd.Series) -> pd.DataFrame:
    """Associe à chaque concentration de MES le débit du jour.

    Joint les analyses de MES et les débits sur la date, et supprime les
    analyses sans débit correspondant.

    Parameters
    ----------
    mes : pd.DataFrame
        Analyses de MES, colonnes "station", "date" et
        "concentration_mgl" (mg/L).
    debits_m3s : pd.Series
        Débits journaliers (m3/s), indexés par date.

    Returns
    -------
    mes_debit : pd.DataFrame
        Colonnes "station", "date", "concentration_mgl" (mg/L) et
        "debit_m3s" (m3/s).
    """
    # Étape 1 : transformer la série de débits en tableau à 2 colonnes
    # (date, debit_m3s), pour pouvoir la joindre au tableau des MES.
    debits = debits_m3s.rename("debit_m3s").rename_axis("date").reset_index()

    # Étape 2 : copier les MES (pour ne pas modifier le tableau d'origine)
    # et enlever l'heure des dates : un prélèvement du 5 mars à 14h30
    # doit tomber sur le débit du 5 mars (minuit).
    mes_dates = mes.copy()
    mes_dates["date"] = pd.to_datetime(mes_dates["date"]).dt.normalize()

    # Étape 3 : joindre les deux tableaux sur la colonne "date"
    # how="left" : on garde toutes les analyses de MES,
    # avec un débit vide quand il n'y a pas de mesure ce jour-là.
    fusion = mes_dates.merge(debits, on="date", how="left")

    # Étape 4 : supprimer les analyses sans débit correspondant
    fusion = fusion.dropna(subset=["debit_m3s"])

    # Étape 5 : colonnes dans l'ordre annoncé, et renumérotation des lignes
    mes_debit = fusion[["station", "date", "concentration_mgl",
                        "debit_m3s"]].reset_index(drop=True)

    return mes_debit