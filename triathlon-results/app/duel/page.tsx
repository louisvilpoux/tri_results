import type { Metadata } from "next";
import type { ReactNode } from "react";
import Link from "next/link";
import { notFound, permanentRedirect } from "next/navigation";
import { ArrowLeft, Swords } from "lucide-react";

import { DuelView } from "@/components/duel/duel-view";
import { RivalList } from "@/components/duel/rival-list";
import { TrackEvent } from "@/components/shared/analytics";
import { AthleteChoices } from "@/components/suivi/athlete-choices";
import { AthletePicker } from "@/components/suivi/athlete-picker";
import {
  ApiError,
  getAthlete,
  getDuel,
  getRedirection,
  getRivals,
  listAthletes,
} from "@/lib/api";
import { OPEN_GRAPH_DEFAULTS } from "@/lib/seo";
import { parseAthleteId, readSuivi } from "@/lib/suivi";
import type { AthleteProfile } from "@/types/athlete";
import type { Duel, Rival } from "@/types/duel";
import type { AthleteHit } from "@/types/search";

interface PageProps {
  // a, b : les deux athlètes ; q : recherche d'un athlète sans suggestion choisie
  searchParams: Promise<{ a?: string; b?: string; q?: string }>;
}

const DESCRIPTION =
  "Deux athlètes côte à côte sur les courses faites ensemble : qui a gagné, de combien et sur " +
  "quel segment.";

// Les duels se combinent à l'infini : pages non indexées.
export const metadata: Metadata = {
  title: "Duel",
  description: DESCRIPTION,
  robots: { index: false },
  openGraph: { ...OPEN_GRAPH_DEFAULTS, title: "Duel", description: DESCRIPTION },
};

/** Ce que la page affiche, selon les athlètes déjà choisis. */
type DuelPageView =
  | { kind: "duel"; a: number; duel: Duel }
  | {
      kind: "rivals";
      a: number;
      athlete: AthleteProfile;
      rivals: Rival[];
      choices: AthleteHit[] | null;
    }
  | { kind: "start"; choices: AthleteHit[] | null };

async function loadView(a: number | null, b: number | null, query: string): Promise<DuelPageView> {
  if (a !== null && b !== null && a !== b) {
    return { kind: "duel", a, duel: await getDuel(String(a), String(b)) };
  }
  if (a !== null) {
    const [athlete, rivals, choices] = await Promise.all([
      getAthlete(String(a)),
      getRivals(String(a), 12),
      query.length >= 2 ? searchAthletes(query) : null,
    ]);
    return { kind: "rivals", a, athlete, rivals: rivals.items, choices };
  }
  return { kind: "start", choices: query.length >= 2 ? await searchAthletes(query) : null };
}

export default async function DuelPage({ searchParams }: PageProps) {
  const params = await searchParams;
  const { athleteId: myId } = await readSuivi();
  // Sans A dans l'adresse, le duel part du profil choisi dans « Mon suivi ».
  const a = parseAthleteId(params.a) ?? myId;
  const b = parseAthleteId(params.b);
  const query = params.q?.trim() ?? "";

  let view: DuelPageView;
  try {
    view = await loadView(a, b, query);
  } catch (error) {
    if (error instanceof ApiError && error.status === 404) await redirectReplacedAthletes(a, b);
    return (
      <div className="rounded-xl border border-red-200 bg-white p-8">
        <h1 className="text-xl font-bold text-red-600">Impossible de charger le duel</h1>
        <p className="mt-3 text-xs text-gray-400">
          {error instanceof Error ? error.message : "Erreur inconnue"}
        </p>
      </div>
    );
  }

  if (view.kind === "duel") {
    return (
      <Page backHref={`/athletes/${view.a}`} backLabel="Retour au profil">
        <DuelView duel={view.duel} />
        <TrackEvent name="duel_open" data={{ courses: view.duel.bilan.courses }} />
        <ChooseRival athleteId={view.a} title="Changer de rival" />
      </Page>
    );
  }

  if (view.kind === "rivals") {
    const name = view.athlete.nom ?? "cet athlète";
    return (
      <Page backHref={`/athletes/${view.a}`} backLabel="Retour au profil">
        <Intro title={`Duel avec ${name}`} />
        <ChooseRival athleteId={view.a} query={query} title="Choisis un rival ou un équipier">
          {view.choices && (
            <AthleteChoices
              athletes={view.choices.filter((athlete) => athlete.id !== view.a)}
              athleteHref={`/duel?a=${view.a}&b={id}`}
              query={query}
            />
          )}
        </ChooseRival>
        <section className="space-y-4">
          <h2 className="text-2xl font-extrabold tracking-tight">Rivaux habituels</h2>
          <p className="text-sm text-gray-500">
            Les athlètes que {name} croise le plus souvent, avec son bilan face à chacun.
          </p>
          <RivalList athleteId={view.a} rivals={view.rivals} />
        </section>
      </Page>
    );
  }

  return (
    <Page backHref="/" backLabel="Retour à l’accueil">
      <Intro title="Duel" />
      <section className="space-y-4">
        <h2 className="text-lg font-bold">Premier athlète</h2>
        <AthletePicker
          action="/duel"
          athleteHref="/duel?a={id}"
          label="Choisir le premier athlète"
          placeholder="Nom de l’athlète…"
          defaultValue={query}
        />
        {view.choices && (
          <AthleteChoices athletes={view.choices} athleteHref="/duel?a={id}" query={query} />
        )}
        <p className="text-sm text-gray-500">
          Astuce : choisis ton profil dans{" "}
          <Link href="/moi" className="font-semibold text-[#FC6B32] hover:underline">
            Mon suivi
          </Link>{" "}
          pour démarrer tes duels directement.
        </p>
      </section>
    </Page>
  );
}

/**
 * Athlète introuvable : si A ou B a été réuni à un autre profil (redirection, voir
 * transform/ids_stables.sql), redirige vers le duel avec les nouveaux ids ; sinon, page 404.
 */
async function redirectReplacedAthletes(a: number | null, b: number | null): Promise<never> {
  const [newA, newB] = await Promise.all([
    a !== null ? getRedirection("athletes", String(a)) : null,
    b !== null ? getRedirection("athletes", String(b)) : null,
  ]);
  if (newA !== null || newB !== null) {
    const params = new URLSearchParams({ a: String(newA ?? a) });
    if (b !== null) params.set("b", String(newB ?? b));
    permanentRedirect(`/duel?${params}`);
  }
  notFound();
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

function Page({
  backHref,
  backLabel,
  children,
}: {
  backHref: string;
  backLabel: string;
  children: ReactNode;
}) {
  return (
    <div className="space-y-8">
      <Link
        href={backHref}
        className="inline-flex items-center gap-2 text-sm font-semibold text-gray-500 hover:text-[#FC6B32]"
      >
        <ArrowLeft size={16} />
        {backLabel}
      </Link>
      {children}
    </div>
  );
}

function Intro({ title }: { title: string }) {
  return (
    <section className="rounded-2xl bg-[#17202E] p-6 text-white sm:p-8">
      <p className="flex items-center gap-2 text-xs font-bold uppercase tracking-widest text-[#FC6B32]">
        <Swords size={14} aria-hidden />
        Duel
      </p>
      <h1 className="mt-3 text-3xl font-black sm:text-4xl">{title}</h1>
      <p className="mt-3 max-w-2xl text-sm text-gray-300">{DESCRIPTION}</p>
    </section>
  );
}

function ChooseRival({
  athleteId,
  title,
  query,
  children,
}: {
  athleteId: number;
  title: string;
  query?: string;
  children?: ReactNode;
}) {
  return (
    <section className="space-y-4">
      <h2 className="text-lg font-bold">{title}</h2>
      <AthletePicker
        action="/duel"
        athleteHref={`/duel?a=${athleteId}&b={id}`}
        hidden={{ a: String(athleteId) }}
        label="Choisir un rival ou un équipier"
        placeholder="Nom du rival ou de l’équipier…"
        defaultValue={query}
      />
      {children}
    </section>
  );
}
