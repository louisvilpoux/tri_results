import type { ReactNode } from "react";
import Link from "next/link";
import { CalendarCheck, Flag, Sparkles, Timer, X } from "lucide-react";

import { removePlannedRace, setPlannedDate } from "@/app/moi/actions";
import { PlanRaceButton } from "@/components/suivi/plan-race-button";
import { capitalize, formatDate, formatOrdinal, formatShortDate } from "@/lib/format";
import { SIMULATOR_PARAM_PREFIX } from "@/lib/simulator";
import type { PlannedRace } from "@/lib/suivi";
import type {
  PlannedCourse,
  UpcomingAthleteResult,
  UpcomingCourse,
  UpcomingResponse,
} from "@/types/suivi";

/** « 2027-06 » → « juin 2027 ». */
function formatMonth(month: string): string {
  return new Intl.DateTimeFormat("fr-FR", { month: "long", year: "numeric" }).format(
    new Date(`${month}-15T12:00:00`)
  );
}

/** Le résultat de la course déclarée est publié : un résultat sur cette course après l'ajout. */
function hasArrived(course: PlannedCourse, entry: PlannedRace): boolean {
  const last = course.mon_dernier_ici;
  if (!last) return false;
  if (last.date) return last.date >= entry.ajout;
  return last.year !== null && last.year > entry.ajout.slice(0, 4);
}

interface PlannedItem {
  course: PlannedCourse;
  entry: PlannedRace;
  /** Épreuves ajoutées qui mènent à cette course (plusieurs éditions de la même course). */
  entryIds: number[];
  arrived: boolean;
}

/**
 * Courses à venir de « Mon suivi » : déclarées (« Je la cours », cookie) puis estimées (courses
 * de l'athlète dont la prochaine édition est probable dans les douze mois). Aucune source ne
 * publie de calendrier : chaque course est décrite par sa dernière édition.
 */
export function UpcomingCourses({
  upcoming,
  planned,
}: {
  upcoming: UpcomingResponse;
  planned: PlannedRace[];
}) {
  // une seule carte par course, même si deux éditions de la même course ont été ajoutées
  const items: PlannedItem[] = [];
  for (const entry of planned) {
    const course = upcoming.prevues.find((item) => item.prevue_id === entry.id);
    if (!course) continue;
    const existing = items.find((item) => item.course.race_id === course.race_id);
    if (existing) {
      existing.entryIds.push(entry.id);
      continue;
    }
    items.push({ course, entry, entryIds: [entry.id], arrived: hasArrived(course, entry) });
  }
  // résultats publiés d'abord, puis par date prévue (les courses sans date à la fin)
  items.sort((first, second) => {
    if (first.arrived !== second.arrived) return first.arrived ? -1 : 1;
    return (first.entry.date ?? "9999").localeCompare(second.entry.date ?? "9999");
  });
  const plannedRaceIds = new Set(items.map((item) => item.course.race_id));
  const estimated = upcoming.estimees.filter((course) => !plannedRaceIds.has(course.race_id));

  return (
    <div className="space-y-6">
      {items.length > 0 ? (
        <ul className="grid gap-3 lg:grid-cols-2">
          {items.map((item) => (
            <PlannedCard key={item.entry.id} {...item} />
          ))}
        </ul>
      ) : (
        <p className="rounded-xl border border-dashed border-gray-300 bg-white/60 px-6 py-6 text-sm text-gray-500">
          Aucune course à venir ajoutée. Ouvre le classement d’une édition passée (par exemple
          depuis{" "}
          <Link href="/races" className="font-semibold text-[#FC6B32] hover:underline">
            la liste des courses
          </Link>
          ) et clique « Je la cours », ou ajoute une des courses proposées ci-dessous.
        </p>
      )}

      {estimated.length > 0 && (
        <div className="space-y-3">
          <h3 className="flex items-center gap-2 text-sm font-bold uppercase tracking-wide text-gray-500">
            <Sparkles size={15} aria-hidden />
            Tes courses habituelles, prochaine édition estimée
          </h3>
          <ul className="grid gap-3 lg:grid-cols-2">
            {estimated.map((course) => (
              <CourseCard
                key={course.race_id}
                course={course}
                when={
                  <>
                    Probablement en <strong>{formatMonth(course.mois_estime)}</strong>
                    <span className="text-gray-400"> · estimation</span>
                  </>
                }
                actions={<PlanRaceButton raceId={course.race_id} planned={false} from="estimation" />}
              />
            ))}
          </ul>
          <p className="text-xs text-gray-500">
            Estimation : un an après la dernière édition, pour les courses que tu as faites au
            cours de leurs trois dernières saisons. La date réelle n’est pas connue : vérifie-la
            auprès de l’organisateur.
          </p>
        </div>
      )}

      {upcoming.inconnues.length > 0 && (
        <p className="text-xs text-gray-500">
          {upcoming.inconnues.length} course{upcoming.inconnues.length > 1 ? "s" : ""} ajoutée
          {upcoming.inconnues.length > 1 ? "s" : ""} n’existe{upcoming.inconnues.length > 1 ? "nt" : ""}{" "}
          plus dans nos données.
        </p>
      )}
    </div>
  );
}

function PlannedCard({ course, entry, entryIds, arrived }: PlannedItem) {
  const last = course.mon_dernier_ici;
  return (
    <CourseCard
      course={course}
      highlight={arrived}
      when={
        arrived && last ? (
          <>
            <strong className="text-[#FC6B32]">Résultat publié</strong> :{" "}
            <Link
              href={`/races/${last.race_id}/results`}
              className="font-semibold text-[#17202E] hover:text-[#FC6B32]"
            >
              {resultText(last)}
            </Link>
          </>
        ) : entry.date ? (
          <>
            Prévue le <strong>{formatDate(entry.date)}</strong>
          </>
        ) : (
          <span className="text-gray-500">Date pas encore indiquée</span>
        )
      }
      actions={
        <>
          {!arrived && (
            <form
              action={setPlannedDate.bind(null, entry.id)}
              className="flex items-center gap-2"
            >
              <label className="sr-only" htmlFor={`date-${entry.id}`}>
                Date prévue
              </label>
              <input
                id={`date-${entry.id}`}
                type="date"
                name="date"
                defaultValue={entry.date}
                className="h-8 rounded-md border border-gray-200 px-2 text-sm text-[#17202E]"
              />
              <button
                type="submit"
                className="h-8 rounded-md border border-gray-200 px-2 text-sm font-semibold text-gray-600 hover:border-[#FC6B32] hover:text-[#FC6B32]"
              >
                Enregistrer
              </button>
            </form>
          )}
          <form action={removePlannedRace.bind(null, entryIds)}>
            <button
              type="submit"
              className="inline-flex h-8 items-center gap-1 rounded-md px-2 text-sm font-semibold text-gray-500 hover:text-red-600"
            >
              <X size={14} aria-hidden />
              Retirer
            </button>
          </form>
        </>
      }
    />
  );
}

/** « 7e / 158 en 01:28:24 (2025) ». */
function resultText(result: UpcomingAthleteResult): string {
  const place =
    result.clt !== null
      ? `${formatOrdinal(result.clt)}${result.classes > 0 ? ` / ${result.classes}` : ""}`
      : "Non classé";
  const time = result.total ? ` en ${result.total}` : "";
  const when = result.date ? formatShortDate(result.date) : result.year;
  return `${place}${time}${when ? ` (${when})` : ""}`;
}

function CourseCard({
  course,
  when,
  actions,
  highlight = false,
}: {
  course: UpcomingCourse;
  when: ReactNode;
  actions: ReactNode;
  highlight?: boolean;
}) {
  const mine = course.mon_dernier_ici?.total ? course.mon_dernier_ici : course.mon_dernier_format;
  // « Et moi ? » de la dernière édition, pré-rempli avec mon dernier temps
  const simulatorHref = mine?.total
    ? `/races/${course.race_id}/results?${new URLSearchParams({
        [`${SIMULATOR_PARAM_PREFIX}total`]: mine.total,
      })}`
    : null;

  return (
    <li
      className={`flex flex-col rounded-xl border bg-white p-4 sm:p-5 ${
        highlight ? "border-[#FC6B32]" : "border-gray-200"
      }`}
    >
      <p className="flex items-center gap-2 text-xs font-bold uppercase tracking-wide text-[#FC6B32]">
        <Flag size={14} aria-hidden />
        {course.type_epreuve ? capitalize(course.type_epreuve) : "Épreuve"}
        {course.format_epreuve && ` · ${course.format_epreuve}`}
      </p>
      <Link
        href={`/races/${course.race_id}`}
        className="mt-1 text-lg font-bold text-[#17202E] hover:text-[#FC6B32]"
      >
        {course.name_epreuve ?? "Course"}
      </Link>
      <p className="mt-1 flex items-center gap-2 text-sm text-[#17202E]">
        <CalendarCheck size={15} aria-hidden className="shrink-0 text-gray-400" />
        <span>{when}</span>
      </p>

      <dl className="mt-3 space-y-1 text-sm text-gray-600">
        <div>
          <dt className="inline text-gray-500">Dernière édition : </dt>
          <dd className="inline">
            <Link
              href={`/races/${course.race_id}/results`}
              className="font-semibold text-[#17202E] hover:text-[#FC6B32]"
            >
              {course.date ? formatShortDate(course.date) : course.year}
            </Link>
            {course.lieu && ` · ${course.lieu}`}
            {course.classes > 0 && ` · ${course.classes} classés`}
          </dd>
        </div>
        {(course.meilleur || course.mediane) && (
          <div>
            <dt className="inline text-gray-500">Repères : </dt>
            <dd className="inline tabular-nums">
              {course.meilleur && <>vainqueur {course.meilleur}</>}
              {course.meilleur && course.mediane && " · "}
              {course.mediane && <>médiane {course.mediane}</>}
            </dd>
          </div>
        )}
        {mine && (
          <div>
            <dt className="inline text-gray-500">
              {mine === course.mon_dernier_ici ? "Ton dernier temps ici : " : "Ton dernier temps sur ce format : "}
            </dt>
            <dd className="inline tabular-nums">
              {resultText(mine)}
              {mine !== course.mon_dernier_ici && mine.name_epreuve && ` à ${mine.name_epreuve}`}
            </dd>
          </div>
        )}
      </dl>

      <div className="mt-4 flex flex-wrap items-center gap-2">
        {simulatorHref && (
          <Link
            href={simulatorHref}
            className="inline-flex h-8 items-center gap-1.5 rounded-md bg-[#17202E] px-3 text-sm font-semibold text-white hover:bg-[#FC6B32]"
          >
            <Timer size={14} aria-hidden />
            Et moi ? avec {mine?.total}
          </Link>
        )}
        {actions}
      </div>
    </li>
  );
}
