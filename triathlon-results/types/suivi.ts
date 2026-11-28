// Types alignés sur GET /athletes/{id}/a-venir (api/main.py), page « Mon suivi » (/moi).

export interface UpcomingAthleteResult {
  race_id: number;
  name_epreuve: string | null;
  date: string | null;
  year: string | null;
  /** null si non classé. */
  clt: number | null;
  classes: number;
  /** null si pas de temps valide. */
  total: string | null;
}

/** Une course à venir, décrite par sa dernière édition (même nom, discipline et format). */
export interface UpcomingCourse {
  race_id: number;
  name_epreuve: string | null;
  type_epreuve: string | null;
  format_epreuve: string | null;
  date: string | null;
  year: string | null;
  lieu: string | null;
  classes: number;
  meilleur: string | null;
  mediane: string | null;
  /** Dernier résultat de l'athlète sur cette course (même sans temps). */
  mon_dernier_ici: UpcomingAthleteResult | null;
  /** Dernier temps classé de l'athlète sur ce format, toutes courses : pré-remplit « Et moi ? ». */
  mon_dernier_format: UpcomingAthleteResult | null;
}

export interface PlannedCourse extends UpcomingCourse {
  /** Épreuve déclarée (gardée dans le cookie), pas forcément la dernière édition. */
  prevue_id: number;
}

export interface EstimatedCourse extends UpcomingCourse {
  /** Mois probable de la prochaine édition (« 2027-06 ») : une estimation, pas une date. */
  mois_estime: string;
}

export interface UpcomingResponse {
  id: number;
  prevues: PlannedCourse[];
  /** Épreuves déclarées qui n'existent plus. */
  inconnues: number[];
  estimees: EstimatedCourse[];
}
