import type {
  AthleteProfile,
  AthleteProgression,
  AthleteResultsQuery,
  AthleteResultsResponse,
} from "@/types/athlete";
import type { Duel, RivalsResponse } from "@/types/duel";
import type { UpcomingResponse } from "@/types/suivi";
import type { Race, RaceEvent, RaceStats, RaceTimes, RaceTrends } from "@/types/race";
import type {
  AthleteListResponse,
  CourseListResponse,
  EventListResponse,
  SearchResponse,
  SuggestResponse,
  SuggestType,
  SearchType,
} from "@/types/search";
import type { RaceResultsQuery, RaceResultsResponse } from "@/types/result";
import { connection } from "next/server";

/** Adresse de l'API, sans « / » final (sinon les chemins deviendraient « //courses »). */
export const API_BASE_URL = process.env.API_BASE_URL?.replace(/\/+$/, "");

export class ApiError extends Error {
  constructor(
    public readonly status: number,
    message: string
  ) {
    super(message);
    this.name = "ApiError";
  }
}

/** Appel GET commun vers l'API FastAPI : gère l'URL de base et les erreurs HTTP. */
async function apiGet<T>(path: string, params?: URLSearchParams): Promise<T> {
  // Données lues à chaque requête, jamais au build : le build ne dépend pas de l'API, et les
  // sitemaps et robots.txt suivent les données publiées sans redéployer le front.
  await connection();

  if (!API_BASE_URL) {
    throw new Error("La variable API_BASE_URL est manquante.");
  }

  const search = params?.toString();
  const response = await fetch(`${API_BASE_URL}${path}${search ? `?${search}` : ""}`, {
    cache: "no-store",
  });

  if (!response.ok) {
    throw new ApiError(
      response.status,
      `Erreur API : ${response.status} ${response.statusText}`
    );
  }

  return response.json();
}

/** Id qui remplace un ancien id d'épreuve ou d'athlète (GET /redirections), ou null. */
export async function getRedirection(
  kind: "races" | "athletes",
  oldId: string
): Promise<number | null> {
  try {
    return (await apiGet<{ id: number }>(`/redirections/${kind}/${oldId}`)).id;
  } catch (error) {
    if (error instanceof ApiError && error.status === 404) return null;
    throw error;
  }
}

// Sitemaps (app/sitemap.ts, app/athletes/sitemap.ts, app/robots.ts).

export interface SitemapPage {
  id: number;
  date: string | null;
}

/** Pages course (une par nom + année) et pages classement (une par épreuve). */
export function getSitemapRaces(): Promise<{ events: SitemapPage[]; rankings: SitemapPage[] }> {
  return apiGet("/sitemap/races");
}

/** Nombre d'athlètes avec un profil et nombre de fichiers sitemap (50 000 URL chacun). */
export function getSitemapAthletesCount(): Promise<{ total: number; pages: number }> {
  return apiGet("/sitemap/athletes/count");
}

/** Id des athlètes avec un profil, tranche `page` (0, 1, 2…). */
export function getSitemapAthletes(page: number): Promise<number[]> {
  return apiGet(`/sitemap/athletes/${page}`);
}

/** Repères de niveau d'une épreuve : vainqueur, podium, top 10/25/50 %, catégories… */
export function getRaceStats(raceId: string): Promise<RaceStats> {
  return apiGet<RaceStats>(`/races/${raceId}/stats`);
}

/** Tendances de la course entre éditions, par discipline et format. */
export function getRaceTrends(raceId: string): Promise<RaceTrends> {
  return apiGet<RaceTrends>(`/races/${raceId}/trends`);
}

/** Progression de l'athlète par discipline et format (courses classées, au moins deux). */
export function getAthleteProgression(athleteId: string): Promise<AthleteProgression> {
  return apiGet<AthleteProgression>(`/athletes/${athleteId}/progression`);
}

/** Temps des classés (simulateur « Et moi ? ») ; relayé au navigateur par app/api/races/[id]/times. */
export function getRaceTimes(raceId: string): Promise<RaceTimes> {
  return apiGet<RaceTimes>(`/races/${raceId}/times`);
}

export function getRace(raceId: string): Promise<Race> {
  return apiGet<Race>(`/races/${raceId}`);
}

interface RaceListQuery {
  /** Recherche dans le nom ou la ville (2 caractères min.) ; absente : toutes les courses. */
  q?: string | null;
  year: string | null;
  discipline: string | null;
  format: string | null;
  limit: number;
  offset: number;
}

/** Paramètres communs à GET /events et GET /courses. */
function raceListParams(filters: RaceListQuery): URLSearchParams {
  const params = new URLSearchParams({
    limit: String(filters.limit),
    offset: String(filters.offset),
  });
  if (filters.q) params.set("q", filters.q);
  if (filters.year) params.set("year", filters.year);
  if (filters.discipline) params.set("type_epreuve", filters.discipline);
  if (filters.format) params.set("format_epreuve", filters.format);
  return params;
}

/** Liste des éditions (nom + année), les plus récentes d'abord (GET /events). */
export function listEvents(filters: RaceListQuery): Promise<EventListResponse> {
  return apiGet<EventListResponse>("/events", raceListParams(filters));
}

/** Liste des courses, une ligne par course avec ses éditions (GET /courses). */
export function listCourses(filters: RaceListQuery): Promise<CourseListResponse> {
  return apiGet<CourseListResponse>("/courses", raceListParams(filters));
}

/** Filtres d'une liste repris par ses suggestions (paramètres de GET /suggest). */
export const SUGGEST_FILTERS = ["s", "year", "type_epreuve", "format_epreuve"] as const;
export type SuggestFilters = Partial<Record<(typeof SUGGEST_FILTERS)[number], string | null>>;

/** Suggestions d'un champ de recherche : 5 athlètes et/ou 5 courses (GET /suggest). */
export function suggest(
  q: string,
  type: SuggestType = "all",
  filters: SuggestFilters = {}
): Promise<SuggestResponse> {
  const params = new URLSearchParams({ q, type });
  for (const [name, value] of Object.entries(filters)) {
    if (value) params.set(name, value);
  }
  return apiGet<SuggestResponse>("/suggest", params);
}

/** Liste des athlètes, les plus actifs d'abord (GET /athletes). */
export function listAthletes(filters: {
  q: string | null;
  sexe: "M" | "F" | null;
  club: string | null;
  clubExact: boolean;
  limit: number;
  offset: number;
}): Promise<AthleteListResponse> {
  const params = new URLSearchParams({
    limit: String(filters.limit),
    offset: String(filters.offset),
  });
  if (filters.q) params.set("q", filters.q);
  if (filters.sexe) params.set("s", filters.sexe);
  if (filters.club) params.set("club", filters.club);
  if (filters.club && filters.clubExact) params.set("club_exact", "true");
  return apiGet<AthleteListResponse>("/athletes", params);
}

/** Recherche globale d'athlètes et de courses (GET /search). */
export function searchSite(
  q: string,
  type: SearchType,
  limit: number,
  offset: number
): Promise<SearchResponse> {
  const params = new URLSearchParams({
    q,
    type,
    limit: String(limit),
    offset: String(offset),
  });
  return apiGet<SearchResponse>("/search", params);
}

export function getRaceEvent(raceId: string): Promise<RaceEvent> {
  return apiGet<RaceEvent>(`/races/${raceId}/event`);
}

export function getRaceCategories(raceId: string): Promise<string[]> {
  return apiGet<string[]>(`/races/${raceId}/categories`);
}

export function getRaceResults(
  raceId: string,
  query: RaceResultsQuery
): Promise<RaceResultsResponse> {
  const params = new URLSearchParams({
    limit: String(query.limit),
    offset: String(query.offset),
    sort_by: query.sortBy,
    order: query.order,
  });

  if (query.sexe) params.set("s", query.sexe);
  if (query.categorie) params.set("categorie", query.categorie);
  if (query.q) params.set("q", query.q);

  return apiGet<RaceResultsResponse>(`/races/${raceId}/results`, params);
}

export function getAthlete(athleteId: string): Promise<AthleteProfile> {
  return apiGet<AthleteProfile>(`/athletes/${athleteId}`);
}

export function getAthleteResults(
  athleteId: string,
  query: AthleteResultsQuery
): Promise<AthleteResultsResponse> {
  const params = new URLSearchParams({
    limit: String(query.limit),
    offset: String(query.offset),
    sort_by: query.sortBy,
    order: query.order,
  });

  if (query.year) params.set("year_epreuve", query.year);
  if (query.discipline) params.set("type_epreuve", query.discipline);

  return apiGet<AthleteResultsResponse>(`/athletes/${athleteId}/results`, params);
}

// Duel et suivi (pages /duel et /moi).

/** Duel entre deux athlètes sur leurs épreuves communes (A = athleteId, B = otherId). */
export function getDuel(athleteId: string, otherId: string): Promise<Duel> {
  return apiGet<Duel>(`/athletes/${athleteId}/duel/${otherId}`);
}

/** Athlètes croisés le plus souvent, avec le bilan des places. */
export function getRivals(athleteId: string, limit = 10): Promise<RivalsResponse> {
  return apiGet<RivalsResponse>(
    `/athletes/${athleteId}/rivaux`,
    new URLSearchParams({ limit: String(limit) })
  );
}

/** Courses à venir : déclarées (`plannedRaceIds`) et estimées. */
export function getUpcoming(athleteId: string, plannedRaceIds: number[]): Promise<UpcomingResponse> {
  const params = new URLSearchParams();
  for (const raceId of plannedRaceIds) params.append("prevues", String(raceId));
  return apiGet<UpcomingResponse>(`/athletes/${athleteId}/a-venir`, params);
}
