// « Mon suivi » (/moi) sans compte : le profil choisi (« C'est moi »), les courses à venir
// déclarées et les résultats déjà vus sont gardés dans des cookies du site, sur l'appareil de
// l'utilisateur. Rien n'est stocké sur le serveur. Lecture côté serveur (pages) ; écriture par
// les actions serveur de app/moi/actions.ts.
import { cookies } from "next/headers";

/** Id de l'athlète choisi par « C'est moi ». */
export const MY_ATHLETE_COOKIE = "ranked_moi";
/** Courses à venir déclarées (JSON, voir PlannedRace). */
export const PLANNED_RACES_COOKIE = "ranked_prevues";
/** Épreuves des derniers résultats déjà vus sur /moi (ids séparés par des points). */
export const SEEN_RESULTS_COOKIE = "ranked_vus";

/** Durée de vie des cookies : un an, prolongée à chaque modification. */
export const SUIVI_COOKIE_MAX_AGE = 60 * 60 * 24 * 365;
/** Limites, pour rester loin des 4 Ko d'un cookie (et de la limite de l'API). */
export const MAX_PLANNED_RACES = 30;
export const MAX_SEEN_RESULTS = 100;

/** Une course à venir déclarée : une épreuve passée dont on compte courir la prochaine édition. */
export interface PlannedRace {
  /** Id d'une épreuve de la course (l'API retrouve sa dernière édition). */
  id: number;
  /** Jour de l'ajout (AAAA-MM-JJ) : un résultat sur cette course après ce jour est « arrivé ». */
  ajout: string;
  /** Date prévue, saisie par l'utilisateur (AAAA-MM-JJ). */
  date?: string;
}

const DATE_PATTERN = /^\d{4}-\d{2}-\d{2}$/;

export function isIsoDate(value: unknown): value is string {
  return typeof value === "string" && DATE_PATTERN.test(value);
}

export function parseAthleteId(value: string | undefined): number | null {
  if (!value || !/^\d{1,9}$/.test(value)) return null;
  const id = Number(value);
  return id > 0 ? id : null;
}

/** Courses déclarées lues dans le cookie ; une valeur abîmée est ignorée. */
export function parsePlannedRaces(value: string | undefined): PlannedRace[] {
  if (!value) return [];
  try {
    const parsed: unknown = JSON.parse(value);
    if (!Array.isArray(parsed)) return [];
    const races: PlannedRace[] = [];
    for (const item of parsed) {
      if (typeof item !== "object" || item === null) continue;
      const { id, ajout, date } = item as Record<string, unknown>;
      if (typeof id !== "number" || !Number.isInteger(id) || id <= 0 || !isIsoDate(ajout)) {
        continue;
      }
      if (races.some((race) => race.id === id)) continue;
      races.push(isIsoDate(date) ? { id, ajout, date } : { id, ajout });
    }
    return races.slice(0, MAX_PLANNED_RACES);
  } catch {
    return [];
  }
}

export function parseSeenResults(value: string | undefined): Set<number> | null {
  if (value === undefined) return null; // première visite : rien n'est « nouveau »
  return new Set(
    value
      .split(".")
      .map(Number)
      .filter((id) => Number.isInteger(id) && id > 0)
  );
}

export interface SuiviState {
  athleteId: number | null;
  planned: PlannedRace[];
  /** null : /moi n'a encore jamais été ouverte avec ce profil. */
  seen: Set<number> | null;
}

/** État du suivi lu dans les cookies de la requête. */
export async function readSuivi(): Promise<SuiviState> {
  const store = await cookies();
  return {
    athleteId: parseAthleteId(store.get(MY_ATHLETE_COOKIE)?.value),
    planned: parsePlannedRaces(store.get(PLANNED_RACES_COOKIE)?.value),
    seen: parseSeenResults(store.get(SEEN_RESULTS_COOKIE)?.value),
  };
}

/** Jour courant AAAA-MM-JJ (heure de Paris), pour la date d'ajout d'une course. */
export function todayIso(): string {
  return new Intl.DateTimeFormat("sv-SE", { timeZone: "Europe/Paris" }).format(new Date());
}
