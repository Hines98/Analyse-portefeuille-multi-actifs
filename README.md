## Analyse d'un portefeuille multi-actifs

## Contexte
L'équipe d'investissement d'un assureur européen place une partie de ses actifs en Amérique du Nord. Ces placements sont cotés en dollars, alors que ses engagements sont en euros. L'objectif est  d'analyser le comportement passé du portefeuille, simuler son risque sur l’année à venir, et construire un tableau de bord interactif pour présenter les résultats.

  
## Données
Les données proviennent de Yahoo Finance, via la bibliothèque yfinance. Le portefeuille est constitué de 10 actifs nord américains : 5 expositions actions (S&P 500, Nasdaq-100, Russell 2000, S&P/TSX 60, Coca-Cola), 3 expositions obligataires américaines (courte, longue, indexée sur l'inflation), l'or et l'immobilier coté canadien. Les actifs sont cotés en dollars américains ou canadiens, et tout est converti en euros grâce au taux de change EUR/USD et EUR/CAD.

Ces données couvrent la période de janvier 2007 à 2026, soit près de 20 ans.


## Méthodologie

Traitement : J'ai travaillé sur les prix ajustés des dividendes et des coupons, car ce sont eux qui mesurent la performance réellement perçue par l'assureur. Les bourses américaine et canadienne n'ayant pas les mêmes jours fériés, je n'ai gardé que les dates où les deux sont ouvertes, plutôt que d'inventer des prix qui auraient faussé la mesure du risque. 

Analyse : Pour chaque actif, j'ai mesuré le rendement annuel, l'ampleur des variations (volatilité), la pire chute depuis un sommet et les liens entre actifs (corrélations). J'ai ensuite comparé trois répartitions qui correspondent à trois appétits pour le risque : A équipondérée, B renforcée en obligations (50 %), C renforcée en actions (70 %). Les trois gardent la même part de dollars canadiens, afin que leurs différences de risque viennent du dosage entre actions et obligations, et non du change.

Pour mesurer la perte d'une année sur 200, j'ai simulé 100 000 années possibles et calculé la VaR à 99,5 %, c'est-à-dire la perte qui n'est dépassée qu'une année sur 200. C'est le niveau de capital imposé par Solvabilité II. La VaR indique où commencent les pires cas, mais pas leur gravité. J'ai donc ajouté l'Expected Shortfall, la perte moyenne dans ces pires cas, qui dit jusqu'où l'on peut tomber.

Pour vérifier que le résultat ne dépend pas d'un choix de modèle, j'ai utilisé deux méthodes de simulation : la première rejoue au hasard des journées réellement observées (bootstarp), la seconde tire des rendements dans une loi normale multivariée ayant les mêmes caractéristiques que le passé. Si elles avaient divergé, la mesure du risque aurait dépendu d'une hypothèse discutable. Leur accord renforce la confiance dans le chiffre. Chaque méthode a aussi été programmée en deux versions, l'une pas à pas et l'autre optimisée avec NumPy. Comme elles donnent exactement les mêmes résultats, cela valide le code mais la version optimisée, des centaines de fois plus rapide, est celle qui rend le tableau de bord utilisable en temps réel.

Pour compléter les analyses, j'ai rejoué trois crises réelles (2008, Covid, 2022) qui teste les répartitions dans des situations que la simulation, qui tire les jours indépendamment, reproduit mal.


## Résultats

| Répartition	| Gain moyen par an	| Pire baisse observée	|	Perte possible une année sur 200*	| Pire perte réelle sur un an*	|
|--|--|--|--|--|
| A : équilibrée	|	9,4 %	|	-23,6 %	|	209 €	|	188 €	|
| B : 50 % d'obligations	|	7,6 %	|	-19,5 %	|	186 €	|	119 €	|
| C : 70 % d'actions	|	11,1 %	|	-36,8 %	|	262 €	|	306 €	|

~ pour 1000 € investis

La diversification du portefeuille réduit fortement le risque parce qu'un portefeuille varie environ deux fois moins qu'un actif pris seul. Plus la part d'actions augmente (portefeuille C), plus le gain moyen est élevé, mais plus les pertes possibles le sont aussi. Pour 1 000 € investis, la perte à prévoir une année sur 200 va de 186 € pour la répartition prudente B à 262 € pour la répartition dynamique C.

Pour un investisseur en euros, un placement réputé sûr en dollars ne l'est pas forcément. Les obligations américaines à court terme ont perdu jusqu'à 19 % de leur valeur en euros et les obligations à long terme jusqu'à 47 %, uniquement parce que le dollar a baissé.

La simulation des 100 000 années possibles est fiable pour les répartitions équilibrées, mais pas pour la plus exposée aux actions. Pour A et B, la pire perte réellement subie sur un an reste inférieure à la perte que la simulation prévoit une année sur 200. Pour C, la perte de 2008 (306 € pour 1 000 € investis) dépasse même la perte moyenne prévue dans les pires scénarios. La simulation tire chaque jour au hasard, indépendamment des autres, alors que pendant une crise les mauvais jours s'enchaînent pendant des semaines.

Enfin, le dollar joue un double rôle. En temps normal, ses variations ajoutent du risque : la perte possible une année sur 200 passe de 168 € à 209 € pour A quand on la mesure en euros. Mais pendant les crises, il protège, car il monte quand les marchés baissent : en 2008, A perd 17 % en euros contre 25 % sans effet de change, et en 2022, 7 % contre 18 %.

| Crise	| Perte de A en euros	| Perte de A en dollars (américains et canadiens) |
|--|--|--|
| Crise financière (sept. 2008 - mars 2009) |	-17 % |	-25 % |
| Hausse des taux (janv. - oct. 2022) |	-7 % |	-18 % |


## Recommandations
Si l'objectif est de limiter le capital à immobiliser, la répartition B est à privilégier. C'est elle qui expose aux pertes les plus faibles, en contrepartie d'environ deux points de rendement annuel en moins par rapport à A. La répartition A reste un compromis raisonnable pour qui accepte un peu plus de risque.

Pour la répartition C, très riche en actions, la perte prévue par notre simulation est trop optimiste. En 2008, la perte réelle a été plus lourde. Avant de choisir C, il faut donc prévoir une réserve plus importante que ce qu'indique la simulation, en se basant aussi sur ce qui s'est réellement passé pendant les grandes crises.

Enfin, l'assureur pourrait se protéger entièrement contre les variations du dollar. Sa perte mesurée baisserait, et il aurait moins de capital à immobiliser. Mais il perdrait un avantage car pendant les crises, le dollar monte et limite les pertes. Mieux vaut donc ne se protéger que partiellement contre le dollar, pour garder une partie de cet avantage.


## Compétences mobilisées et liens
- Collecte et contrôle qualité de données financières (détection et correction de valeurs aberrantes)
- Python (pandas, NumPy)
- Simulation Monte Carlo
- Vectorisation et mesure de performance du code
- Visualisation (Matplotlib, Seaborn, Plotly)
- Tableau de bord interactif Streamlit

#### [Accédez au dashboard streamlit](https://analyse-portefeuille-multi-actifs-44wwfbuqj27sn5wvp8lvx2.streamlit.app/) : Si l'application est en veille, cliquez sur le bouton de réveil.


