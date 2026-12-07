# Clara


def tracer_comparaison_stations(debits_specifiques_par_station: dict,
                                chemin_figure: str) -> None:
    """Trace la comparaison des stations en débit spécifique.

    Superpose le régime mensuel moyen de chaque station pour comparer les
    deux vallées.

    Parameters
    ----------
    debits_specifiques_par_station : dict
        Clés : codes de station (str). Valeurs : régimes mensuels
        (pd.Series, L/s/km2, indexés par mois de 1 à 12).
    chemin_figure : str
        Chemin du fichier image de sortie (PNG).

    Returns
    -------
    None
    """
    pass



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
    pass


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
    pass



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
    pass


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
    pass