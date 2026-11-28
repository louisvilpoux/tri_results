// Types alignés sur GET /athletes/{id}/duel/{autre_id} et GET /athletes/{id}/rivaux
// (api/main.py). Les écarts sont en secondes : temps de A moins temps de B (négatif : A plus
// rapide).

export type DuelSide = "a" | "b";

export interface DuelAthlete {
  id: number;
  nom: string | null;
  club: string | null;
  sexe: "M" | "F" | null;
}

export interface DuelResult {
  /** Place officielle, null si non classé. */
  clt: number | null;
  total: string | null;
  temps_suspect: boolean;
  /** Temps valides par clé de segment (swim, t1, bike, t2, run ; run1, run2 en duathlon). */
  segments: Record<string, string>;
}

export interface DuelSegmentGap {
  key: string;
  label: string;
  ecart: number;
}

export interface DuelCourse {
  race_id: number;
  name_epreuve: string | null;
  date: string | null;
  year: string | null;
  type_epreuve: string | null;
  format_epreuve: string | null;
  natation_annulee: boolean;
  classes: number;
  a: DuelResult;
  b: DuelResult;
  /** Meilleure place officielle ; null : aucun des deux classé, ou même place. */
  vainqueur: DuelSide | null;
  /** Écart au total (null si un total manque ou est suspect). */
  ecart: number | null;
  /** Segments où les deux temps sont valides. */
  segments: DuelSegmentGap[];
  /** Segment au plus grand écart. */
  segment_decisif: string | null;
}

export interface DuelSegmentSummary {
  key: string;
  label: string;
  courses: number;
  plus_rapide_a: number;
  plus_rapide_b: number;
  ecart_median: number | null;
}

export interface Duel {
  a: DuelAthlete;
  b: DuelAthlete;
  bilan: {
    courses: number;
    victoires_a: number;
    victoires_b: number;
    sans_vainqueur: number;
    ecart_median: number | null;
    courses_avec_ecart: number;
  };
  segments: DuelSegmentSummary[];
  /** La plus récente d'abord. */
  courses: DuelCourse[];
}

export interface Rival {
  id: number;
  nom: string | null;
  club: string | null;
  /** Épreuves courues ensemble. */
  courses: number;
  /** Courses où l'athlète du profil a fini devant ce rival. */
  victoires: number;
  defaites: number;
  derniere_date: string | null;
}

export interface RivalsResponse {
  id: number;
  items: Rival[];
}
