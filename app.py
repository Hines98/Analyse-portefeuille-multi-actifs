import streamlit as st
import pandas as pd
import plotly.express as px
import numpy as np
from pathlib import Path
import plotly.graph_objects as go


st.set_page_config(page_title="Suivi portefeuille multi-actifs", layout="wide")


# Chargement des données
prix = pd.read_csv("data/prix_eur.csv", index_col="Date", parse_dates=True)


# Noms des actifs 
noms_actifs = {
    "SPY": "S&P 500",
    "QQQ": "Nasdaq-100",
    "XIU.TO": "S&P/TSX 60",
    "TLT": "Treasuries US 20 ans+",
    "GLD": "Or physique",
    "KO": "Coca-Cola",
    "IWM": "Russell 2000",
    "SHY": "Treasuries US 1-3 ans",
    "TIP": "Treasuries US indexées sur l'inflation",
    "XRE.TO": "Immobilier coté canadien",
}


# Choix de la période
date_min = prix.index.min().date()
date_max = prix.index.max().date()

periode = st.sidebar.slider("Période", min_value=date_min, max_value=date_max,
                            value=(date_min, date_max), format="DD/MM/YYYY")

prix = prix.loc[str(periode[0]):str(periode[1])]

rendements = prix.pct_change().dropna()


# Répartitions du portefeuille
repartitions = {
    "Équipondéré": {a: 0.10 for a in prix.columns},
    "Obligations renforcées": {"SPY": 0.10, "QQQ": 0.05, "IWM": 0.05, "KO": 0.05,
            "XIU.TO": 0.10, "XRE.TO": 0.10, "TLT": 0.20, "SHY": 0.15, "TIP": 0.15, "GLD": 0.05},
    "Actions renforcées": {"SPY": 0.30, "QQQ": 0.20, "IWM": 0.05, "XIU.TO": 0.10, "KO": 0.05,
                  "TLT": 0.05, "SHY": 0.05, "TIP": 0.05, "GLD": 0.05, "XRE.TO": 0.10},
}

# Format colonne 
FORMAT_STATS = {
    "Rendement annualisé": "{:.2%}",
    "Volatilité annualisée": "{:.2%}",
    "Perte maximale": "{:.2%}",
}


def euros(x):
    """Montant en euros avec espaces : 1 234 €."""
    return f"{x:,.0f} €".replace(",", " ")


# Réglages du panneau de gauche
capital = st.sidebar.number_input("Capital de départ (€)", value=1000, step=100)

mode = st.sidebar.radio("Construction du portefeuille",
                        ["Répartitions prédéfinies", "Choix des actifs"])

if mode == "Répartitions prédéfinies":
    choix = st.sidebar.multiselect("Répartitions à comparer",
                                   list(repartitions.keys()),
                                   default=list(repartitions.keys()))
    portefeuilles = {nom: repartitions[nom] for nom in choix}

else:
    actifs = st.sidebar.multiselect("Actifs du portefeuille",
                                    list(prix.columns),
                                    default=list(prix.columns),
                                    format_func=lambda t: noms_actifs[t])
    if not actifs:
        st.warning("Choisissez au moins un actif.")
        st.stop()

    st.sidebar.write("Poids de chaque actif (%)")
    zone_total = st.sidebar.empty()

    base = 100 // len(actifs)
    reste = 100 - base * len(actifs)

    poids_saisis = {}
    for i, a in enumerate(actifs):
        defaut = base + 1 if i < reste else base 
        poids_saisis[a] = st.sidebar.number_input(noms_actifs[a], min_value=0, max_value=100,
                                                  value=defaut, step=1)

    total = sum(poids_saisis.values())
    if total == 0:
        zone_total.error("Le total des poids ne peut pas être nul.")
        st.stop()

    if total == 100:
        zone_total.success("Total : 100 %")
    else:
        zone_total.warning(f"Total : {total} %. Les poids sont ramenés à 100 %.")

    poids_perso = {a: p / total for a, p in poids_saisis.items()}
    portefeuilles = {"Personnalisé": poids_perso}

if not portefeuilles:
    st.warning("Choisissez au moins une répartition.")
    st.stop()


# Calcul de la valeur du portefeuille
valeurs_ptf = pd.DataFrame()
rendements_ptf = pd.DataFrame()

for nom, poids in portefeuilles.items():
    rendements_ptf[nom] = (rendements * pd.Series(poids)).sum(axis=1)
    valeurs_ptf[nom] = capital * (1 + rendements_ptf[nom]).cumprod()

valeurs_ptf.loc[prix.index[0]] = capital
valeurs_ptf = valeurs_ptf.sort_index()


# Commentaires évolution valeur du portefeuille
def commentaire_valeur(valeurs_ptf, capital):
    debut = valeurs_ptf.index[0].strftime("%d/%m/%Y")
    fin = valeurs_ptf.index[-1].strftime("%d/%m/%Y")
    finales = valeurs_ptf.iloc[-1]

    # Un seul portefeuille
    if len(finales) == 1:
        nom = finales.index[0]
        v = finales.iloc[0]
        sens = "gain" if v >= capital else "perte"
        return (f"Investis le {debut} dans le portefeuille **{nom}**, {euros(capital)} "
                f"valent **{euros(v)}** le {fin}, soit un {sens} de {euros(abs(v - capital))} "
                f"({v / capital - 1:+.1%}).")

    # Plusieurs portefeuilles
    finales = finales.sort_values(ascending=False)
    details = ", ".join(f"{euros(v)} pour le portefeuille **{nom}** ({v / capital - 1:+.1%})"
                        for nom, v in finales.items())
    meilleur, moins_bon = finales.index[0], finales.index[-1]
    ecart = finales.iloc[0] - finales.iloc[-1]

    return (f"Investis le {debut}, {euros(capital)} valent le {fin} : {details}. "
            f"Sur cette période, **{meilleur}** termine avec {euros(ecart)} de plus que "
            f"**{moins_bon}**.")


# Calcul des indicateurs
nb_annees = (prix.index[-1] - prix.index[0]).days / 365.25
drawdown_ptf = valeurs_ptf / valeurs_ptf.cummax() - 1
vol_glissante_ptf = rendements_ptf.rolling(21).std() * np.sqrt(252)

    # portefeuille
stats_ptf = pd.DataFrame({
    "Rendement annualisé": (valeurs_ptf.iloc[-1] / capital) ** (1 / nb_annees) - 1,
    "Volatilité annualisée": rendements_ptf.std() * np.sqrt(252),
    "Perte maximale": drawdown_ptf.min(),
    "Date perte maximale": drawdown_ptf.idxmin().dt.date
})

    # actifs
stats_actifs = pd.DataFrame({
    "Rendement annualisé": (prix.iloc[-1] / prix.iloc[0]) ** (1 / nb_annees) - 1,
    "Volatilité annualisée": rendements.std() * np.sqrt(252),
    "Perte maximale": (prix / prix.cummax() - 1).min(),
    "Date perte maximale": (prix / prix.cummax() - 1).idxmin().dt.date
}).rename(index=noms_actifs)

    # Tableau récapitulatif
stats = pd.concat([stats_actifs, stats_ptf])


# Commentaires sur les indicateurs de risque
def commentaire_risque(stats, noms_ptf):
    s = stats.loc[noms_ptf]
    actifs = stats.drop(index=noms_ptf)

    # Un seul portefeuille 
    if len(noms_ptf) == 1:
        nom = noms_ptf[0]
        vol = s.loc[nom, "Volatilité annualisée"]
        nb_plus_volatils = (actifs["Volatilité annualisée"] > vol).sum()
        return (f"Le portefeuille **{nom}** affiche un rendement annualisé de "
                f"{s.loc[nom, 'Rendement annualisé']:.1%}, une volatilité de {vol:.1%} et une "
                f"perte maximale de {s.loc[nom, 'Perte maximale']:.1%}. "
                f"{nb_plus_volatils} actifs sur {len(actifs)} sont plus volatils que lui "
                f"pris seuls.")

    # Comparaison des portefeuilles
    meilleur = s["Rendement annualisé"].idxmax()
    moins_volatil = s["Volatilité annualisée"].idxmin()
    moins_de_perte = s["Perte maximale"].idxmax()

    texte = (f"Sur la période choisie, le portefeuille **{meilleur}** offre le meilleur rendement annualisé "
             f"({s.loc[meilleur, 'Rendement annualisé']:.1%}). Le portefeuille **{moins_volatil}** est le moins "
             f"volatil ({s.loc[moins_volatil, 'Volatilité annualisée']:.1%}) et le portefeuille **{moins_de_perte}** "
             f"a la perte maximale la plus faible ({s.loc[moins_de_perte, 'Perte maximale']:.1%}). ")

    vol_max_ptf = s["Volatilité annualisée"].max()
    nb_plus_volatils = (actifs["Volatilité annualisée"] > vol_max_ptf).sum()
    texte += (f"Même le portefeuille le plus volatil ({vol_max_ptf:.1%}) l'est moins que "
              f"{nb_plus_volatils} des {len(actifs)} actifs pris seuls.")
    return texte


# Simulation du risque
NB_SCENARIOS = 100_000
HORIZON = 252
NIVEAU = 0.995
GRAINE = 42
TAILLE_BLOC = 1_000

@st.cache_data
def bootstrap_vectorise(rend_p, n_scenarios, horizon, v0, graine, taille_bloc=TAILLE_BLOC):
    """Bootstrap historique : jours passés tirés au hasard, par blocs de scénarios."""
    rng = np.random.default_rng(graine)
    rend = rend_p.to_numpy()
    valeurs_finales = np.empty(n_scenarios)
    for debut in range(0, n_scenarios, taille_bloc):
        n = min(taille_bloc, n_scenarios - debut)
        indices = rng.integers(0, len(rend), size=(n, horizon))
        valeurs_finales[debut:debut + n] = v0 * np.prod(1 + rend[indices], axis=1)
    return valeurs_finales

@st.cache_data
def normale_vectorise(rend_a, w, n_scenarios, horizon, v0, graine, taille_bloc=TAILLE_BLOC):
    """Loi normale multivariée : rendements des actifs tirés avec leurs corrélations."""
    rng = np.random.default_rng(graine)
    mu = rend_a.mean().to_numpy()
    cov = rend_a.cov().to_numpy()
    w = np.asarray(w)
    valeurs_finales = np.empty(n_scenarios)
    for debut in range(0, n_scenarios, taille_bloc):
        n = min(taille_bloc, n_scenarios - debut)
        r_actifs = rng.multivariate_normal(mu, cov, size=(n, horizon))
        valeurs_finales[debut:debut + n] = v0 * np.prod(1 + r_actifs @ w, axis=1)
    return valeurs_finales

def var_es(valeurs_finales, v0, niveau=NIVEAU):
    """VaR et ES des pertes V0 - V1, en euros."""
    pertes = v0 - valeurs_finales
    var = np.quantile(pertes, niveau)
    es = pertes[pertes >= var].mean()
    return var, es


# Graphique simulation du risque
COULEURS = {"Bootstrap historique": "#1f77b4", "Loi normale multivariée": "#ff7f0e"}

def graphique_pertes(simulations_ptf, capital):
    """Distribution des pertes à un an pour les deux méthodes, avec VaR et ES."""
    pertes = {m: capital - v for m, v in simulations_ptf.items()}
    toutes = np.concatenate(list(pertes.values()))
    bornes = np.linspace(np.quantile(toutes, 0.0005), np.quantile(toutes, 0.9995), 101)
    centres = (bornes[:-1] + bornes[1:]) / 2

    fig = go.Figure()
    hauteur_max = 0
    for methode, p in pertes.items():
        part = np.histogram(p, bins=bornes)[0] / len(p)
        hauteur_max = max(hauteur_max, part.max())
        if methode == "Bootstrap historique":
            fig.add_trace(go.Bar(x=centres, y=part, name=methode,
                                 marker_color=COULEURS[methode], opacity=0.5))
        else:
            fig.add_trace(go.Scatter(x=centres, y=part, name=methode, mode="lines",
                                     line=dict(color=COULEURS[methode], width=2)))

    # VaR (trait plein) et ES (pointillés)
    for methode, valeurs_fin in simulations_ptf.items():
        var, es = var_es(valeurs_fin, capital)
        for valeur, libelle, style in [(var, "VaR", "solid"), (es, "ES", "dash")]:
            fig.add_trace(go.Scatter(x=[valeur, valeur], y=[0, hauteur_max * 1.05], mode="lines",
                                     line=dict(color=COULEURS[methode], dash=style),
                                     name=f"{libelle} {methode} : {valeur:.0f} €"))

    fig.update_layout(bargap=0, xaxis_title="Perte à un an (€) : négative = gain",
                      yaxis_title="Part des scénarios",
                     legend=dict(orientation="v"))
    fig.update_yaxes(tickformat=".1%")
    return fig


# Commentaires sur la simulation du risque
def commentaire_simulation(nom, simulations_ptf, capital):
    var_b, es_b = var_es(simulations_ptf["Bootstrap historique"], capital)
    var_n, es_n = var_es(simulations_ptf["Loi normale multivariée"], capital)

    texte = (f"Pour {euros(capital)} investis dans le portefeuille **{nom}**, la VaR à 99,5 % "
             f"à un an est de **{euros(var_b)}** ({var_b / capital:.1%} du capital) avec le "
             f"bootstrap historique : dans 99,5 % des scénarios, la perte ne dépasse pas ce "
             f"montant. Dans les 0,5 % de pires scénarios, elle atteint en moyenne "
             f"**{euros(es_b)}** (Expected Shortfall). ")

    ecart = (var_n - var_b) / var_b
    if abs(ecart) < 0.05:
        texte += (f"La loi normale multivariée donne des résultats très proches "
                  f"(VaR de {euros(var_n)}, ES de {euros(es_n)}) : avec 252 jours tirés "
                  f"indépendamment, la perte annuelle se rapproche d'une loi normale, "
                  f"quelle que soit la méthode.")
    else:
        sens = "plus faible" if ecart < 0 else "plus élevée"
        texte += (f"La loi normale multivariée donne une VaR nettement {sens} "
                  f"({euros(var_n)}, soit un écart de {abs(ecart):.0%}) et une ES de "
                  f"{euros(es_n)}. Les deux méthodes divergent sur ce portefeuille et "
                  f"cette période : la VaR dépend ici fortement de l'hypothèse retenue.")
    return texte


# ============ PAGE 0 : ACCUEIL ===========
def page_accueil():
    st.title("Suivi d'un portefeuille multi-actifs")

    st.markdown(f"""
Ce tableau de bord accompagne un **investisseur européen** qui souhaite placer son épargne
sur les marchés **d'Amérique du Nord** (États-Unis et Canada).

Tous les prix sont **ajustés des dividendes et des coupons** et **convertis en euros**.
La performance affichée est donc celle que percevrait réellement un investisseur de la zone euro,
effet de change compris. Les données couvrent la période du
**{date_min.strftime('%d/%m/%Y')} au {date_max.strftime('%d/%m/%Y')}**.
""")

    # Le panier d'actifs
    st.subheader("Le panier d'actifs")
    classes = {"SPY": "Actions", "QQQ": "Actions", "IWM": "Actions", "XIU.TO": "Actions",
               "KO": "Actions", "TLT": "Obligations", "SHY": "Obligations",
               "TIP": "Obligations", "GLD": "Or", "XRE.TO": "Immobilier"}
    panier = pd.DataFrame({"Actif": pd.Series(noms_actifs),
                           "Classe d'actifs": pd.Series(classes)})
    panier.index.name = "Ticker"
    st.dataframe(panier)

    # Construction du portefeuille (sans titre)
    st.markdown(f"""
Le portefeuille peut être construit de deux façons. La première repose sur trois
**répartitions prédéfinies**, dont les poids sont fixes : **{', '.join(repartitions.keys())}**.
Elles correspondent à des profils d'investisseur différents, du plus équilibré au plus exposé
aux actions ou aux obligations.

La seconde laisse l'investisseur **composer son propre portefeuille** : il sélectionne les actifs
qui l'intéressent et fixe le poids de chacun. Si le total des poids saisis n'atteint pas
exactement 100 %, ils sont automatiquement ramenés à 100 %.
""")

    # Contenu des pages (sans titre)
    st.markdown("""
La page **Valeur du portefeuille** retrace l'évolution, en euros, d'un capital investi au début
de la période. La page **Indicateurs de risque** présente le rendement annualisé, la volatilité
annualisée et la perte maximale des portefeuilles et des actifs, ainsi que la perte depuis le plus
haut (drawdown) et la volatilité glissante. La page **Simulation du risque** estime, à partir de 100 000 scénarios, 
la VaR et l’Expected Shortfall à 99,5 % sur un an, selon deux méthodes.

**NB :** La période étudiée, le capital de départ et la
construction du portefeuille se règlent dans le panneau de gauche et s'appliquent à toutes les pages.
""")


# ============ PAGE 1 : VALEUR DU PORTEFEUILLE ============

def page_valeur():
    st.title("Valeur du portefeuille")
   
    # Composition (uniquement pour les répartitions prédéfinies)
    if mode == "Répartitions prédéfinies":
        composition = pd.DataFrame(portefeuilles)
        composition.index = [noms_actifs[t] for t in composition.index]
        with st.expander("Voir la composition des répartitions"):
            st.dataframe(composition.style.format("{:.0%}"))

    # Titre du graphique
    noms = list(portefeuilles.keys())
    if len(noms) == 1:
        titre = f"Évolution de la valeur du portefeuille : {noms[0]}"
    elif len(noms) == len(repartitions):
        titre = "Évolution de la valeur des portefeuilles"
    else:
        titre = f"Évolution de la valeur des portefeuilles : {' & '.join(noms)}"
    st.subheader(titre)

    st.info(commentaire_valeur(valeurs_ptf, capital))
    st.plotly_chart(px.line(valeurs_ptf, render_mode="svg", labels={"value": "Valeur (€)", "variable": "Répartition"}))
   

# ============ PAGE 2 : INDICATEURS DE RISQUE ============

def page_risque():
    st.title("Indicateurs de risque")

    st.subheader("Tableau récapitulatif : actifs et portefeuilles")
    st.info(commentaire_risque(stats, list(portefeuilles.keys())))
    st.dataframe(stats.style.format(FORMAT_STATS))
    
    st.subheader("Perte depuis le plus haut (drawdown)")
    fig_dd = px.line(drawdown_ptf, render_mode="svg", labels={"value": "Drawdown", "variable": "Répartition"})
    fig_dd.update_yaxes(tickformat=".0%")
    st.plotly_chart(fig_dd)

    st.subheader("Volatilité glissante annualisée (21 jours)")
    fig_vol = px.line(vol_glissante_ptf, render_mode="svg", labels={"value": "Volatilité", "variable": "Répartition"})
    fig_vol.update_yaxes(tickformat=".0%")
    st.plotly_chart(fig_vol)


# ============ PAGE 3 : SIMULATION DU RISQUE ============

def page_simulation():
    st.title("Simulation du risque")
    st.markdown(f"""
Valeur du portefeuille **dans un an** ({HORIZON} jours de cotation), simulée sur
**100 000 scénarios** selon deux méthodes : le **bootstrap historique**, qui tire au hasard
des jours passés, et la **loi normale multivariée**, qui tire les rendements des actifs en
respectant leurs corrélations. Les rendements utilisés sont ceux de la période choisie dans
le panneau de gauche.
""")

    simulations = {}
    lignes = []
    with st.spinner("Simulation en cours… (quelques secondes par portefeuille au premier calcul)"):
        for nom, poids in portefeuilles.items():
            poids_ptf = pd.Series(poids).reindex(rendements.columns, fill_value=0)
            simulations[nom] = {
                "Bootstrap historique": bootstrap_vectorise(
                    rendements_ptf[nom], NB_SCENARIOS, HORIZON, capital, GRAINE),
                "Loi normale multivariée": normale_vectorise(
                    rendements, poids_ptf, NB_SCENARIOS, HORIZON, capital, GRAINE),
            }
            for methode, valeurs_fin in simulations[nom].items():
                var, es = var_es(valeurs_fin, capital)
                lignes.append({"Portefeuille": nom, "Méthode": methode,
                               "VaR 99,5 % (€)": var, "VaR 99,5 % (% du capital)": var / capital,
                               "ES 99,5 % (€)": es, "ES 99,5 % (% du capital)": es / capital})

    # Tableau des indicateurs, tous portefeuilles
    st.subheader("VaR et Expected Shortfall à 99,5 %")
    tableau = pd.DataFrame(lignes).set_index(["Portefeuille", "Méthode"])
    st.dataframe(tableau.style.format({
        "VaR 99,5 % (€)": "{:.0f} €", "VaR 99,5 % (% du capital)": "{:.1%}",
        "ES 99,5 % (€)": "{:.0f} €", "ES 99,5 % (% du capital)": "{:.1%}",
    }))

    # Distribution des pertes, un onglet par portefeuille
    st.subheader("Distribution des pertes à un an")
    onglets = st.tabs(list(simulations.keys()))
    for onglet, (nom, simulations_ptf) in zip(onglets, simulations.items()):
        with onglet:
            st.info(commentaire_simulation(nom, simulations_ptf, capital))
            st.plotly_chart(graphique_pertes(simulations_ptf, capital), key=f"distribution_{nom}")


# ============ NAVIGATION ============

pages = st.navigation([
    st.Page(page_accueil, title="Accueil", icon="🏠", default=True),
    st.Page(page_valeur, title="Valeur du portefeuille", icon="📈"),
    st.Page(page_risque, title="Indicateurs de risque", icon="📉"),
    st.Page(page_simulation, title="Simulation du risque", icon="🎲"),
])
pages.run()
