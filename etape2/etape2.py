"""Étape 2 : traitement ou analyse des données.

Ce fichier enchaîne les tâches du sous-groupe 2.
Renommez tache1.py, tache2.py, tache3.py selon ce qu'ils font,
et mettez à jour les imports ci-dessous.
"""
import math
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.dates as mdates


from .tache1 import charger_debits_station, calculer_periode_couverture, tracer_chronique_debits, calculer_debit_specifique, calculer_regime_mensuel
from .tache2 import detecter_crues, calculer_vcn10, extraire_mes_station, associer_mes_debit
from .tache3 import ajuster_loi_puissance, calculer_flux_annuel, exporter_mes_csv, tracer_relation_mes_debit, assembler_indicateurs_station, comparer_vallees


def etape2_main(donnees):
    """Exécute l'étape 2 et renvoie les résultats sous forme de dictionnaire."""
    print("Exécution de l'étape 2...")
    
    def charger_debits_station(chemin_fichier) -> pd.Series:
        """Charge la chronique de débits journaliers d'une station.

        Lit le fichier Excel, garde la station demandée et supprime
        les valeurs aberrantes comme les débits négatifs. On a donc les débits moyens quotidiens.
        
        Parameters
        ----------
        chemin_fichier : str
            Chemin du fichier de débits (CSV HydroPortail).
        code_station : str
            Appellation de la station (avec des nombres généralement).
            
        Returns
        -------
        debits_m3s : pd.Series
            Débits moyens journaliers en m3/s associés à leurs dates.

       
       """
        Q_sans_traitement = pd.read_csv(chemin_fichier, sep= ";", usecols=["Debit (m3/s)", "Date"])
       
        colonne_debit = "Debit (m3/s)"
       
            # On enlève les valeurs négatives:
        Q=Q_sans_traitement[Q_sans_traitement[colonne_debit] > 0]
       
        debits_m3s = pd.Series(Q[colonne_debit].values, index=Q["Date"])
      
        return debits_m3s
           


    def calculer_periode_couverture(debits_m3s) -> dict:
        """Calcul de la période couverte lors d'une mesure de débits.

        Donne la première et la dernière date de mesure ainsi que la part
        de jours où il n'y a pas eu de mesure entre les deux.

        Parameters
        ----------
        debits_m3s : pd.Series
            Débits journaliers (m3/s) indexés par date.

        Returns
        -------
        couverture : dict
            Indications du début de la mesure ("debut" avec pd.Timestamp) et de la fin ("fin" avec pd.Timestamp),
            du nombre de jours sans mesure ("n_jours" (int)) et du pourcentage de jours durant lesquels il n'y a pas eu de mesure ("part_manquante" (float entre 0 et 1)).
        """
        
        
        mesures = debits_m3s.dropna()
        
        # Dates de mesure (sans heure, sans doublon)
        dates_mesurees = pd.DatetimeIndex(mesures.index).normalize().unique()
        
        debut = dates_mesurees.min()
        fin = dates_mesurees.max()

        # Nombre de jours calendaires entre le début et la fin (inclus)
        n_jours_total = (fin - debut).days + 1

        # Jours sans mesure = jours de la période - jours avec mesure
        n_jours_sans_mesure = n_jours_total - len(dates_mesurees)
        part_manquante = n_jours_sans_mesure / n_jours_total
        
       
        return {
            "debut": debut,
            "fin": fin,
            "n_jours_sans_mesure": int(n_jours_sans_mesure),
            "part_manquante": float(part_manquante),
            }



    def tracer_chronique_debits(debits_m3s, chemin_figure, code_station) -> None:
        """Trace la variation des mesures de débits journaliers d'une station au cours du temps.

        Enregistrement de la figure dans un fichier image (png).
        

        Parameters
        ----------
        debits_m3s : pd.Series
            Débits journaliers (m3/s) associés à leurs dates.
        code_station : str
            Code de la station (titre de la figure ?)
        chemin_figure : str
            Chemin du fichier image de sortie, c'est-à-dire là où sera stockée l'image.

        Returns
        -------
        None
        """
        
        ########fig, ax = plt.subplots(figsize=(12, 5))

        # Les NaN créent des "trous" dans la courbe : les jours sans mesure ne sont donc pas reliés
        #######ax.plot(debits_m3s.index, debits_m3s.values, linewidth=0.8)

        ######ax.set_title(f"Chronique des débits journaliers - Station {code_station}")
        #####ax.set_xlabel("Date")
        ####ax.set_ylabel("Débit (m³/s)")
        ###ax.grid(True, alpha=0.3)
        
        ##ax.xaxis.set_major_locator(mdates.MonthLocator(interval=3))
        #ax.xaxis.set_major_formatter(mdates.DateFormatter("%m/%Y"))
        

        #fig.autofmt_xdate()  # incline les dates pour les rendre lisibles
        ##fig.tight_layout()

        #fig.savefig(chemin_figure, dpi=150)
        
        
        intervalle_mois = 6
        
        debits = debits_m3s.copy()
        debits.index = pd.to_datetime(debits.index, utc=True).tz_localize(None)
        debits = debits.sort_index()

        fig, ax = plt.subplots(figsize=(14, 5))
        ax.plot(debits.index, debits.values, linewidth=0.6)

        ax.set_title(f"Chronique des débits journaliers - Station {code_station}")
        ax.set_xlabel("Date (MM/AAAA)")
        ax.set_ylabel("Débit (m³/s)")
        ax.grid(True, alpha=0.3)

        # Graduations au 1er janvier et 1er juillet (si intervalle = 6), format MM/AAAA
        ax.xaxis.set_major_locator(mdates.MonthLocator(interval=intervalle_mois))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%m/%Y"))
        ax.xaxis.set_minor_locator(mdates.MonthLocator())  # petits traits mensuels

        for label in ax.get_xticklabels():
            label.set_rotation(45)
            label.set_ha("right")

        fig.tight_layout()
        fig.savefig(chemin_figure, dpi=150)
        plt.show()
        plt.close(fig)

        return
        




    def calculer_debit_specifique(debits_m3s, surface_bassin_km2) -> pd.Series:
        # ¨Plutôt mettre en argument le chemin du fichier Debits_station_.... avec la surface des bassins versants dedans?
        """Convertit des débits en débits spécifiques.

        Divise le débit par la surface du bassin versant pour pouvoir comparer
        des bassins de tailles différentes.

        Parameters
        ----------
        debits_m3s : pd.Series
            Débits journaliers en m3/s associés aux dates.
        surface_bassin_km2 : float
            Surface du bassin versant de la station en km2.

        Returns
        -------
        debits_specifiques_lskm2 : pd.Series
            Débits spécifiques journaliers associés aux dates.
        """
        
        
        # 1 m3/s = 1000 L/s, donc : (m3/s * 1000) / km2 = L/s/km2
        debits_specifiques_lskm2 = pd.Series(
        data=debits_m3s.values * 1000 / surface_bassin_km2,
        index=debits_m3s.index,
        name="debit_specifique_lskm2",)

        return debits_specifiques_lskm2
        
        
        



    def calculer_regime_mensuel(debits_specifiques_lskm2: pd.Series) -> pd.Series:
        """Calcule le régime mensuel moyen d'une station.

        Fait la moyenne des débits spécifiques de tous les mois de janvier, février...

        Parameters
        ----------
        debits_specifiques_lskm2 : pd.Series
            Débits spécifiques journaliers en L/s/km2 associés aux dates.

        Returns
        -------
        regime_mensuel_lskm2 : pd.Series
            Débit spécifique moyen en L/s/km2 indexé au numéro de mois (janvier=1, février=2...).
        """
        
        mois = debits_specifiques_lskm2.index.month
        regime_mensuel_lskm2 = debits_specifiques_lskm2.groupby(mois).mean()
        regime_mensuel_lskm2.index.name = "mois"
        
        

        return regime_mensuel_lskm2.rename("regime_mensuel_lskm2")
    
    
    
    
    # TACHE 2
    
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
    
    
    
    
    
    # Tâche 3:
        
        # %% 1. Ajustement de la loi C = a * Q**b
    def ajuster_loi_puissance(debits_m3s: np.ndarray,
                          concentrations_mgl: np.ndarray) -> dict:
    """Ajuste la loi C = a * Q**b entre concentration en MES et debit.

    Fait une regression lineaire sur les logarithmes (numpy.polyfit) :
    log(C) = log(a) + b * log(Q).

    Parameters
    ----------
    debits_m3s : np.ndarray
        Debits du jour associes aux analyses (m3/s), strictement positifs.
    concentrations_mgl : np.ndarray
        Concentrations de MES (mg/L), strictement positives, meme taille
        que debits_m3s.

    Returns
    -------
    parametres : dict
        Cles "a" (float, coefficient en mg/L pour Q en m3/s), "b"
        (float, sans unite) et "r2" (float, qualite de l'ajustement).
    """
    q = np.asarray(debits_m3s, dtype=float)             # convertit l'entree en tableau numpy de flottants
    c = np.asarray(concentrations_mgl, dtype=float)     # idem pour les concentrations
    # Le log n'existe que pour des valeurs > 0 : on garde les couples valides.
    masque = (q > 0) & (c > 0) & np.isfinite(q) & np.isfinite(c)  # True si le couple (Q, C) est exploitable
    q, c = q[masque], c[masque]                         # on ne garde que les couples valides
    if len(q) < 3:                                      # moins de 3 points : l'ajustement n'a pas de sens
        raise ValueError("Pas assez de couples (debit, MES) valides pour ajuster la loi.")
    log_q = np.log(q)                                   # logarithme neperien des debits
    log_c = np.log(c)                                   # logarithme neperien des concentrations
    b, log_a = np.polyfit(log_q, log_c, 1)              # droite log_c = b*log_q + log_a (degre 1) : renvoie pente puis ordonnee
    log_c_pred = log_a + b * log_q                      # valeurs de log(C) predites par la droite
    ss_res = np.sum((log_c - log_c_pred) ** 2)          # somme des carres des residus (ce que la droite n'explique pas)
    ss_tot = np.sum((log_c - log_c.mean()) ** 2)        # variance totale de log(C) autour de sa moyenne
    r2 = 1 - ss_res / ss_tot if ss_tot > 0 else float("nan")  # R2 = part de variance expliquee (nan si tous les C sont egaux)
    return {"a": float(np.exp(log_a)),                  # a = exp(ordonnee a l'origine), pour revenir hors logarithme
            "b": float(b),                              # b = pente de la droite en echelle log-log
            "r2": float(r2)}                            # qualite de l'ajustement (R2 calcule sur les logs)


# %% 2. Flux annuel de sediments en suspension
    def calculer_flux_annuel(debits_m3s: pd.Series, a: float, b: float,
                         surface_bassin_km2: float) -> pd.DataFrame:
    """Calcule le flux annuel de sediments en suspension.

    Estime la concentration de chaque jour avec C = a * Q**b, en deduit
    le flux journalier (C * Q) puis le somme sur chaque annee.

    Parameters
    ----------
    debits_m3s : pd.Series
        Debits journaliers (m3/s), indexes par date.
    a : float
        Coefficient de la loi C = a * Q**b (mg/L pour Q en m3/s).
    b : float
        Exposant de la loi (sans unite).
    surface_bassin_km2 : float
        Surface du bassin versant (km2).

    Returns
    -------
    flux : pd.DataFrame
        Une ligne par annee, colonnes "annee" (int), "flux_t_an" (float,
        t/an) et "flux_t_an_km2" (float, t/an/km2).
    """
    q = debits_m3s.dropna().astype(float)               # retire les jours sans mesure
    q.index = pd.to_datetime(q.index)                   # s'assure que l'index est bien de type date
    q = q[q >= 0]                                       # un debit negatif est une erreur : on l'ecarte
    # Unites : 1 mg/L = 1 g/m3, donc C (g/m3) * Q (m3/s) = flux en g/s.
    # Un jour = 86400 s, et 1 t = 1 000 000 g.
    flux_jour_t = a * q ** b * q * 86400 / 1e6          # flux de chaque jour en tonnes : C * Q * duree / conversion
    flux_an_t = flux_jour_t.groupby(q.index.year).sum() # somme des flux journaliers pour chaque annee
    flux = pd.DataFrame({"annee": flux_an_t.index.astype(int),         # annee (entier)
                         "flux_t_an": flux_an_t.to_numpy(),            # flux annuel (t/an)
                         "flux_t_an_km2": flux_an_t.to_numpy() / surface_bassin_km2})  # flux specifique (t/an/km2)
    return flux.reset_index(drop=True)                  # numerotation propre des lignes 0, 1, 2...


# %% 3. Export CSV des MES
def exporter_mes_csv(mes: pd.DataFrame, chemin_csv: str) -> None:
    """Enregistre les analyses de MES d'une station dans un fichier CSV.

    Parameters
    ----------
    mes : pd.DataFrame
        Colonnes "station" (str), "date" (datetime) et
        "concentration_mgl" (float, mg/L).
    chemin_csv : str
        Chemin du fichier CSV de sortie.

    Returns
    -------
    None
    """
    sortie = mes[["station", "date", "concentration_mgl"]].copy()   # ne garde que les 3 colonnes du contrat (copie pour ne pas modifier l'original)
    sortie["date"] = pd.to_datetime(sortie["date"]).dt.strftime("%Y-%m-%d")  # dates au format AAAA-MM-JJ
    # Contrat a valider avec le SG3 : separateur ";", decimale ".", encodage UTF-8, avec en-tete.
    sortie.to_csv(chemin_csv, sep=";", decimal=".", encoding="utf-8", index=False)  # index=False : pas de colonne de numeros de ligne


# %% 4. Figure concentration / debit
def tracer_relation_mes_debit(mes_debit: pd.DataFrame, a: float, b: float,
                              nom_vallee: str, chemin_figure: str) -> None:
    """Trace la relation concentration en MES / debit en echelles log.

    Affiche le nuage de points (debit, concentration) et la courbe
    ajustee C = a * Q**b, avec des axes logarithmiques.

    Parameters
    ----------
    mes_debit : pd.DataFrame
        Colonnes "debit_m3s" (m3/s) et "concentration_mgl" (mg/L).
    a : float
        Coefficient de la loi C = a * Q**b (mg/L pour Q en m3/s).
    b : float
        Exposant de la loi (sans unite).
    nom_vallee : str
        Nom de la vallee, utilise dans le titre.
    chemin_figure : str
        Chemin du fichier image de sortie (PNG).

    Returns
    -------
    None
    """
    d = mes_debit[(mes_debit["debit_m3s"] > 0) & (mes_debit["concentration_mgl"] > 0)]  # echelle log : valeurs > 0 uniquement
    fig, ax = plt.subplots(figsize=(6, 5))              # cree la figure et son unique graphique
    ax.scatter(d["debit_m3s"], d["concentration_mgl"],  # nuage de points : x = debit, y = concentration
               s=15, alpha=0.6, label="analyses")       # petits points semi-transparents
    q_courbe = np.logspace(np.log10(d["debit_m3s"].min()),  # 100 debits regulierement espaces en echelle log,
                           np.log10(d["debit_m3s"].max()), 100)  # du plus petit au plus grand debit observe
    ax.plot(q_courbe, a * q_courbe ** b, color="red",   # courbe de la loi ajustee C = a * Q**b
            label=f"C = {a:.2f} Q^{b:.2f}")             # legende avec les valeurs de a et b
    ax.set_xscale("log")                                # axe des x logarithmique
    ax.set_yscale("log")                                # axe des y logarithmique
    ax.set_xlabel("Debit (m3/s)")                       # titre de l'axe x avec l'unite
    ax.set_ylabel("Concentration en MES (mg/L)")        # titre de l'axe y avec l'unite
    ax.set_title(f"MES et debit - {nom_vallee}")        # titre avec le nom de la vallee
    ax.grid(which="both", alpha=0.3)                    # quadrillage leger
    ax.legend()                                         # affiche la legende
    fig.tight_layout()                                  # ajuste les marges pour que rien ne soit coupe
    fig.savefig(chemin_figure, dpi=150)                 # enregistre l'image en PNG
    plt.close(fig)                                      # libere la memoire (utile si on trace beaucoup de figures)


# %% 5. Indicateurs annuels d'une station
def assembler_indicateurs_station(code_station: str, vallee: str,
                                  crues: pd.DataFrame, vcn10: pd.DataFrame,
                                  flux: pd.DataFrame) -> pd.DataFrame:
    """Assemble les indicateurs hydrologiques d'une station, par annee.

    Regroupe le nombre de crues, le debit de pointe maximal, le VCN10 et
    le flux de MES de chaque annee, dans le format attendu par le
    sous-groupe 3 (jointure par station et annee).

    Hypotheses sur les entrees (a verifier avec detecter_crues et calculer_vcn10) :
    crues a les colonnes "date" et "debit_pointe_m3s" ; vcn10 a "annee" et
    "vcn10_m3s" ; flux a "annee" et "flux_t_an_km2".

    Parameters
    ----------
    code_station : str
        Code de la station hydrometrique.
    vallee : str
        Nom de la vallee de la station.
    crues : pd.DataFrame
        Tableau des crues (sortie de detecter_crues).
    vcn10 : pd.DataFrame
        VCN10 par annee (sortie de calculer_vcn10).
    flux : pd.DataFrame
        Flux de MES par annee (sortie de calculer_flux_annuel).

    Returns
    -------
    indicateurs : pd.DataFrame
        Une ligne par annee, colonnes "station", "vallee", "annee",
        "n_crues" (int), "pointe_max_m3s" (m3/s), "vcn10_m3s" (m3/s),
        "flux_t_an_km2" (t/an/km2).
    """
    annee_crue = pd.to_datetime(crues["date"]).dt.year  # annee de chaque crue, extraite de sa date
    crues_an = (crues.assign(annee=annee_crue)          # ajoute la colonne annee (sans modifier le tableau d'origine)
                .groupby("annee")                       # regroupe les crues par annee
                .agg(n_crues=("debit_pointe_m3s", "size"),          # nombre de crues de l'annee
                     pointe_max_m3s=("debit_pointe_m3s", "max"))    # plus forte pointe de l'annee
                .reset_index())                         # "annee" redevient une colonne normale
    res = (vcn10[["annee", "vcn10_m3s"]]                # part du tableau des VCN10...
           .merge(flux[["annee", "flux_t_an_km2"]], on="annee", how="outer")   # ...ajoute les flux de MES (outer : garde toutes les annees)
           .merge(crues_an, on="annee", how="outer"))   # ...ajoute les crues
    res["n_crues"] = res["n_crues"].fillna(0).astype(int)   # une annee sans crue detectee = 0 crue (et non "inconnu")
    res.insert(0, "station", code_station)              # ajoute la colonne station en 1re position
    res.insert(1, "vallee", vallee)                     # ajoute la colonne vallee en 2e position
    res = res.sort_values("annee").reset_index(drop=True)   # tri chronologique et numerotation propre
    return res[["station", "vallee", "annee", "n_crues",    # ordre exact des colonnes du contrat
                "pointe_max_m3s", "vcn10_m3s", "flux_t_an_km2"]]


# %% 6. Comparaison des vallees
def comparer_vallees(indicateurs: pd.DataFrame) -> pd.DataFrame:
    """Compare les deux vallees sur les indicateurs hydrologiques.

    Calcule, par vallee, la moyenne et l'ecart-type des indicateurs
    (crues, VCN10, flux de MES).

    Parameters
    ----------
    indicateurs : pd.DataFrame
        Indicateurs de toutes les stations (sortie de
        assembler_indicateurs_station, concatenee), colonne "vallee"
        incluse.

    Returns
    -------
    synthese : pd.DataFrame
        Une ligne par vallee, avec la moyenne et l'ecart-type de chaque
        indicateur (unites des colonnes d'entree).
    """
    colonnes = ["n_crues", "pointe_max_m3s", "vcn10_m3s", "flux_t_an_km2"]  # indicateurs a comparer
    synthese = indicateurs.groupby("vallee")[colonnes].agg(["mean", "std"])  # moyenne et ecart-type par vallee
    synthese.columns = [f"{col}_{'moy' if stat == 'mean' else 'std'}"        # aplatit les noms de colonnes :
                        for col, stat in synthese.columns]                   # ("vcn10_m3s", "mean") -> "vcn10_m3s_moy"
    return synthese.reset_index()                       # "vallee" redevient une colonne normale


# %% Tests sur donnees inventees (reponse connue a la main)
if __name__ == "__main__":
    # Test 1 : donnees parfaites C = 10 * Q**0.5 -> on doit retrouver a=10, b=0.5, r2=1
    q_test = np.array([1.0, 2.0, 4.0, 8.0])
    p = ajuster_loi_puissance(q_test, 10 * q_test ** 0.5)
    assert abs(p["a"] - 10) < 1e-6 and abs(p["b"] - 0.5) < 1e-6 and abs(p["r2"] - 1) < 1e-9

    # Test 2 : 365 jours a Q = 1 m3/s, C = 10 mg/L constante (a=10, b=0), bassin de 100 km2
    # flux = 10 g/m3 * 1 m3/s * 86400 s * 365 j / 1e6 = 315.36 t ; /100 km2 = 3.1536 t/km2
    serie = pd.Series(1.0, index=pd.date_range("2023-01-01", periods=365))
    f = calculer_flux_annuel(serie, a=10, b=0, surface_bassin_km2=100)
    assert abs(f.loc[0, "flux_t_an"] - 315.36) < 1e-6
    assert abs(f.loc[0, "flux_t_an_km2"] - 3.1536) < 1e-6

    # Test 3 : 2 crues en 2020 (max 80), 1 en 2021, aucune en 2022
    crues_t = pd.DataFrame({"date": ["2020-03-01", "2020-05-01", "2021-01-01"],
                            "debit_pointe_m3s": [50.0, 80.0, 40.0]})
    vcn_t = pd.DataFrame({"annee": [2020, 2021, 2022], "vcn10_m3s": [2.0, 1.5, 1.0]})
    flux_t = pd.DataFrame({"annee": [2020, 2021, 2022], "flux_t_an_km2": [3.0, 2.0, 1.0]})
    ind = assembler_indicateurs_station("Q0000000", "Ossau", crues_t, vcn_t, flux_t)
    assert list(ind["n_crues"]) == [2, 1, 0] and ind.loc[0, "pointe_max_m3s"] == 80.0
    print(comparer_vallees(ind))
    print("Tests OK")
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    

    debits_m3s_6142920 = charger_debits_station("H:\\TD_info\\donnees\\Fichiers_Excel\\Debits\\Debits_station_6142920.csv")
    debits_m3s_7242520 = charger_debits_station("H:\\TD_info\\donnees\\Fichiers_Excel\\Debits\\Debits_station_7242520.csv")
    debits_m3s_6142920.index = pd.to_datetime(debits_m3s_6142920.index)
    debits_m3s_7242520.index = pd.to_datetime(debits_m3s_7242520.index)
    
    seuil_m3s= 15
    duree_min_entre_crues_j=2
    crue = detecter_crues(debits_m3s_6142920, seuil_m3s, duree_min_entre_crues_j)
    print("crue", crue)
    
    
    calculer_periode_couverture(debits_m3s_6142920)
    
    tracer_chronique_debits(debits_m3s_6142920, "H:\\TD_info\\donnees\\Figures\\Figures_variations_debits_temps{code_station}", "6142920")
    debits_specifiques_lskm2_6142920 = calculer_debit_specifique(debits_m3s_6142920, 418)
    
    regime_mensuel_lskm2 = calculer_regime_mensuel(debits_specifiques_lskm2_6142920)
    
    detecter_crues(debits_m3s_6142920, seuil_m3s, duree_min_entre_crues_j)
    
    calculer_vcn10(debits_m3s_6142920)
    
    

    ajuster_loi_puissance(debits_m3s_6142920, mes_debit[concentrations_mgl])
    
    
    return dict()