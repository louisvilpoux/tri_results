-- Noms retirés du site à la demande des athlètes (page /confidentialite du site).
--
-- Deux listes écrites à la main, versionnées, chargées par run_sql.py dans des tables
-- temporaires juste avant ce script (séparateur « ; ») :
--   - transform/retraits_athletes.csv (athlete_id;date_demande;note) : l'id du profil, tel
--     qu'il apparaît dans le lien /athletes/{id} envoyé par la personne ;
--   - transform/retraits_equipes.csv (epreuve_id;nom_equipe;date_demande;note) : un résultat
--     d'équipe (bike&run, relais), qui n'a pas de profil : l'id de l'épreuve (lien
--     /races/{id}) et le nom de l'équipe tel qu'affiché dans le classement.
--
-- Les id sont stables d'une reconstruction à l'autre (ids_stables.sql). Un id qui a été réuni
-- à un autre depuis la demande suit sa redirection (table redirections, déjà aplatie : un seul
-- saut). Un id d'athlète inconnu arrête la reconstruction, pour qu'une faute de frappe ne laisse
-- pas un nom en ligne sans que personne ne le voie.
--
-- Ce qui change :
--   - athletes : toutes les lignes de l'athlète (unified_id) passent à anonyme, nom
--     « Athlète anonyme », sans club ni clé de nom (la recherche cherche dans cette clé) ;
--   - results : ses résultats restent dans les classements (rang, temps, catégorie), marqués
--     anonyme, nom « Athlète anonyme », sans club ni url (la page de la source, qui donne le
--     nom). Une équipe devient « Équipe anonyme ».
-- L'API ne donne ni profil, ni lien, ni suggestion pour un athlète anonyme (voir backend.md).
--
-- Seules les tables publiées (races, athletes, results, redirections) sont modifiées : le nom
-- reste dans les tables brutes (raw_*) et dans ids_stables, qui ne quittent pas la base locale.
-- Exécuté en fin de chaîne, après noms_affiches.sql (rien ne relit le nom ensuite).

DO $$
DECLARE
    inconnus text;
BEGIN
    SELECT string_agg(d.athlete_id, ', ')
    INTO inconnus
    FROM retraits_athletes d
    WHERE NOT EXISTS (
        SELECT 1 FROM ids_stables s
        WHERE s.type = 'athlete' AND s.id::text = btrim(d.athlete_id)
    )
      AND NOT EXISTS (
        SELECT 1 FROM redirections r
        WHERE r.type = 'athlete' AND r.ancien_id::text = btrim(d.athlete_id)
    );
    IF inconnus IS NOT NULL THEN
        RAISE EXCEPTION 'retraits_athletes.csv : id d''athlète inconnu(s) : %', inconnus;
    END IF;
END $$;

CREATE TEMPORARY TABLE athletes_retires AS
SELECT DISTINCT COALESCE(r.nouvel_id, btrim(d.athlete_id)::int) AS athlete_id
FROM retraits_athletes d
LEFT JOIN redirections r ON r.type = 'athlete' AND r.ancien_id = btrim(d.athlete_id)::int;

UPDATE athletes
SET anonyme = true, nom = 'Athlète anonyme', club = NULL, athlete_key = NULL
WHERE unified_id IN (SELECT athlete_id FROM athletes_retires);

UPDATE results
SET anonyme = true, nom_athlete = 'Athlète anonyme', club = NULL, url = NULL
WHERE NOT equipe
  AND athlete_id IN (SELECT athlete_id FROM athletes_retires);

-- Équipes : même épreuve (après redirection) et même nom, à la casse et aux espaces près.
CREATE TEMPORARY TABLE equipes_retirees AS
SELECT
    d.epreuve_id || ' ' || d.nom_equipe AS ligne,
    x.id AS result_id
FROM retraits_equipes d
LEFT JOIN redirections r ON r.type = 'epreuve' AND r.ancien_id = btrim(d.epreuve_id)::int
LEFT JOIN results x
  ON x.equipe
 AND x.epreuve_id = COALESCE(r.nouvel_id, btrim(d.epreuve_id)::int)
 AND lower(regexp_replace(btrim(x.nom_athlete), '\s+', ' ', 'g'))
     = lower(regexp_replace(btrim(d.nom_equipe), '\s+', ' ', 'g'));

-- Une ligne qui ne trouve aucune équipe arrête la reconstruction, comme un id inconnu.
DO $$
DECLARE
    inconnues text;
BEGIN
    SELECT string_agg(ligne, ', ') INTO inconnues FROM equipes_retirees WHERE result_id IS NULL;
    IF inconnues IS NOT NULL THEN
        RAISE EXCEPTION 'retraits_equipes.csv : équipe(s) introuvable(s) : %', inconnues;
    END IF;
END $$;

UPDATE results
SET anonyme = true, nom_athlete = 'Équipe anonyme', club = NULL, url = NULL
WHERE id IN (SELECT result_id FROM equipes_retirees);

DROP TABLE athletes_retires, equipes_retirees;
