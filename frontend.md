# Localisation
`cd /Users/maclv/Work/dev/tri_results/triathlon-results`

# Construire le frontend
Je partirais sur Next.js + TypeScript. C'est une bonne combinaison pour construire un site rapide, avec une bonne gestion du référencement naturel (SEO), ce qui sera important si tu veux attirer du trafic sur les pages des athlètes et des courses.

Quatre pages principales :

    Page 1 — Profil d'un athlète
    - Nom, prénom, éventuellement club.
    - Nombre de courses disputées.
    - Historique des résultats.
    - Meilleurs classements et performances.
    - Liens vers les courses correspondantes.

    Page 2 — Fiche d'une course
    - Nom, date, localisation.
    - Présentation des formats proposés.
    - Nombre de participants.
    - Liens vers les résultats de chaque format.

    Page 3 — Résultats d'une épreuve
    - Tableau des participants.
    - Classement général.
    - Temps et écarts.
    - Classements par catégorie et sexe.
    - Recherche et filtres.

    Page 4 — Recherche
    Une barre de recherche globale permettant de retrouver un athlète, une course ou une épreuve.

Les fonctionnalités complexes comme les comparaisons avancées ou les statistiques prédictives seront développées ensuite. Le premier objectif est qu'un utilisateur puisse trouver rapidement un athlète et consulter l'ensemble de ses résultats.

# Développement du front-end

Choix techniques : Next.js + TypeScript + Tailwind CSS, avec une architecture simple, évolutive et pensée pour le SEO.

L'objectif est de construire un premier site réellement utilisable, connecté à ton API FastAPI, et non une simple maquette.

## Stack technique recommandée
| Technologie | Rôle |
| --- | --- |
| Next.js (App Router) | Framework frontend et rendu SEO |
| TypeScript | Typage et fiabilité |
| Tailwind CSS | Styles et responsive design |
| shadcn/ui | Composants d'interface |
| TanStack Query | Gestion des appels API et du cache côté client |
| Zod | Validation des données |
| Recharts | Graphiques de performances, plus tard |

Je garderais FastAPI comme backend indépendant. Next.js consommera ton API via HTTP.

## Les pages à construire

1. Accueil — /

- Barre de recherche globale.
- Dernières courses ajoutées.
- Courses populaires.
- Accès rapide aux athlètes et aux résultats.

2. Profil athlète — /athletes/[id]

- Informations sur l'athlète.
- Nombre de participations.
- Historique des résultats.
- Meilleurs classements et performances.

3. Fiche course — /races/[id]

- Nom, date et localisation.
- Liste des formats proposés.
- Nombre de participants par format.
- Accès aux classements.

4. Résultats — /formats/[id]/results

- Classement général.
- Temps et écarts.
- Filtres par sexe et catégorie.
- Tri et pagination.

5. Recherche — /search

- Recherche d'athlètes.
- Recherche de courses.
- Résultats regroupés par type.

## Architecture du front-end

triathlon-results/
├── app/
│   ├── layout.tsx
│   ├── page.tsx
│   ├── search/
│   │   └── page.tsx
│   ├── athletes/
│   │   └── [id]/
│   │       └── page.tsx
│   ├── races/
│   │   └── [id]/
│   │       └── page.tsx
│   └── formats/
│       └── [id]/
│           └── results/
│               └── page.tsx
├── components/
│   ├── layout/
│   ├── athletes/
│   ├── races/
│   ├── results/
│   └── ui/
├── lib/
│   ├── api.ts
│   ├── athletes.ts
│   ├── races.ts
│   └── results.ts
├── types/
│   ├── athlete.ts
│   ├── race.ts
│   └── result.ts
└── public/

## Quelques choix techniques importants

1. Utiliser les Server Components

Les pages athlètes et courses doivent être indexables par Google. Je privilégierais donc le rendu serveur de Next.js.

2. Garder les filtres dans l'URL

Exemple : `/formats/123/results?gender=M&category=senior&page=2&sort=rank`

C'est pratique pour partager une page de résultats et revenir à la même recherche.

3. Centraliser les appels API

Dans `lib/api.ts`, tu définiras une fonction commune qui gère les appels à FastAPI, les erreurs et les réponses HTTP.

Je conseille de faire les appels depuis les Server Components dans un premier temps. Cela évite notamment les problèmes de CORS côté navigateur. Les composants interactifs pourront modifier les paramètres d'URL et déclencher un nouveau rendu serveur.

## Order de développement

| Étape | Livrable |
| --- | --- |
| 1	| Layout général, navigation et identité visuelle |
| 2	| Page de résultats avec filtres, tri et pagination |
| 3	| Page profil athlète |
| 4	| Page course et liste des formats |
| 5	| Recherche globale |
| 6	| Responsive mobile et optimisation SEO |

Je commencerais par la page de résultats : elle permet de valider immédiatement la connexion avec ton API et les interactions les plus importantes.

## Informations importantes

- Direction graphique : sport/performance, inspirée de Strava et Garmin.

## identité visuelle

- Fond gris très clair, avec des surfaces blanches.
- Noir ou bleu nuit pour les textes.
- Orange vif comme couleur d'accent pour les performances et les actions.
- Typographie moderne, chiffres bien visibles.
- Tableaux de résultats denses mais lisibles.
- Interface responsive, pensée aussi bien pour ordinateur que mobile.

L'objectif est de donner l'impression d'une véritable plateforme de résultats sportifs, pas d'un tableau de bord administratif.

# Développement réalisés et en cours

Réalisés
- page d'accueil
    - Blocs Triathlon, Cross Triathlon, Duathlon et Bike & Run : liens vers `/races` filtré sur la discipline
      (`triathlon`, `cross triathlon`, `duathlon`, `bike&run`). Icône Bike & Run dessinée dans le style lucide
      (`components/home/person-with-bike-icon.tsx`, personne qui tient son vélo) ; Cross Triathlon : montagne.
    - Bloc Course à pied : non cliquable, bordure en pointillés et mention « En cours de développement,
      bientôt disponible » (aucune course à pied en base).
    - Dernières compétitions : les 6 courses les plus récentes ayant des résultats (`GET /events`, même ordre
      que `/races`), chargées en streaming avec un squelette, et lien « Toutes les courses ».
      Code : `components/home/latest-races.tsx`.
- Tendances (22/11/2026) : bloc de la page course (`/races/[id]`), entre l'en-tête et les cartes de format
  (`components/races/race-trends.tsx`, `GET /races/{id}/trends`). Pour une discipline et un format de la course
  (choix « Triathlon L »…, le premier format de l'édition affichée d'abord) et Tous / Hommes / Femmes :
    - temps total par édition : courbes de la médiane et du top 10 % (mêmes calculs que les repères) ;
    - petits graphiques des médianes de natation, vélo, course à pied (course 1, vélo, course 2 en duathlon) par
      édition ;
    - tableau : classés (et part de classés), médiane et top 10 % avec l'écart à l'édition précédente, lien vers
      chaque classement ;
    - l'édition affichée est mise en valeur ; une phrase rappelle qu'une évolution peut venir du parcours, de la
      météo ou d'une source différente.
  Règles : séries d'au moins 2 éditions avec des temps ; une épreuve par année (la plus grande, hors
  sous-classement) ; formats Jeunes et Relais exclus (plusieurs courses d'âges ou d'équipes chaque année).
  Graphiques en SVG sans bibliothèque, dessinés à la largeur mesurée du conteneur (`ResizeObserver`) pour garder
  un texte de 11 px sur téléphone comme sur grand écran ; années espacées d'au moins 34 px. Un échec de l'API des
  tendances n'empêche pas d'afficher la course. `components/shared/choice-group.tsx` (boutons à choix unique)
  est partagé avec les repères.
- page de résultats d'une course : `/races/[id]/results` (et non `/formats/[id]/results` comme prévu plus haut).
    - En-tête alimenté par `GET /races/{id}` (nom, date, format, lieu) ; 404 si l'épreuve n'existe pas.
    - Tri en cliquant sur les en-têtes : classement, athlète, natation, T1, vélo, T2, course, total.
    - Duathlon et cross duathlon : les colonnes natation et course s'appellent « Course 1 » et « Course 2 »
      (la colonne natation contient la première course à pied), comme dans les repères et la progression
      (`DUATHLON_LABELS`, `components/results/results-table.tsx`).
    - Aquathlon, bike&run et swimrun : seul le temps total est affiché (pas de colonnes natation, T1, vélo, T2,
      course), via `DISCIPLINES_WITHOUT_SPLITS` dans `types/result.ts`. Il en va de même pour toute épreuve dont la
      source n'a publié aucun temps intermédiaire (`avec_segments` de `GET /races/{id}`, 20/11/2026) : environ 80
      triathlons (Chantilly 2025 XXL…) et 50 épreuves d'autres disciplines n'affichent plus des colonnes vides.
    - Filtres (formulaire GET `next/form`) : nom de l'athlète, sexe, catégorie, nombre de lignes par page (20, 50, 100).
    - Tout l'état est dans l'URL : `?sexe=F&categorie=MS3&q=dupont&sort_by=total_time&order=desc&limit=50&offset=50`.
    - Code : `lib/results-query.ts` (lecture et construction de l'URL), `lib/api.ts` (appels API),
      `components/results/` (tableau, filtres), `loading.tsx` (squelette).
    - Repères (22/11/2026) : bloc entre l'en-tête et le classement (`components/results/race-benchmarks.tsx`,
      `GET /races/{id}/stats`) pour situer le niveau de l'épreuve. Onglets Total, puis Natation, Vélo, Course à
      pied (triathlon) ou Course 1, Vélo, Course 2 (duathlon) quand le classement affiche ces colonnes et que la
      source a publié ces temps (fftri ne publie que le vélo de ses duathlons). Pour chaque onglet : temps du
      vainqueur, du podium (3ᵉ), des top 10 % et 25 % (temps sous lequel se trouvent 10 % / 25 % des classés), de
      la médiane et du dernier classé ; histogramme de répartition (barres de 1, 2, 5, 10… minutes, au plus 25,
      nombre de classés au survol) ; temps du 3ᵉ de chaque catégorie (« — » sous 3 classés, rang chronoweb
      « 12/FBE » retiré). Calcul sur les classés avec un temps valide, sans les temps suspects. Choix Tous /
      Hommes / Femmes (proposé quand l'épreuve a des classés des deux sexes) : mélangés, le top 10 % et la
      médiane reflètent surtout les hommes (Tribreizh 2022 : médiane 05:29:22 pour tous, 05:47:39 pour les 15
      femmes). Un top 10 % ou 25 % qui tomberait dans le podium n'est pas donné (« — ») : top 10 % à partir de
      31 classés, top 25 % de 13, pour que les tuiles restent dans l'ordre. Sous 20 classés : pas
      d'histogramme ; épreuve sans temps : pas de bloc. Un échec de l'API des repères n'empêche pas d'afficher
      le classement. Catégories : codes FFTRI communs aux sources (Q5, voir plus bas).
    - « Et moi ? », corrections du 25/11/2026 : la répartition des Repères ne s'ouvre plus seule au premier temps
      saisi (elle poussait le formulaire pendant la saisie, U19) ; le bouton dit alors « Voir ton temps dans la
      répartition… ». Une transition que la source ne publie pour aucun classé n'est pas demandée
      (`transitions_non_publiees` de GET /races/{id}/times, T1 à Sainte Aldegonde 2024-2026) et une note dit
      qu'elle est comprise dans les autres segments (U20).
    - « Et moi ? » (23/11/2026) : simulateur sous les repères (`components/results/race-simulator.tsx`), replié par
      défaut. L'utilisateur saisit ses temps (natation, T1, vélo, T2, course à pied ; course 1, vélo, course 2 en
      duathlon ; « 1:35:00 » ou « 32:00 », temps mal écrit signalé sous sa case ; le clavier numérique des
      téléphones n'ayant pas « : », « . », « , » et l'espace en tiennent lieu, et des chiffres seuls se lisent par
      paires depuis la droite, « 13500 » → 1:35:00, « 3200 » → 32:00, remis au format hh:mm:ss en quittant la
      case, 30/11/2026) ; le total est la somme des
      segments (transitions comprises si remplies), ou celui qu'il saisit. Il voit, pour le total puis chaque
      segment : place (1 + classés plus rapides) sur le nombre de classés, top %, écart au premier et à la médiane ;
      en option, sa place chez les hommes ou les femmes et dans une catégorie ; et les athlètes juste devant et
      juste derrière lui au général (liens vers leur profil). Avertissement (U10 du retour utilisateur du 23/11/2026)
      dès qu'un champ reste vide alors que la saisie a commencé : « Champs non remplis : T1 et T2. Ils comptent pour 0 :
      le total calculé peut donc être trop optimiste. » ; selon le cas, le total ne peut pas être calculé (segment
      manquant) ou le total saisi est utilisé tel quel (pas de classement pour les segments manquants). Bouton « Réinitialiser » (affiché dès qu'un temps, le
      sexe ou la catégorie est rempli) : vide les temps, le sexe, la catégorie et les paramètres `moi_…` de
      l'adresse. Mêmes classés que les repères. Les temps saisis valides (segments et total, saisi ou calculé)
      sont placés dans l'histogramme des repères (U16, 24/11/2026) : trait et étiquette « Toi · 4h52 » sur l'onglet
      du même temps, barre du temps en bleu nuit, au bord quand le temps est hors de la répartition. Les deux
      blocs sont réunis dans `components/results/race-insights.tsx` (composant client qui partage ces temps) ;
      le trait n'apparaît qu'une fois les temps des classés chargés (bloc ouvert). Les temps des classés
      (`GET /races/{id}/times`, jusqu'à environ 900 Ko pour un Ironman de 5 800 classés) ne sont chargés qu'à
      l'ouverture du bloc, par la route Next `app/api/races/[id]/times` qui relaie l'API au navigateur (qui ne
      connaît pas `API_BASE_URL`) ; le calcul se fait ensuite dans le navigateur, à chaque frappe. Les temps
      saisis, le sexe et la catégorie sont gardés dans l'adresse
      (`?moi_swim=00:32:00&moi_bike=…&moi_sexe=M&moi_categorie=MV1`, préfixe `moi_` pour ne pas se mélanger aux
      filtres `s` et `categorie` du classement) ; le bloc s'ouvre déjà rempli depuis un lien partagé. Constantes
      dans `lib/simulator.ts` (un composant « use client » ne peut pas exporter de valeurs vers la page serveur).
      Limite rappelée : comparaison avec cette édition, sans les conditions du jour.
- page profil athlète : `/athletes/[id]` (id = `unified_id`, celui des liens du classement d'une course).
    - En-tête : nom, club, sexe, saisons, disciplines avec leur nombre de courses.
    - Chiffres clés : courses, podiums, top 10, meilleur classement, nombre de saisons.
    - Meilleurs temps par discipline et format, avec lien vers le classement de la course. Seuls les résultats
      classés comptent : le temps d'un non-classé est souvent celui de son abandon (00:32:50 sur un M) ; un temps
      suspect (voir ci-dessous) non plus. Ordre (25/11/2026) : celui de la progression, disciplines de la page
      d'accueil puis formats du plus court au plus long (XS → XXL).
    - Progression (22/11/2026), entre les meilleurs temps et l'historique (`components/athletes/athlete-progression.tsx`,
      `GET /athletes/{id}/progression`) : pour une discipline et un format couru au moins deux fois (choix
      dans l'ordre des disciplines de la page d'accueil, puis du plus court au plus long format, XS → XXL, le
      même sur tous les profils ; le plus couru est affiché par défaut, depuis le 25/11/2026), un point par course classée, de la plus ancienne à la plus récente (saisons sous l'axe, nom, date
      et valeur de la course active écrits au-dessus du graphique, dernière course mise en valeur) : petits graphiques des temps de natation, vélo et
      course à pied (course 1, vélo, course 2 en duathlon) et du classement en pourcentage (place / classés,
      « Top 6 % »). Une phrase rappelle que plus bas = plus rapide ou mieux classé, et que les temps d'une course à
      l'autre ne sont pas directement comparables. « Même course » : pour une course faite au moins deux années (choix dans une
      liste, la plus répétée d'abord), tableau par édition (total et segments avec l'écart à la participation
      précédente, place et top %, écart à la médiane de l'édition, qui corrige l'effet d'un parcours ou d'une météo
      différents) et graphiques du classement en % et de l'écart à la médiane. Courses retenues : classées, sans
      équipe, sous-classement, temps suspect, ni formats Jeunes et Relais. Un échec de l'API n'empêche pas
      d'afficher le profil. Graphiques : `components/shared/line-chart.tsx`, partagé avec les tendances d'une course
      (un même libellé de saison écrit une seule fois, graduations `tickFormat`) ; durées : `lib/time.ts`.
    - Sens et échelles des graphiques (U7 et U8 du retour utilisateur du 23/11/2026) : sur tous les graphiques
      (progression, même course, tendances), les valeurs augmentent vers le haut ; plus bas = plus rapide ou mieux
      classé. Avant, le classement en % était inversé (le meilleur en haut) alors que les temps et l'écart à la
      médiane ne l'étaient pas : deux graphiques côte à côte se lisaient en sens contraire. L'axe couvre au moins
      `minSpan` (par défaut 10 % de la plus grande valeur ; 20 points pour le classement en %, 10 minutes pour
      l'écart à la médiane) et toujours la valeur `reference` (0 % ; la médiane, écrite « méd. ») : passer du top
      3 % au top 4 % ne trace plus une chute sur toute la hauteur. Une graduation à moins de 14 px d'une autre
      n'est pas écrite.
    - Valeurs des points (U9 du retour utilisateur du 23/11/2026) : elles n'étaient lisibles que dans
      l'infobulle native (lente sur ordinateur, invisible sur mobile), et les petits graphiques de plus de 6 points
      n'écrivaient que la première et la dernière année. Chaque graphique (`LineChart`) écrit maintenant au-dessus
      de lui le nom et la valeur du point actif (pour plusieurs courbes, une valeur par courbe avec sa couleur) :
      par défaut le point mis en valeur (édition affichée, dernière course), sinon celui que l'on survole, que
      l'on touche sur mobile ou que l'on choisit au clavier (flèches, Début, Fin, Échap), repéré par un trait
      vertical. Le choix est partagé entre les graphiques d'un même bloc (`selected` / `onSelectedChange`) :
      toucher une course sur la natation la montre aussi sur le vélo, la course à pied et le classement ; il
      revient au point par défaut quand on change de format ou de course. Sous l'axe, toutes les années sont
      écrites quand elles sont à au moins 34 px l'une de l'autre, petits graphiques compris. L'infobulle native
      est retirée ; la description pour les lecteurs d'écran (`aria-label`) donne toujours toutes les valeurs.
    - Historique : date, épreuve (lien vers son classement), format, catégorie, « place / classés » (U22, 25/11/2026 :
      les classés, comme dans la progression ; le nombre de participants, non-classés compris, est au survol),
      temps.
      Tri par date (défaut, plus récente d'abord), classement ou temps ; filtres saison et discipline ; pagination.
    - URL : `/athletes/123?annee=2024&discipline=triathlon&sort_by=clt&order=asc&offset=20`.
    - Code : `lib/athlete-results-query.ts`, `components/athletes/`, `types/athlete.ts`.
- page course : `/races/[id]` (id = n'importe quelle épreuve de la course), alimentée par `GET /races/{id}/event`.
    - Une course = les épreuves de même nom et même année (ex. Deauville 2022 : XXL, L, M sur 3 jours).
    - En-tête : nom, édition, période (« 17–19 juin 2022 »), lieu, nombre de formats, participants distincts.
    - Une carte par format : discipline, format, date, participants, vainqueur et première femme
      (liens vers leur profil, avec leur temps), bouton vers le classement.
    - Ordre des cartes, identique d'une édition à l'autre (calculé par l'API, `race_format_sort_key`) : discipline
      dans l'ordre des cartes de la page d'accueil (triathlon, cross triathlon, duathlon, cross duathlon, aquathlon,
      swimrun, bike&run), puis format (XS, S, M, L, XL, XXL, JEUNES, RELAIS, format non précisé), puis date et nom
      d'origine de l'épreuve. Avant, les cartes suivaient la date puis l'id, qui change à chaque reconstruction.
    - Autres éditions : liens vers les autres années de la même course.
    - Le lien « Retour » du classement d'un format ramène maintenant à la page course.
    - Code : `components/races/`, types `RaceEvent` / `RaceFormat` dans `types/race.ts`.
- recherche globale : `/search?q=…` (alimentée par `GET /search`).
    - Champ de recherche (formulaire GET `next/form`, validé par Entrée) dans le header (icône vers `/search` sur mobile),
      dans le bandeau de l'accueil (à la place du bouton « Explorer les résultats ») et en haut de `/search`.
    - Suggestions pendant la saisie (U4 du retour utilisateur du 23/11/2026) : à partir de 2 caractères et après
      250 ms sans frappe, une liste s'ouvre sous le champ (les trois champs ; sur mobile, ceux de l'accueil et de
      `/search`) : 5 athlètes (nom, club, nombre de courses ; lien vers le profil), 3 clubs au plus (24/11/2026,
      voir ci-dessous), 5 courses, une ligne par course
      comme `/races` (lieu, nombre d'éditions et dernière édition, disciplines ; lien vers la dernière édition),
      puis « Voir tous les résultats pour « … » ». Les mots saisis sont en orange gras, sans tenir compte des
      accents. Clavier : ↑ ↓ parcourent la liste, Entrée ouvre la suggestion choisie (sans choix, lance la recherche
      comme avant), Échap ferme ; modèle « combobox » d'ARIA. Chaque nouvelle frappe annule la requête en cours.
      `GET /suggest` (comme `/search` et `/courses`, sans les requêtes de comptage : 80 à 180 ms en local contre 150
      à 340 ms pour `/search`), relayé au navigateur par `app/api/suggest/route.ts`. Code :
      `components/search/suggest-input.tsx` (champ à suggestions réutilisable), utilisé par
      `components/search/search-form.tsx` et par les champs de filtre des listes (voir ci-dessous). Le bandeau de l'accueil n'a plus `overflow-hidden` (il coupait la
      liste) : seules ses décorations sont rognées. Pas d'index trigramme pour l'instant (voir la fin du fichier).
    - Tous les mots doivent apparaître, dans n'importe quel ordre, sans tenir compte des majuscules ni des accents.
    - Clubs (24/11/2026) : la recherche globale (accueil, header, `/search`) trouve aussi les clubs dont le nom contient
      tous les mots (`search_clubs` de l'API : club actuel des athlètes, comparé comme le filtre club de `/athletes`),
      ceux qui ont le plus d'athlètes d'abord, à partir de 3 athlètes (en dessous, surtout des fautes de frappe ou
      des noms d'équipiers écrits dans la case club). Un club ouvre `/athletes?club=<nom du club>&club_exact=1` :
      la liste du club au nom exact, qui compte autant d'athlètes que le club annoncé (« LILLE TRIATHLON » : 469 ;
      sans `club_exact`, 474, car le filtre club prend aussi les clubs au nom plus long, « US LILLE TRIATHLON »…).
      Ce mode exact est gardé quand on applique un autre filtre (sexe, nom) et quitté dès que le nom du club est
      modifié dans le champ (`components/athletes/club-input.tsx`, champ caché `club_exact`). Sur `/search` : 6 clubs dans l'onglet « Tout », tous dans
      l'onglet « Clubs » (`type=clubs`), voir ci-dessous (`components/search/club-hit-list.tsx`).
    - Onglets « Tout » (6 athlètes + 6 clubs + 6 courses, lien « Tout voir »), « Athlètes », « Clubs » et « Courses » (20
      par page, pagination),
      avec le nombre de résultats de chaque type. URL : `/search?q=deauville&type=races&offset=20`.
    - Athlètes : nom, club, nombre de courses, dernière saison ; les plus actifs d'abord.
    - Courses : regroupées par nom + année comme la page course, avec période, lieu et disciplines ; les plus récentes d'abord.
      Chaque mot est cherché dans le nom de la course ou dans son lieu (22/11/2026) : « carcassonne », un code postal
      « 62610 », ou « saint pierre », qui trouve aussi « Trirun Man » (à Saint Pierre). Placeholder du champ :
      « Athlète, course ou ville… ».
    - Code : `app/search/`, `components/search/`, `types/search.ts`, `searchSite` dans `lib/api.ts`.
- liste des courses : `/races` (lien « Courses » du header), alimentée par `GET /courses`.
    - Une ligne par course, et non plus par édition (U13 du retour utilisateur du 23/11/2026 : « Triathlon de
      Beauvais » occupait 9 lignes ; 2 097 lignes → 471). Chaque ligne : nom (lien vers l'édition mise en avant),
      date et lieu de cette édition, disciplines, « 7 éditions, 2015–2022 » et une puce par année vers chaque
      édition (les 8 plus récentes, puis « +N » vers l'édition mise en avant, dont la page liste les autres).
      L'édition mise en avant est la plus récente qui répond aux filtres : avec « Saison 2017 », celle de 2017,
      en orange. Code : `components/races/course-list.tsx`. L'accueil (« Dernières compétitions ») et l'onglet
      Courses de `/search` restent une ligne par édition (`GET /events`, `RaceHitList`).
    - Courses les plus récentes d'abord, filtres nom ou ville, saison, discipline (`races.type_epreuve`) et
      format (`races.format_epreuve`), 20 par page. Discipline et format s'appliquent à la même épreuve :
      « triathlon + M » = les courses qui ont une épreuve de triathlon au format M.
    - Nom ou ville (22/11/2026) : champ de recherche comme sur la liste des athlètes (2 caractères min., paramètre
      `q` de `GET /events`), même recherche que la recherche globale (`search_races_page`) : chaque mot dans le nom
      ou le lieu, sans accents ni casse (« etaples » trouve « Triathlon Étaples-sur-Mer », « carcassonne » les
      courses à Carcassonne).
    - Suggestions pendant la saisie dans « Nom ou ville » (comme la recherche globale, U4) : 5 courses seulement
      (`GET /suggest?type=courses`), avec la saison, la discipline et le format déjà appliqués ; une suggestion
      ouvre l'édition mise en avant (« 10 éditions, édition 2017 » avec « Saison 2017 »). Entrée sans suggestion
      choisie applique le filtre comme avant.
    - URL : `/races?q=ardres&annee=2022&discipline=triathlon&format=M&offset=20`.
- liste des athlètes : `/athletes` (lien « Athlètes » du header), alimentée par `GET /athletes`.
    - Athlètes les plus actifs d'abord, filtres nom (mêmes règles que la recherche) et sexe, 20 par page.
    - Filtre club (24/11/2026, paramètre `club` de `GET /athletes`, 2 caractères min.) : le club actuel (celui
      affiché, voir athletes_club.sql) contient tous les mots saisis, sans accents ni casse, tirets et apostrophes
      comptés comme des espaces (« vendôme tri » trouve « VENDOME TRIATHLON ») ; combinable avec le nom et le sexe.
    - Suggestions pendant la saisie dans « Nom » (U4) : 5 athlètes seulement (`GET /suggest?type=athletes`), du
      sexe déjà filtré ; une suggestion ouvre le profil, Entrée sans suggestion choisie applique le filtre.
      `FilterField` prend alors `htmlFor` : la liste de suggestions ne peut pas être dans un `<label>`.
    - Suggestions dans « Club » (24/11/2026), même logique : 5 clubs (`GET /suggest?type=clubs`, clubs d'au moins
      3 athlètes, tous sexes, nombre d'athlètes) ; un club suggéré ouvre la liste de ce club au nom exact
      (`club_exact=1`) en gardant le nom et le sexe déjà filtrés, Entrée sans suggestion choisie applique le
      filtre « contient les mots ». `SuggestInput` prend pour cela `name` (`club`), `clubLinkFilters` et
      `onValueChange` (utilisé par `club-input.tsx` pour quitter le mode exact quand le nom change).
    - URL : `/athletes?q=leroy&club=vendome&sexe=F&offset=20`.
- header : le lien « Résultats » (`/results`) a été supprimé (doublon de « Courses » : un classement s'ouvre depuis sa course).
- composants partagés : `components/shared/sortable-header.tsx`, `pagination-bar.tsx`, `filter-form.tsx`
  (barre de filtres GET) et `list-loading.tsx` (squelette des listes) ; fonctions d'affichage communes dans
  `lib/format.ts` (dates, période, classement, ordinal).

- responsive mobile (vérifié à 375 px, aucune page ne déborde horizontalement) :
    - header : liens « Courses » et « Athlètes » visibles sur mobile (ils étaient masqués sous `md`).
    - classement d'une course : sur mobile, seules les colonnes Clt., Athlète et Total sont affichées ;
      catégorie, sexe et temps intermédiaires à partir de `md`.
    - historique d'un athlète : sur mobile, Épreuve (date en dessous), Clt. et Temps ; date, format et
      catégorie en colonnes à partir de `md`.
    - cartes de format : un nom de vainqueur long ne fait plus déborder la page course.
- SEO :
    - `lib/seo.ts` : adresse du site (`SITE_URL`, `http://localhost:3000` par défaut, à renseigner au
      déploiement), métadonnées des pages course, classement et athlète (titre, description, Open Graph).
    - URL canoniques : `/races/[id]` pointe vers l'épreuve de référence de la course (la même que dans les
      listes), quel que soit le format par lequel on y arrive ; les paramètres de tri et filtre sont exclus.
    - Descriptions des listes `/races` et `/athletes` ; `/search` en `noindex, follow`.
    - `app/not-found.tsx` : page 404 en français (`noindex`), avec liens vers les courses et la recherche.
    - Passe SEO du 22/11/2026 :
        - Codes HTTP : `proxy.ts` (le middleware de Next 16) vérifie l'id de `/races/[id]`,
          `/races/[id]/results` et `/athletes/[id]` avant le rendu, via `GET /resolve/{races|athletes}/{id}` :
          vraie redirection 308 pour un id remplacé (suffixe et paramètres gardés), vraie 404 pour un id
          inconnu (réécriture vers un chemin inexistant, qui affiche `app/not-found.tsx`). Avant, ces pages
          répondaient 200 même pour Googlebot : leur `loading.tsx` fait envoyer la page avant que `notFound()`
          ou la redirection ne soient décidés (redirection en JavaScript seulement, « soft 404 »). En cas
          d'erreur de l'API, le proxy laisse passer et la page gère l'erreur. Coût : un appel d'API par page
          course, classement ou athlète.
        - Sitemaps (les id sont stables depuis `transform/ids_stables.sql`) : `app/sitemap.ts` → `/sitemap.xml`
          (accueil, listes, 2 097 pages course à leur URL canonique, 3 574 classements, avec date) ;
          `app/athletes/sitemap.ts` → `/athletes/sitemap/{0-9}.xml`, 50 000 profils par fichier (258 342
          athlètes, 6 fichiers remplis). Le nombre de fichiers est fixe (10) parce que `generateSitemaps`
          s'exécute au build, sans API ; `app/robots.ts` ne liste que les fichiers remplis
          (`GET /sitemap/athletes/count`). API : `GET /sitemap/races`, `GET /sitemap/athletes/{page}`.
          `robots.txt` interdit `/search`, `/duel` et `/moi` (29/11/2026) : pages sans contenu propre, non
          indexées ; chaque profil propose une douzaine de duels, qui coûteraient au robot et à l'API.
          Sitemaps et robots.txt sont générés à chaque requête (`connection()` dans `apiGet`,
          `lib/api.ts`) : ils suivent les données publiées sans redéployer, et le build n'appelle
          jamais l'API (il échouait sur le VPS, sans `API_BASE_URL`, en les pré-rendant).
        - Description du classement selon la page : « Participants … » pour une épreuve sans temps
          (`sans_temps`), temps de natation, vélo et course à pied (triathlon) ou de course à pied et de vélo
          (duathlon) seulement quand la page les affiche, sinon temps total.
        - URL canoniques : `/races` et `/athletes` pour leurs variantes filtrées (`?q=…`, `?annee=…`), `/` pour
          l'accueil (avec `og:url`). `pageMetadata` (`lib/seo.ts`) est partagé par ces pages.
        - Au déploiement : renseigner `SITE_URL` (sinon URL canoniques, Open Graph et sitemaps pointent vers
          `http://localhost:3000`).
        - `www.<domaine>` redirige (308, même chemin et paramètres) vers `SITE_URL` : règle
          `redirects` de `next.config.ts`, construite au build depuis `SITE_URL` (aucune sans elle,
          ni si elle est en www). Les URL canoniques évitaient déjà le contenu en double.
        - Métadonnées dans le `<head>` pour les robots (`htmlLimitedBots`, `next.config.ts`) : par
          défaut, Next.js 16 les envoie en fin de `<body>` (« streaming metadata »), Googlebot
          compris, et Google ignorait le canonical des pages triées (`/athletes/{id}?sort_by=…`,
          « Page en double sans URL canonique », Search Console, 08/12/2026). Liste par défaut de
          Next.js plus `Googlebot` ; les visiteurs gardent le streaming.
- Déploiement (26/11/2026) : `output: "standalone"` (`next.config.ts`) et `Dockerfile` pour Coolify
  sur un VPS OVH (voir `deploiement.md`). Les variables `NEXT_PUBLIC_*` et `SITE_URL` sont lues au
  build ; une variable vide prend sa valeur par défaut (`||`), car un argument de build Docker non
  renseigné arrive vide.
- Monitoring (26/11/2026), inactif tant que les variables ne sont pas renseignées (rien n'est envoyé en
  développement) :
    - Erreurs avec Sentry (`@sentry/nextjs`) : `instrumentation.ts` (serveur : rendu, routes `/api`, proxy,
      via `onRequestError`) et `instrumentation-client.ts` (navigateur, avec la mesure des navigations).
      Échantillon de 10 % des requêtes pour la performance. Ni adresse IP, ni cookies, ni en-têtes, ni corps
      de requête envoyés (`dataCollection`). `withSentryConfig` n'est pas utilisé : pas d'envoi des source
      maps, les traces du navigateur pointent donc vers le code minifié (à ajouter au déploiement si besoin,
      avec un jeton Sentry).
    - Audience avec Umami (sans cookie, donc sans bandeau de consentement) : script chargé par
      `AnalyticsScript` (`components/shared/analytics.tsx`) dans le layout racine ; pages vues comptées par
      le script, navigations sans rechargement comprises (l'adresse complète est gardée : `?q=` de la
      recherche, filtres du classement). Événements métier déclarés dans `lib/analytics.ts` (`trackEvent`) :
        - `search` : onglet et nombre de résultats d'une recherche sur `/search` (`TrackEvent`, envoyé depuis
          la page serveur) ; 0 résultat signale un athlète ou une course manquants ;
        - `suggestion_open` : suggestion ouverte depuis un champ de recherche (athlete, club, race, search) ;
        - `simulator_open` : ouverture de « Et moi ? » sur un classement (id de la course) ;
        - `feedback_sent` : retour envoyé par la fenêtre « Un avis ? Un bug ? » (type seulement) ;
        - `its_me` : « C'est moi » (depuis le profil ou la confirmation de `/moi`) ; `race_planned` :
          « Je la cours » (depuis un classement ou une course estimée) ; `duel_open` : duel affiché, avec son
          nombre de courses communes, sans les athlètes (29/11/2026). Les boutons de formulaire passent par
          `components/shared/tracked-submit.tsx` (un composant serveur ne peut pas poser de onClick).
    - Variables (lues au build pour `NEXT_PUBLIC_*`) :
        - `SENTRY_DSN` (serveur) et `NEXT_PUBLIC_SENTRY_DSN` (navigateur), le même DSN du projet Sentry front ;
        - optionnelles : `SENTRY_ENVIRONMENT` / `NEXT_PUBLIC_SENTRY_ENVIRONMENT` (défaut `production`),
          `SENTRY_TRACES_SAMPLE_RATE` / `NEXT_PUBLIC_SENTRY_TRACES_SAMPLE_RATE` (défaut `0.1`) ;
        - `NEXT_PUBLIC_UMAMI_WEBSITE_ID` (identifiant du site dans Umami) ; `NEXT_PUBLIC_UMAMI_SCRIPT_URL`
          (défaut `https://cloud.umami.is/script.js`, à changer pour une instance Umami auto-hébergée).
- Retours des utilisateurs par e-mail (26/11/2026) :
    - Bouton flottant « Un avis ? Un bug ? » sur toutes les pages (`FeedbackButton`, layout racine) et lien
      « Signaler une erreur » en haut du classement d'une épreuve et du profil d'un athlète
      (`ReportErrorButton`), qui ouvre la fenêtre sur « Donnée fausse » avec l'épreuve ou l'athlète concerné
      (« Épreuve 767 — Duathlon Lomme 2026 (S) »). Code : `components/feedback/`, `lib/feedback.ts`.
    - Fenêtre (`FeedbackDialog`, Dialog de Base UI) : type (Bug, Donnée fausse, Idée, Avis général),
      message (5 à 2 000 caractères), e-mail facultatif pour la réponse. L'adresse complète de la page
      (simulation « Et moi ? » comprise) et la taille de la fenêtre sont jointes automatiquement.
    - `POST /api/feedback` (`app/api/feedback/route.ts`) valide le formulaire (zod) et envoie le mail avec
      l'API transactionnelle de Brevo (`fetch`, sans dépendance) ; l'e-mail de l'utilisateur devient le
      « Répondre à ». Anti-spam sans CAPTCHA : champ piège `website` (un robot qui le remplit reçoit un
      faux succès), au plus 5 envois par heure et par IP (en mémoire, remis à zéro au redéploiement).
    - Variables (serveur, lues à l'exécution) : `BREVO_API_KEY`, `FEEDBACK_TO` (destinataire),
      `FEEDBACK_FROM` (expéditeur validé dans Brevo). Sans elles, en développement, le retour est écrit
      dans la console du serveur Next ; en production, la route répond 503 et le formulaire affiche
      « Envoi indisponible ».
    - Pas de stockage en base : la publication des données remplace les tables de production en bloc.
- Mon suivi et Duel (28/11/2026, F8, F12 et F13 du retour utilisateur du 25/11/2026) :
    - **Sans compte** : le profil choisi, les courses à venir et les résultats déjà vus sont gardés dans
      des cookies du site, sur l'appareil (`lib/suivi.ts`) ; rien n'est stocké sur le serveur. `ranked_moi`
      (id d'athlète) et `ranked_prevues` (JSON : id d'épreuve, jour d'ajout, date prévue facultative, 30 au
      plus) sont `httpOnly` et écrits par les actions serveur de `app/moi/actions.ts` (formulaires, marchent
      sans JavaScript) ; `ranked_vus` (ids d'épreuves séparés par des points, 100 au plus) est écrit par le
      navigateur (`components/suivi/mark-seen.tsx`) : écrit par une action, il ferait rendre à nouveau la page
      et retirerait tout de suite les badges « Nouveau ». Durée : un an. Limite : un appareil à la fois.
    - **« C'est moi »** (`components/suivi/its-me-button.tsx`) dans la barre du haut du profil athlète ; sur le
      profil déjà choisi, il devient « Mon suivi ».
    - **Page `/moi`** (« Mon suivi » dans l'en-tête, « Suivi » sur mobile ; non indexée). Sans profil :
      « Qui es-tu ? », suggestions d'athlètes qui mènent à `/moi?choisir={id}`, confirmation « C'est bien
      toi ? », puis cookie. Avec un profil : en-tête (nom, club, nombre de nouveaux résultats, « Ce n'est pas
      moi »), puis
        - **Courses à venir** (`components/suivi/upcoming-courses.tsx`, `GET /athletes/{id}/a-venir`). Aucune
          source ne publie de calendrier : chaque course est décrite par sa **dernière édition** (date, lieu,
          classés, vainqueur, médiane) et par le dernier temps de l'athlète ici, ou à défaut sur ce format.
          Bouton « Et moi ? avec 01:28:24 » : classement de la dernière édition avec `moi_total` pré-rempli.
          Courses **déclarées** : bouton « Je la cours » (`components/suivi/plan-race-button.tsx`) dans
          l'en-tête du classement d'une épreuve, ou sur une course estimée ; date prévue modifiable, « Retirer ».
          Quand un résultat de l'athlète sur cette course paraît après le jour d'ajout, la carte passe en tête
          avec « Résultat publié ». Deux éditions d'une même course ajoutées ne font qu'une carte. Courses
          **estimées** : courses de l'athlète faites lors des trois dernières saisons de la course, prochaine
          édition supposée un an après la dernière (« Probablement en septembre 2027 · estimation »), avec la
          mention que la date réelle n'est pas connue.
        - **Mes derniers résultats** (10 plus récents, `components/suivi/recent-results.tsx`) : place sur les
          classés, top %, badge « Nouveau » pour les épreuves absentes de `ranked_vus` (aucun à la première
          visite). Un résultat ancien publié tard (nouvelle source) n'est vu que s'il est parmi les 10 plus
          récents par date de course.
        - **Mes rivaux** (6), lien « Comparer avec un autre athlète ».
      Pas d'alerte par e-mail (F13) : il faudrait stocker des adresses côté serveur.
    - **Profils et épreuves réunis** (29/11/2026) : si le profil du cookie a été réuni à un autre lors d'une
      reconstruction de la base, `/moi` suit sa redirection (`GET /redirections/athletes/{id}`), affiche le
      nouveau profil et met à jour le cookie (`components/suivi/follow-my-athlete.tsx`, action
      `replaceMyAthlete`). Une course déclarée dont l'épreuve a été retirée suit sa redirection côté API
      (`GET /athletes/{id}/a-venir`). `/duel` redirige (308) vers les nouveaux ids de A ou B.
    - **Page `/duel?a=…&b=…`** (`app/duel/page.tsx`, `components/duel/duel-view.tsx`, non indexée, partageable).
      En-tête « A 3 – 0 B » (victoires), courses en commun et écart médian au total ; **Par segment** : combien de
      fois chacun a été le plus rapide (natation, T1, vélo, T2, course à pied ; course 1, vélo, course 2 en
      duathlon), sans écart médian (retiré le 28/11/2026 ; l'API le renvoie toujours) ; **Courses communes**, la plus récente d'abord : tableau avec, pour chacun, la
      place, le temps de chaque segment publié pour l'un des deux (natation, T1, vélo, T2, course à pied ; course
      1, vélo, course 2 en duathlon) et le total, le plus rapide de chaque colonne en gras (28/11/2026) ; sur
      mobile, le tableau défile et la colonne des noms reste figée. Puis vainqueur (trophée), écart, segment
      décisif (plus grand écart) et puces d'écart par segment de la couleur du plus rapide (A orange, B bleu). « Inverser » échange A et B. Sans B : rivaux habituels de A et recherche d'un
      rival ; sans A : profil de « Mon suivi », sinon choix du premier athlète.
    - **Onglet « Duels »** du profil (`?vue=duels`) : recherche d'un rival et rivaux habituels
      (`components/duel/rival-list.tsx`, bilan « 2 – 1 sur 3 courses communes »). Sur mobile, « Progression »
      devient « Progr. » pour que les quatre onglets tiennent.
    - Choix d'un athlète (`components/suivi/athlete-picker.tsx`) : `SuggestInput` a une option `athleteHref`
      (« /duel?a=12&b={id} ») pour qu'une suggestion mène ailleurs qu'au profil ; Entrée sans suggestion, ou
      sans JavaScript, envoie `q` à la page, qui liste les athlètes trouvés (`athlete-choices.tsx`).

- Page **Confidentialité** (`/confidentialite`, `app/confidentialite/page.tsx`, 30/11/2026), liée depuis le pied de
  page, la note de « Mon suivi » et le sitemap. Éditeur : Louis Vilpoux à titre personnel ; contact
  `contact@ranked.coach`. Décrit : résultats publics des athlètes (sources, intérêt légitime, **retrait du nom
  sur demande**, fait par `transform/retraits.sql`, procédure dans `deploiement.md`), les trois
  cookies de « Mon suivi » (noms et limites lus dans `lib/suivi.ts`), Umami Cloud sans cookie, Sentry (région
  UE, sans IP ni cookies), Brevo pour les retours, hébergement OVH en France, droits et CNIL. À mettre à jour
  avec le site (nouveau cookie, nouveau service tiers) et changer `UPDATED_ON`.
- **Athlète anonyme** (nom retiré à sa demande, 30/11/2026, voir `transform/retraits.sql`) : l'API renvoie ses
  lignes de classement sous « Athlète anonyme » avec `athlete_id: null` et `anonyme: true` (`RaceResult`,
  `PodiumLeader`) ; le tableau de classement (`results-table.tsx`), la carte de format (`race-format-card.tsx`) et
  le simulateur « Et moi ? » affichent alors le nom sans lien, comme une équipe. Son profil est en 404 ; il
  n'apparaît ni dans la recherche, ni dans les suggestions, ni dans le sitemap, ni dans les rivaux.
- Page **Mentions légales** (`/mentions-legales`, `app/mentions-legales/page.tsx`, 30/11/2026), liée depuis le pied de
  page, la page Confidentialité et le sitemap : éditeur et directeur de la publication (Louis Vilpoux, particulier,
  contact `contact@ranked.coach`, sans adresse postale), hébergeur (OVH SAS, Roubaix), origine des résultats et
  caractère indicatif des statistiques, renvoi vers Confidentialité. À changer si l'éditeur ou l'hébergeur change.

En cours :
- rien.

Points connus (données) :
- Sexe prolivesport : corrigé le 19/11/2026 dans `transform/` (il était déduit de la première lettre de la catégorie,
  SE/MA/VE → S/M/V, au lieu de la colonne `sexe` de la source). Le filtre sexe et la « première femme » fonctionnent
  maintenant pour prolivesport ; les équipes mixtes (X) ont un sexe vide. fftri_t2_area garde quelques valeurs hors
  M/F (E, 4, J…, première lettre de sa catégorie), ignorées par l'API.
- prolivesport code les non-classés avec `clt = 0` ou `99991` à `99999` (et un temps `00:00:00`) : affichés « NC », placés en fin de tri, exclus des statistiques.
- prolivesport (corrigé le 19/11/2026) : l'ancien scraping copiait chaque événement sur 6 faux formats (OPEN, PTWC…)
  avec toutes les distances mélangées. Le nouveau scraping a une épreuve par fichier, et `transform/disciplines.sql`
  en déduit discipline et format (dont JEUNES et RELAIS ; format vide si rien ne permet de le savoir, ~3 % des
  résultats). Les contournements de l'API et du front (« Toutes distances », dédoublonnage OPEN, formats
  prolivesport exclus) ont été retirés. Limite : quand la lettre du nom et la distance ne concordent pas (8 %), la
  lettre l'emporte ; 18 épreuves jeunes d'événements « Triathlon / Duathlon » prennent la discipline de la catégorie.
- chronoweb (20/11/2026) : ses résultats arrivent dans la base depuis que la date est scrappée (68 491 résultats,
  504 épreuves). Le format chronoweb est le nom de l'onglet Excel (« Half Relais », « Benjamins », « 8-9 ans ») :
  `transform/disciplines.sql` en déduit discipline et format comme pour prolivesport, et le filtre Discipline
  revient à 7 valeurs. Les onglets « Détails » et les manches intermédiaires sont exclus. Format vide pour les
  onglets sans indication (« CD » d'Altriman, « Poursuite », « Super Tri », finales Speed…). Les doublons avec
  fftri_t2_area sont retirés (voir ci-dessous) : restent 55 907 résultats chronoweb sur 457 épreuves.
- 589 épreuves n'ont aucun résultat (souvent sans date, anciennes sources) : elles sont ignorées dans les formats d'une course.
- Les noms prolivesport contenaient l'année (« Triathlon Bray-Dunes 2022 ») et parfois le numéro d'édition
  (« 38e Triathlon… ») : les deux sont retirés dans `transform/` (`prolivesport_event_name`, l'année reste dans
  `year_epreuve`), ce qui relie les éditions de 41 courses. Restent séparés les noms dont la formulation change
  d'une année à l'autre (« Triathlon Bray-Dunes » / « Triathlon de Bray-Dunes »).
- Noms qui ne diffèrent que par la casse, les accents ou la ponctuation (corrigé le 20/11/2026) : 24 groupes
  (« Triathlon de l'Omois » / « Triathlon de L'omois », « Swimrun du Levézou » / « Swimrun du levezou »,
  « Cross-Duathlon du Haricot » / « Cross Duathlon du Haricot »…) sont ramenés à un seul nom par
  `transform/noms_epreuves.sql`, et leurs éditions à une seule course. Le nom gardé est le plus lisible : les
  courses fftri_t2_area qui ont aussi un nom écrit avec majuscules dans une autre source s'affichent maintenant
  ainsi (« Triathlon de Dijon », « Altriman », « Triathlon de Toulouse »).
- Noms d'athlètes (20/11/2026) : « BASSETTO Jean-Marc », « BASSETTO Jean Marc » et « BASSETTO JEAN MA » formaient
  trois profils. Tirets et apostrophes ne séparent plus deux athlètes, et 477 noms coupés par la source à une
  longueur fixe (Gérardmer 2001-2004, Embrunman 2005, Saint-Jean-de-Luz 2014-2015…) sont rattachés à l'athlète
  complet quand il n'y a qu'un candidat : 273 319 → 270 063 athlètes. La recherche coupe aussi les mots aux tirets
  (« jean-marc » cherche « jean » et « marc »).
- Homonymes d'une même épreuve (20/11/2026) : deux personnes du même nom dans une épreuve n'y gardaient qu'un
  résultat. Elles sont maintenant deux résultats et deux profils (« MEUNIER Paul », 801e et 1171e de l'Ironman de
  Vichy 2025) : 839 097 → 839 492 résultats, 392 nouveaux athlètes. Le mieux classé garde le profil commun ; l'autre
  a un profil avec cette seule épreuve (impossible de savoir à qui sont les autres courses). Les doublons de la
  source (même temps, ou ligne sans temps) restent fusionnés.
- Virgule dans les noms (20/11/2026) : chronoweb écrit souvent « NOM, Prénom » (3 462 lignes) ; « MEUNIER, Paul »
  et « MEUNIER Paul » formaient deux profils. La virgule compte maintenant comme un espace, dans la clé et dans la
  recherche : 2 268 profils rejoignent l'athlète existant (270 455 → 268 187 athlètes). Effet de bord voulu : le
  Triathlon de Dijon 2026 chronoweb, écrit en « NOM, Prénom », est reconnu comme doublon de la version fftri_t2_area
  (297 athlètes en commun sur 312) et retiré (839 492 → 839 180 résultats).
- Temps totaux faux (20/11/2026) : la source affichait au vainqueur de Tribreizh 2022 L un temps de 00:01:03 (le
  4e à 00:00:18) alors que ses segments font 04:18:04 ; « MACQ Guillaume » avait donc un meilleur temps L de
  00:01:03. Dans les 4 épreuves où les totaux ne suivent pas le classement mais où la somme des segments le suit
  (Tribreizh 2022, Saint Remy sur Durolle 2005, Roybon 2021, Paris 2022), le total est recalculé depuis les
  segments (`transform/temps_totaux.sql`). Les meilleurs temps du profil ne prennent plus que les résultats classés
  (603 temps de non-classés écartés, dont ceux de Douai 2017 S, où tous les temps sont inutilisables).
- Catégories d'âge (Q5, 25/11/2026) : chaque source publie les siennes (« MS3 », « M30-34 », « S3M », « SE »,
  « MA »…) ; l'API renvoie aussi `categorie_fftri`, code FFTRI commun (S1-S4, V1-V10, MP à JU ; SE et VE sans
  niveau). `lib/categories.ts` (ordre des âges, libellés « S3 · 30-34 ans », « Senior », « Master ») et
  `components/shared/category-cell.tsx` (code affiché, libellé et catégorie publiée au survol) servent dans le
  classement et l'historique du profil ; sans code, la catégorie de la source est affichée. Le filtre du classement
  (`?categorie=S3`), les Repères (3ᵉ de chaque catégorie, séparé par sexe dans « Tous » : « S3 H », « S3 F ») et
  « Et moi ? » (catégorie restreinte au sexe choisi, « Catégorie V1 (hommes) ») utilisent le code FFTRI. Un ancien
  lien `?categorie=MS3` filtre encore sur la catégorie de la source.
- Temps suspects (20/11/2026) : 19 temps classés restent anormalement courts (moins de la moitié du temps médian de
  l'épreuve) : Openlakes Champagne 2026 L (750e à 762e, temps d'abandon), Lacanau 2017 L (609e en 00:00:07), Ardres
  2019 Jeunes (vainqueur en 00:02:22)… Le bon temps ne peut pas être retrouvé : ils sont signalés. Le composant
  `components/shared/total-time.tsx` affiche le temps en gris précédé d'une alerte ⚠, expliquée au survol et aux
  lecteurs d'écran (« Temps anormalement court pour cette épreuve (moins de la moitié du temps médian) : probablement
  une erreur de la source. ») ; il sert dans le classement, l'historique du profil et le podium des cartes de
  format. La page de classement affiche un bandeau quand l'épreuve en contient : « Certains temps de cette épreuve
  semblent erronés dans la source. Ils sont signalés dans le classement. » Le classement reste celui de la source ;
  ces temps ne comptent pas dans les meilleurs temps du profil.
  Depuis le 25/11/2026 (Q18), un classé plus rapide que le vainqueur est aussi signalé (Openlakes Champagne 2026 :
  athlètes arrêtés avant l'arrivée, classés avec le temps de leur dernier passage) ; le message de l'alerte dit
  « moins de la moitié du temps médian, ou plus court que celui du vainqueur » et « un athlète arrêté avant
  l'arrivée ». Les Repères d'Openlakes 2026 L donnent maintenant le vrai vainqueur (03:52:32 au lieu de 02:52:57).
  Puis tout classé dont le total est plus court que celui de mieux classés (règle et rupture dans
  `transform/temps_totaux.sql`) : à Openlakes 2026 L, seuls les 428 finishers comptent dans les Repères ; les 334
  classés suivants ont l'alerte ⚠ dans le classement et l'historique, et leur temps n'est pas dans les meilleurs
  temps de leur profil. Message : « plus court que celui d'athlètes mieux classés ».
  Puis un total trop long entre deux classés (Carnac 2016 M, 11:23:46 entre deux 02:50) : le message devient
  « Temps anormal pour cette épreuve (moins de la moitié du temps médian, plus court que celui d'athlètes mieux
  classés, ou bien plus long que celui des classés voisins) : probablement une erreur de la source ou un athlète
  arrêté avant l'arrivée. »
- Natation probablement annulée (D14, 25/11/2026) : un duathlon couru à la place du triathlon habituel
  (`natation_annulee` de l'API, voir backend.md) porte l'étiquette « Natation annulée ? » dans l'historique et les
  meilleurs temps du profil (`components/shared/swim-cancelled-badge.tsx`, explication au survol), une phrase sur
  sa carte de la page course et un bandeau sur son classement (`lib/swim-cancelled.ts`) : « Natation probablement
  annulée : cette épreuve est publiée comme un duathlon, alors que l'édition précédente et la suivante de ce
  format sont des triathlons […] ». Elle reste rangée en duathlon.
- Temps intermédiaires retirés (D12, 25/11/2026) : quand la source publie des segments incohérents (colonnes
  décalées : transitions plus longues que le vélo au Duathlon Lomme 2025 et 2026 S, ou segments qui ne donnent pas
  le total), `transform/` les retire et GET /races/{id} renvoie `segments_retires`. La page de classement affiche
  alors un bandeau : « Les temps intermédiaires publiés par la source pour cette épreuve sont incohérents […]. Ils
  ne sont pas affichés ; le temps total et le classement sont gardés. » Dans la progression du profil, une note
  nomme les courses sans point sur les graphiques de segments pour cette raison (elles restent dans le
  classement en pourcentage).
- Classement publié sur un autre temps (Q18, 25/11/2026) : sur 7 épreuves (Tours N Man 2024, Bayman 2024,
  Ventouxman 2026, Chamouille 2022…), plus de 5 % des classés ont un total plus court que le classé précédent :
  départs par vagues, temps officiel ou pénalités. Le classement de la source est gardé ; la page de classement
  affiche, quand `classement_hors_ordre` de GET /races/{id} est vrai, « Le classement publié par la source ne suit
  pas l'ordre des temps totaux (…) : un athlète peut être classé devant un autre plus rapide. Le classement de la
  source est gardé ; trier par temps total donne l'ordre des temps. » La ligne « Toi » propose déjà de trier par
  temps total sur ces pages (`components/results/my-place.tsx`).
- Segments prolivesport décalés (20/11/2026) : dans une centaine d'épreuves prolivesport, les colonnes de temps
  intermédiaires étaient décalées (Moines 2021 S, vainqueur : T1 00:31:45 pour un total de 00:58:36 ; Sartrouville
  2026 Jeunes : vélo 00:00:32). Ces segments sont vidés (`transform/segments_prolivesport.sql`) : « — » pour une
  ligne isolée, et seulement la colonne du total quand toute l'épreuve est touchée (`avec_segments`). Le total et le
  classement ne changent pas.
- Liens stables (20/11/2026) : les id d'athlète et d'épreuve ne changent plus quand la base est reconstruite
  (`transform/ids_stables.sql`), les liens partagés vers `/athletes/[id]` ou `/races/[id]` restent valables. Quand
  un id a été remplacé (deux profils réunis, épreuve en double retirée), les pages `/races/[id]`,
  `/races/[id]/results` et `/athletes/[id]` redirigent (308) vers le nouvel id au lieu d'afficher la page 404
  (`lib/redirections.ts`, `GET /redirections/...`).
- Club affiché (22/11/2026) : la liste des athlètes et le profil affichaient parfois deux clubs différents pour un
  athlète qui a changé de club (VILPOUX Louis : Courbevoie dans la liste, Wasquehal sur le profil). Le club affiché
  est maintenant partout celui de sa course la plus récente (`transform/athletes_club.sql`) ; pour les rares
  athlètes sans résultat qui donne un club, la liste et le profil lisent leurs lignes dans le même ordre.
- Sexe chronoweb (22/11/2026) : 62 % des résultats chronoweb avaient un chiffre au lieu de M ou F (le premier
  caractère de leur catégorie « 14/MV3 ») et échappaient au filtre sexe du classement ; le sexe d'un athlète qui ne
  court que chez chronoweb était inconnu. Il est maintenant lu dans la catégorie (`sexe_categorie`,
  `transform/raw_data.sql`) : 47 462 résultats chronoweb sur 51 604 ont M ou F (Triathlon d'Oléron 2024 : 235
  hommes, 147 femmes, 88 sans catégorie ou en catégorie mixte).
- Lieu des épreuves fftri (22/11/2026) : les 2 219 épreuves fftri_t2_area n'avaient pas de lieu ; il est lu dans
  l'en-tête de leur page fftri (`sources/fftri_t2_area_lieux.py`) et affiché dans l'en-tête de la course
  (« Sizun (29450) » pour Tribreizh 2022).
- Noms de course (D7 du retour utilisateur du 23/11/2026) : la classe CSS `capitalize` mettait une majuscule à
  chaque mot du nom dans l'historique, les meilleurs temps, les listes de courses et la recherche, et les titres
  des pages course et classement (« Ironman Des Sables D'Olonne », « Triathlon De Quend »), alors que « Même
  course » affichait le nom lisible (« Ironman des Sables d'Olonne »). Elle est retirée : toutes les pages
  affichent le nom construit par `transform/noms_epreuves.sql`. Ne pas la remettre sur un nom de course. La
  source écrivait « Triathlon de l'argentine - Beauvais » : alias vers « Triathlon de l'Argentine - Beauvais »
  (ligne de `transform/lieux_courses.csv` mise au nouveau nom). Restent tout en majuscules 4 noms publiés ainsi
  par la source (« CROSS DUATHLON & RANDO DU HARICOT »…).
- Lieux harmonisés et corrigeables (22/11/2026) : tous les lieux sont au format « Ville (code postal) » (prolivesport
  écrivait « 62610 ARDRES 62 - Pas-de-Calais France », « nan nan nan nan ») ; dans une course, une seule écriture par
  ville ; une épreuve sans lieu prend celui de sa course. Les lieux manquants ou faux se corrigent à la main dans
  `transform/lieux_courses.csv` (voir backend.md, lieux.sql). 171 épreuves (29 courses) restent sans lieu, 13 courses
  ont des lieux différents selon l'édition (« Chantiily » / « Chantilly », « Limoges » pour Chalain).
- Clubs (corrigé le 20/11/2026) : 5 694 clubs écrits avec « ` » au lieu d'une apostrophe (« TRIATHLON CLUB
  D`HAZEBROUCK ») sont corrigés ; 1 519 valeurs qui disaient seulement « pas de club » (« NON LICENCIE », « NL »,
  « NONE », « 0 », « - », « ??? »…) sont vidées, comme les licences individuelles (« INDIVIDUEL », « LICENCE
  INDIV. », « INDIV LIGUE PAYS DE LA LOIRE »…), qui ne sont pas des clubs. Restent environ 40 % de lignes sans club :
  la source ne le donne pas.
- Noms mal encodés (corrigé le 20/11/2026) : 218 noms et 29 clubs des trois sources étaient affichés « ThÃ©o
  HANQUIEZ », « FranÃ§ois », « STADE FRANÃ§AIS ». Ils sont corrigés dans `transform/raw_data.sql`, ce qui relie aussi
  ces résultats au bon athlète (« Théo HANQUIEZ » et « HANQUIEZ Theo » ne font plus qu'un). Limite : quand la source
  avait mis le nom mal encodé en majuscules, la lettre accentuée reste en minuscule (« CRéPIN »).
- Épreuves en double le même jour (20/11/2026) : 38 sous-classements repérés par `transform/sous_classements.sql`
  (au moins 95 % de leurs athlètes dans une épreuve plus grande du même jour) : 26 « Championnat de France Fftri »
  publiés à côté de leur course hôte (Dijon 2017, Vichy 2024…), les catégories para de Cabourg 2025, « Open » et
  « Jeunes » dans le « Full » des Moines 2020, les finales de l'Aquathlon de Limoges 2017… Ils restent visibles sur
  leur page, avec la mention « Sous-classement d'une autre épreuve du même jour : non compté dans les profils » ;
  leurs 7 680 résultats déjà présents dans la grande épreuve ne comptent plus deux fois dans les profils (course,
  historique, meilleurs temps). 2 doublons identiques sont supprimés (Altriman 2021 « Aquathlon 6-9 » / « 8-11 »,
  Pilon 2022 « Poursuite » / « XS Poursuite »).
- Classements hommes et femmes publiés comme deux épreuves (D9 du second retour utilisateur du 23/11/2026) :
  « S Masculin » et « S Feminin » du Duathlon de Sainte Aldegonde 2025 étaient deux épreuves au format S ; les
  repères et « Et moi ? » de l'épreuve S ne comptaient que les hommes, sans choix Hommes / Femmes, et la carte du
  format n'avait pas de première femme. 109 épreuves de ce type sont réunies par `transform/epreuves_sexe.sql`
  (voir backend.md) : une carte par format sur la page course (« S », 291 participants, vainqueur et première
  femme), repères Tous / Hommes / Femmes, classement général par temps (la place publiée par la source, chez
  les hommes ou chez les femmes, reste dans `rang_sexe`). Les anciens liens vers l'épreuve qui disparaît
  redirigent (308) vers l'épreuve réunie.
- Épreuves sans temps (20/11/2026) : 270 épreuves prolivesport (17 584 résultats, ex. Cross-Duathlon du Haricot
  2016-2021, Chamouille 2017 et 2019) n'ont ni temps total ni classement dans la source. Les temps ne sont pas
  recalculés à partir des segments : chez prolivesport, même quand le total existe, la somme des segments ne lui
  correspond à 2 s près que dans 60 % des cas (colonnes parfois décalées). L'API marque ces épreuves `sans_temps`
  (`races_without_time` : ni temps total ni classement valides ; une épreuve classée sans total, comme Bayman 2024,
  garde son classement). La page de l'épreuve devient une liste de participants par ordre alphabétique, avec un
  message, sans colonne de classement ni de temps total et sans tri par temps ; la carte du format affiche « Temps
  et classement non publiés par la source » au lieu du podium. Partout ailleurs, un temps à 00:00:00 est vidé dans
  `transform/results.sql` et s'affiche « — ».
- Temps chronoweb (corrigé le 20/11/2026) : 17 % des temps gardaient les fractions de seconde de la cellule Excel
  (« 01:29:09.357000 »), ce qui faussait l'affichage et le tri par temps. Ils sont tronqués à la seconde ; les « ? »
  et 39 dates Excel prises pour des temps intermédiaires (Aquathlon de Limoges 2017) sont vidés.
- Filtre sexe de la liste des athlètes (corrigé le 20/11/2026) : il utilisait le sexe d'une seule ligne de
  l'athlète, qui pouvait venir d'un résultat mal renseigné (« MARTIN Nicolas », 125 résultats M, listé parmi les
  femmes à cause d'une catégorie fftri « FH »). Il suit désormais le sexe du profil, le plus fréquent dans ses
  résultats (`transform/athletes_sexe.sql`).
- Éditions d'une même course sous des noms différents (corrigé le 20/11/2026) : `transform/noms_epreuves.sql`
  regroupe aussi les noms qui ne diffèrent que par les petits mots, « open », le jour ou l'ordre des mots
  (« Triathlon Bray-Dunes » / « Triathlon de Bray-Dunes », « Triathlon Open Quiberon - Samedi », « Touquet Bike &
  Run » / « Bike & Run Le Touquet »), plus quelques alias écrits à la main (Audomarois, Noyon, Triath'Elles,
  Chtriman, Le Touquet, Quiberon) : 504 → 472 noms de course. Puis (Q11) « St », « Ste » et « Sainte » comptent pour
  « Saint » : « Duathlon de Saint Aldegonde » et « … de Sainte Aldegonde » forment une seule course, « Duathlon de
  Sainte Aldegonde - Pays de Mormal » (2023-2026) : 471 noms. Les noms fftri_t2_area en minuscules sont mis en forme
  (« Triathlon Jura Vouglans », « Triathlon d'Angouleme ») ; leurs accents manquent toujours.
- Équipes (19/11/2026) : en bike&run et en relais, une ligne prolivesport peut être une équipe (5 683 lignes)
  ou une seule personne (770 lignes). Les équipes sont affichées sans lien (« MEEUS Theo & MOREAU TEOPHANE »,
  « LES PELUCHOS »), avec « Équipe gagnante » sur la page course et une colonne « Équipe » dans le classement ;
  elles n'ont ni profil ni place dans la liste des athlètes ou la recherche. Les équipiers ne retrouvent pas encore
  ces résultats dans leur profil (il faudrait garder prénom et nom séparés au scraping et relier un résultat à
  plusieurs athlètes).
- Équipes chronoweb (20/11/2026) : chaque ligne d'un relais ou d'un bike&run chronoweb est une équipe (3 931
  lignes). Elle est affichée sans lien, sous son nom d'équipe (« Les Galope Chenaux ») ou avec ses équipiers
  (« FLINOIS ANTHONY & PICHONNIER GUILLAUME (COT SENIOR) ») ; environ 3 700 faux profils d'athlète disparaissent.
  Les 4 lignes chronoweb sans nom sont exclues.
- Doublons prolivesport / fftri_t2_area (corrigé le 19/11/2026) : une épreuve publiée par les deux sources est
  reconnue à ses participants (dates à un jour près, au moins la moitié des athlètes en commun) et seule la version
  fftri_t2_area est gardée (`transform/doublons_sources.sql`, 60 épreuves retirées, trace dans la table
  `doublons_sources`). Les épreuves que seul prolivesport publie (souvent XS, S, jeunes, relais) restent, sous le
  nom fftri_t2_area de la course, pour toutes les années de leur nom prolivesport : la course n'apparaît qu'une fois
  (ex. Étaples : 7 courses au lieu de 11). Le nom affiché est donc celui de fftri_t2_area (« triathlon d etaples
  sur mer »), et une course mixte peut prendre le nom de sa partie fftri (« Triathlon/Duathlon des Géants - Douai »
  → « duathlon de douai »).
- Doublons chronoweb / fftri_t2_area (corrigé le 20/11/2026) : même règle et même choix (fftri_t2_area gardé, 84 %
  de participants classés chez chronoweb sur ces doublons contre 97 %). 47 épreuves retirées (Half, M, Altriman…
  d'Altriman, Extrememan, Dijon, Vouglans, Toulouse…) ; les autres épreuves chronoweb de 14 courses prennent le nom
  fftri_t2_area (« Triathlon de Vouglans » → « triathlon jura vouglans »), ce qui relie aussi « Extrememan »,
  « Extrememan Narbonne » et « Extreme-man de Narbonne ».
- Des lieux d'épreuve contiennent "nan" (valeurs vides converties en texte au scraping, ex. « nan Cabourg nan nan ») :
  l'API les retire (`clean_lieu`).
- Le serveur de dev Turbopack ne voit parfois pas une nouvelle fonction exportée par `lib/api.ts` (« … is not a function »
  alors que `tsc` et `next build` passent) : redémarrer `npm run dev` règle le problème.
- Les identifiants d'athlètes (`unified_id`) changent à chaque relance du pipeline `transform/` : les liens vers
  `/athletes/[id]` ne sont pas stables dans le temps (ceux des courses le sont).
- Une course ou un athlète inexistant renvoie le statut HTTP 200 (et non 404) : avec le rendu en streaming
  (`cacheComponents`), l'en-tête est déjà envoyé quand l'API répond 404. La page affiche quand même la 404 et
  porte `noindex`, ce que les moteurs de recherche respectent. Les URL inconnues (`/inconnu`) renvoient bien 404.
- La recherche d'athlètes parcourt les 1,4 M lignes de `athletes` sans index (~200 ms) : un index trigramme
  (`pg_trgm`) sur `athlete_key` l'accélérerait si le volume augmente.