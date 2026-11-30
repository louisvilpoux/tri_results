import type { Metadata } from "next";
import type { ReactNode } from "react";
import Link from "next/link";
import { ArrowLeft, CalendarClock, History, Swords, UserCheck } from "lucide-react";

import { forgetMyAthlete, setMyAthlete } from "@/app/moi/actions";
import { RivalList } from "@/components/duel/rival-list";
import { TrackedSubmit } from "@/components/shared/tracked-submit";
import { AthleteChoices } from "@/components/suivi/athlete-choices";
import { AthletePicker } from "@/components/suivi/athlete-picker";
import { FollowMyAthlete } from "@/components/suivi/follow-my-athlete";
import { MarkSeen } from "@/components/suivi/mark-seen";
import { RecentResults } from "@/components/suivi/recent-results";
import { UpcomingCourses } from "@/components/suivi/upcoming-courses";
import {
  ApiError,
  getAthlete,
  getAthleteResults,
  getRedirection,
  getRivals,
  getUpcoming,
  listAthletes,
} from "@/lib/api";
import { OPEN_GRAPH_DEFAULTS } from "@/lib/seo";
import {
  MAX_SEEN_RESULTS,
  SEEN_RESULTS_COOKIE,
  SUIVI_COOKIE_MAX_AGE,
  parseAthleteId,
  readSuivi,
  type SuiviState,
} from "@/lib/suivi";
import type { AthleteProfile, AthleteResult } from "@/types/athlete";
import type { Rival } from "@/types/duel";
import type { AthleteHit } from "@/types/search";
import type { UpcomingResponse } from "@/types/suivi";

interface PageProps {
  // choisir : athlète à confirmer (« C'est bien toi ? ») ; q : recherche sans suggestion choisie
  searchParams: Promise<{ choisir?: string; q?: string }>;
}

const DESCRIPTION =
  "Tes courses passées et à venir, tes nouveaux résultats et tes rivaux habituels, sans compte : " +
  "ton profil est gardé sur cet appareil.";

// Page propre à chaque visiteur (cookies) : non indexée.
export const metadata: Metadata = {
  title: "Mon suivi",
  description: DESCRIPTION,
  robots: { index: false },
  openGraph: { ...OPEN_GRAPH_DEFAULTS, title: "Mon suivi", description: DESCRIPTION },
};

/** Derniers résultats affichés (et mémorisés pour le badge « Nouveau »). */
const RECENT_RESULTS = 10;

/** Ce que la page affiche : confirmation du profil, choix du profil, suivi ou profil disparu. */
type MyTrackingView =
  | { kind: "confirm"; athlete: AthleteProfile }
  | { kind: "choose"; choices: AthleteHit[] | null }
  | {
      kind: "dashboard";
      athlete: AthleteProfile;
      recent: AthleteResult[];
      upcoming: UpcomingResponse | null;
      rivals: Rival[] | null;
      /** Profil du cookie réuni à un autre : nouvel id, à écrire dans le cookie. */
      replacedBy: number | null;
    }
  | { kind: "missing" };

type DashboardView = Extract<MyTrackingView, { kind: "dashboard" }>;

async function loadDashboard(id: string, suivi: SuiviState): Promise<DashboardView> {
  const [athlete, recent, upcoming, rivals] = await Promise.all([
    getAthlete(id),
    getAthleteResults(id, {
      limit: RECENT_RESULTS,
      offset: 0,
      sortBy: "date_epreuve",
      order: "desc",
      year: null,
      discipline: null,
    }),
    // Les courses à venir et les rivaux sont un plus : leur échec n'empêche pas la page.
    getUpcoming(
      id,
      suivi.planned.map((race) => race.id)
    ).catch(() => null),
    getRivals(id, 6).catch(() => null),
  ]);
  return {
    kind: "dashboard",
    athlete,
    recent: recent.items,
    upcoming,
    rivals: rivals?.items ?? null,
    replacedBy: null,
  };
}

async function loadView(
  suivi: SuiviState,
  toConfirm: number | null,
  query: string
): Promise<MyTrackingView> {
  // Choix du profil : confirmation, puis cookie (action setMyAthlete).
  if (toConfirm !== null && toConfirm !== suivi.athleteId) {
    return { kind: "confirm", athlete: await getAthlete(String(toConfirm)) };
  }
  if (suivi.athleteId === null) {
    return { kind: "choose", choices: query.length >= 2 ? await searchAthletes(query) : null };
  }
  const id = String(suivi.athleteId);
  try {
    return await loadDashboard(id, suivi);
  } catch (error) {
    // Profil réuni à un autre lors d'une reconstruction de la base (transform/ids_stables.sql) :
    // on suit sa redirection, et le cookie sera mis à jour (FollowMyAthlete).
    if (!(error instanceof ApiError && error.status === 404)) throw error;
    const newId = await getRedirection("athletes", id);
    if (newId === null) throw error;
    return { ...(await loadDashboard(String(newId), suivi)), replacedBy: newId };
  }
}

export default async function MyTrackingPage({ searchParams }: PageProps) {
  const params = await searchParams;
  const suivi = await readSuivi();
  const query = params.q?.trim() ?? "";

  let view: MyTrackingView;
  try {
    view = await loadView(suivi, parseAthleteId(params.choisir), query);
  } catch (error) {
    if (!(error instanceof ApiError && error.status === 404)) {
      return (
        <div className="rounded-xl border border-red-200 bg-white p-8">
          <h1 className="text-xl font-bold text-red-600">Impossible de charger ton suivi</h1>
          <p className="mt-3 text-xs text-gray-400">
            {error instanceof Error ? error.message : "Erreur inconnue"}
          </p>
        </div>
      );
    }
    // profil disparu des données, ou id à confirmer inconnu
    view = { kind: "missing" };
  }

  if (view.kind === "missing") {
    return (
      <Page>
        <Intro title="Mon suivi" />
        <Empty>
          Ce profil n’existe plus.{" "}
          <form action={forgetMyAthlete} className="inline">
            <button type="submit" className="font-semibold text-[#FC6B32] hover:underline">
              Choisir mon profil
            </button>
          </form>
        </Empty>
      </Page>
    );
  }

  if (view.kind === "confirm") {
    const { athlete } = view;
    return (
      <Page>
        <Intro title="Mon suivi" />
        <section className="rounded-xl border border-gray-200 bg-white p-6">
          <h2 className="text-lg font-bold">C’est bien toi ?</h2>
          <p className="mt-2 text-sm text-gray-600">
            <Link
              href={`/athletes/${athlete.id}`}
              className="font-semibold text-[#17202E] hover:text-[#FC6B32]"
            >
              {athlete.nom ?? "Athlète"}
            </Link>
            {athlete.club && ` · ${athlete.club}`} · {racesText(athlete.nb_races)}
            {athlete.seasons.length > 0 && ` · dernière saison ${athlete.seasons[0]}`}
          </p>
          <div className="mt-4 flex flex-wrap gap-3">
            <form action={setMyAthlete.bind(null, athlete.id)}>
              <TrackedSubmit
                event="its_me"
                data={{ from: "moi" }}
                className="inline-flex items-center gap-2 rounded-lg bg-[#FC6B32] px-4 py-2 text-sm font-bold text-white hover:bg-[#e85a22]"
              >
                <UserCheck size={16} aria-hidden />
                Oui, c’est moi
              </TrackedSubmit>
            </form>
            <Link
              href="/moi"
              className="inline-flex items-center rounded-lg border border-gray-200 px-4 py-2 text-sm font-semibold text-gray-600 hover:border-[#FC6B32] hover:text-[#FC6B32]"
            >
              Non, chercher un autre profil
            </Link>
          </div>
          <div className="mt-4">
            <PrivacyNote />
          </div>
        </section>
      </Page>
    );
  }

  if (view.kind === "choose") {
    return (
      <Page>
        <Intro title="Mon suivi" />
        <section className="space-y-4">
          <h2 className="text-lg font-bold">Qui es-tu ?</h2>
          <p className="text-sm text-gray-500">
            Cherche ton nom et choisis ton profil : tu retrouveras ici tes derniers résultats, tes
            courses à venir et tes rivaux habituels.
          </p>
          <AthletePicker
            action="/moi"
            athleteHref="/moi?choisir={id}"
            label="Chercher mon profil"
            placeholder="Ton nom…"
            defaultValue={query}
          />
          {view.choices && (
            <AthleteChoices athletes={view.choices} athleteHref="/moi?choisir={id}" query={query} />
          )}
          <PrivacyNote />
        </section>
      </Page>
    );
  }

  const { athlete, recent, upcoming, rivals, replacedBy } = view;
  const recentRaceIds = recent.map((result) => result.epreuve_id);
  // Première visite avec ce profil : rien n'est « nouveau ».
  const newRaceIds = new Set(
    suivi.seen === null ? [] : recentRaceIds.filter((raceId) => !suivi.seen?.has(raceId))
  );
  const seenAfterVisit = [...new Set([...recentRaceIds, ...(suivi.seen ?? [])])].slice(
    0,
    MAX_SEEN_RESULTS
  );

  return (
    <Page>
      <section className="rounded-2xl bg-[#17202E] p-6 text-white sm:p-8">
        <p className="text-xs font-bold uppercase tracking-widest text-[#FC6B32]">Mon suivi</p>
        <h1 className="mt-3 text-3xl font-black sm:text-4xl">{athlete.nom ?? "Mon profil"}</h1>
        <p className="mt-3 flex flex-wrap items-center gap-2 text-sm text-gray-300">
          {[athlete.club, racesText(athlete.nb_races)].filter(Boolean).join(" · ")}
          {newRaceIds.size > 0 && (
            <span className="rounded-full bg-[#FC6B32] px-2 py-0.5 text-xs font-bold text-white">
              {newRaceIds.size > 1
                ? `${newRaceIds.size} nouveaux résultats`
                : "1 nouveau résultat"}
            </span>
          )}
        </p>
        <div className="mt-5 flex flex-wrap items-center gap-4 text-sm">
          <Link
            href={`/athletes/${athlete.id}`}
            className="rounded-lg bg-white/10 px-3 py-1.5 font-semibold hover:bg-white/20"
          >
            Mon profil complet
          </Link>
          <form action={forgetMyAthlete}>
            <button type="submit" className="font-semibold text-gray-300 hover:text-white">
              Ce n’est pas moi
            </button>
          </form>
        </div>
      </section>

      <Section icon={<CalendarClock size={20} aria-hidden />} title="Courses à venir">
        {upcoming ? (
          <UpcomingCourses upcoming={upcoming} planned={suivi.planned} />
        ) : (
          <Empty>Impossible de charger les courses à venir pour le moment.</Empty>
        )}
      </Section>

      <Section icon={<History size={20} aria-hidden />} title="Mes derniers résultats">
        <RecentResults results={recent} newRaceIds={newRaceIds} />
        <Link
          href={`/athletes/${athlete.id}`}
          className="inline-block text-sm font-semibold text-[#FC6B32] hover:underline"
        >
          Tout mon historique ({athlete.nb_races})
        </Link>
      </Section>

      <Section icon={<Swords size={20} aria-hidden />} title="Mes rivaux">
        {rivals ? (
          <RivalList athleteId={athlete.id} rivals={rivals} />
        ) : (
          <Empty>Impossible de charger les rivaux pour le moment.</Empty>
        )}
        <Link
          href={`/duel?a=${athlete.id}`}
          className="inline-block text-sm font-semibold text-[#FC6B32] hover:underline"
        >
          Comparer avec un autre athlète
        </Link>
      </Section>

      <PrivacyNote />
      <MarkSeen
        cookieName={SEEN_RESULTS_COOKIE}
        raceIds={seenAfterVisit}
        maxAge={SUIVI_COOKIE_MAX_AGE}
      />
      {replacedBy !== null && <FollowMyAthlete athleteId={replacedBy} />}
    </Page>
  );
}

function racesText(count: number): string {
  return `${count} course${count > 1 ? "s" : ""}`;
}

async function searchAthletes(query: string): Promise<AthleteHit[]> {
  const response = await listAthletes({
    q: query,
    sexe: null,
    club: null,
    clubExact: false,
    limit: 10,
    offset: 0,
  });
  return response.items;
}

function Page({ children }: { children: ReactNode }) {
  return (
    <div className="space-y-8">
      <Link
        href="/"
        className="inline-flex items-center gap-2 text-sm font-semibold text-gray-500 hover:text-[#FC6B32]"
      >
        <ArrowLeft size={16} />
        Retour à l’accueil
      </Link>
      {children}
    </div>
  );
}

function Intro({ title }: { title: string }) {
  return (
    <section className="rounded-2xl bg-[#17202E] p-6 text-white sm:p-8">
      <p className="text-xs font-bold uppercase tracking-widest text-[#FC6B32]">Suivi</p>
      <h1 className="mt-3 text-3xl font-black sm:text-4xl">{title}</h1>
      <p className="mt-3 max-w-2xl text-sm text-gray-300">{DESCRIPTION}</p>
    </section>
  );
}

function Section({
  icon,
  title,
  children,
}: {
  icon: ReactNode;
  title: string;
  children: ReactNode;
}) {
  return (
    <section className="space-y-4">
      <h2 className="flex items-center gap-2 text-2xl font-extrabold tracking-tight">
        <span className="text-[#FC6B32]">{icon}</span>
        {title}
      </h2>
      {children}
    </section>
  );
}

function Empty({ children }: { children: ReactNode }) {
  return (
    <div className="rounded-xl border border-dashed border-gray-300 bg-white/60 px-6 py-8 text-center text-sm text-gray-500">
      {children}
    </div>
  );
}

function PrivacyNote() {
  return (
    <p className="text-xs text-gray-500">
      Sans compte : ton profil et tes courses à venir sont gardés dans un cookie de ce site, sur
      cet appareil seulement. Rien n’est enregistré sur nos serveurs.{" "}
      <Link href="/confidentialite" className="underline hover:text-[#FC6B32]">
        Confidentialité
      </Link>
    </p>
  );
}
