"use server";

// Actions de « Mon suivi » : écrivent les cookies décrits dans lib/suivi.ts. Elles marchent
// aussi sans JavaScript (formulaires). Modifier un cookie dans une action fait rendre à nouveau
// la page courante. Le cookie des résultats vus est écrit par le navigateur
// (components/suivi/mark-seen.tsx), pour que les badges « Nouveau » restent affichés.
import { cookies } from "next/headers";
import { redirect } from "next/navigation";

import {
  MAX_PLANNED_RACES,
  MY_ATHLETE_COOKIE,
  PLANNED_RACES_COOKIE,
  SEEN_RESULTS_COOKIE,
  SUIVI_COOKIE_MAX_AGE,
  isIsoDate,
  parseAthleteId,
  readSuivi,
  todayIso,
  type PlannedRace,
} from "@/lib/suivi";

const COOKIE_OPTIONS = {
  path: "/",
  maxAge: SUIVI_COOKIE_MAX_AGE,
  sameSite: "lax",
  httpOnly: true,
  secure: process.env.NODE_ENV === "production",
} as const;

async function savePlanned(planned: PlannedRace[]): Promise<void> {
  (await cookies()).set(
    PLANNED_RACES_COOKIE,
    JSON.stringify(planned.slice(0, MAX_PLANNED_RACES)),
    COOKIE_OPTIONS
  );
}

/** « C'est moi » : ce profil devient celui de /moi ; les résultats vus repartent de zéro. */
export async function setMyAthlete(athleteId: number): Promise<void> {
  const id = parseAthleteId(String(athleteId));
  if (id === null) return;
  const store = await cookies();
  store.set(MY_ATHLETE_COOKIE, String(id), COOKIE_OPTIONS);
  store.delete(SEEN_RESULTS_COOKIE);
  redirect("/moi");
}

/**
 * Remplace le profil du cookie par celui qui le remplace (deux profils réunis), sans changer de
 * page ni effacer les résultats vus : le profil réuni contient ceux de l'ancien.
 */
export async function replaceMyAthlete(athleteId: number): Promise<void> {
  const id = parseAthleteId(String(athleteId));
  if (id === null) return;
  (await cookies()).set(MY_ATHLETE_COOKIE, String(id), COOKIE_OPTIONS);
}

/** Oublie le profil choisi (les courses déclarées restent). */
export async function forgetMyAthlete(): Promise<void> {
  const store = await cookies();
  store.delete(MY_ATHLETE_COOKIE);
  store.delete(SEEN_RESULTS_COOKIE);
  redirect("/moi");
}

/** Ajoute une épreuve aux courses à venir (sans effet si elle y est déjà). */
export async function addPlannedRace(raceId: number): Promise<void> {
  if (!Number.isInteger(raceId) || raceId <= 0) return;
  const { planned } = await readSuivi();
  if (planned.some((race) => race.id === raceId)) return;
  if (planned.length >= MAX_PLANNED_RACES) return;
  await savePlanned([...planned, { id: raceId, ajout: todayIso() }]);
}

/** Retire une course à venir : toutes les épreuves ajoutées qui mènent à cette course. */
export async function removePlannedRace(raceIds: number[]): Promise<void> {
  const { planned } = await readSuivi();
  await savePlanned(planned.filter((race) => !raceIds.includes(race.id)));
}

/** Date prévue d'une course déclarée (champ date du formulaire ; vide : retire la date). */
export async function setPlannedDate(raceId: number, formData: FormData): Promise<void> {
  const value = formData.get("date");
  const { planned } = await readSuivi();
  await savePlanned(
    planned.map((race) => {
      if (race.id !== raceId) return race;
      const withoutDate: PlannedRace = { id: race.id, ajout: race.ajout };
      return isIsoDate(value) ? { ...withoutDate, date: value } : withoutDate;
    })
  );
}
