import Link from "next/link";
import { ArrowLeftRight, Trophy } from "lucide-react";

import { duelHref } from "@/components/duel/rival-list";
import { SwimCancelledBadge } from "@/components/shared/swim-cancelled-badge";
import { capitalize, formatOrdinal, formatShortDate } from "@/lib/format";
import { formatGap, toSeconds } from "@/lib/time";
import { cn } from "@/lib/utils";
import type { Duel, DuelCourse, DuelSide } from "@/types/duel";

// Couleur de chaque athlète, reprise partout sur la page (pastilles, barres, noms).
const SIDE_STYLES: Record<DuelSide, { text: string; bg: string; light: string }> = {
  a: { text: "text-[#FC6B32]", bg: "bg-[#FC6B32]", light: "bg-orange-50" },
  b: { text: "text-sky-600", bg: "bg-sky-600", light: "bg-sky-50" },
};

// Colonnes des temps par segment, dans l'ordre de la course (clés de l'API, duel_course) ;
// libellés courts pour que le tableau tienne sur mobile.
const SEGMENT_COLUMNS: { key: string; label: string; title: string }[] = [
  { key: "swim", label: "Nat.", title: "Natation" },
  { key: "run1", label: "Course 1", title: "Course à pied 1" },
  { key: "t1", label: "T1", title: "Transition 1" },
  { key: "bike", label: "Vélo", title: "Vélo" },
  { key: "t2", label: "T2", title: "Transition 2" },
  { key: "run", label: "CàP", title: "Course à pied" },
  { key: "run2", label: "Course 2", title: "Course à pied 2" },
];

/** Écart sans signe : « 3:38 », « 1:02:05 ». */
function absoluteGap(gap: number): string {
  return formatGap(Math.abs(gap)).replace(/^[+−]/, "");
}

/** Côté le plus rapide d'un écart A − B (null : égalité). */
function fasterSide(gap: number): DuelSide | null {
  if (gap === 0) return null;
  return gap < 0 ? "a" : "b";
}

function Dot({ side }: { side: DuelSide }) {
  return (
    <span aria-hidden className={cn("inline-block size-2.5 shrink-0 rounded-full", SIDE_STYLES[side].bg)} />
  );
}

/**
 * Duel entre deux athlètes (GET /athletes/{id}/duel/{autre_id}) : bilan, segments où chacun est
 * le plus fort, puis chaque course commune avec le vainqueur, l'écart et le segment décisif.
 * Vainqueur à la place officielle ; écarts sur les temps publiés.
 */
export function DuelView({ duel }: { duel: Duel }) {
  const names: Record<DuelSide, string> = {
    a: duel.a.nom ?? "Athlète A",
    b: duel.b.nom ?? "Athlète B",
  };
  const { bilan } = duel;

  return (
    <div className="space-y-8">
      <section className="rounded-2xl bg-[#17202E] p-6 text-white sm:p-8">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <p className="text-xs font-bold uppercase tracking-widest text-[#FC6B32]">Duel</p>
          <Link
            href={duelHref(duel.b.id, duel.a.id)}
            className="inline-flex items-center gap-1.5 text-xs font-semibold text-gray-300 hover:text-white"
          >
            <ArrowLeftRight size={14} aria-hidden />
            Inverser
          </Link>
        </div>

        <div className="mt-4 grid items-center gap-4 sm:grid-cols-[1fr_auto_1fr]">
          <DuelName side="a" athlete={duel.a} name={names.a} />
          <p className="text-center text-4xl font-black tabular-nums sm:text-5xl">
            <span className="text-[#FC6B32]">{bilan.victoires_a}</span>
            <span className="mx-3 text-gray-500">–</span>
            <span className="text-sky-400">{bilan.victoires_b}</span>
          </p>
          <DuelName side="b" athlete={duel.b} name={names.b} align="right" />
        </div>

        <p className="mt-5 text-center text-sm text-gray-300">
          {bilan.courses === 0
            ? "Aucune course commune."
            : `${bilan.courses} course${bilan.courses > 1 ? "s" : ""} en commun`}
          {bilan.sans_vainqueur > 0 && ` · ${bilan.sans_vainqueur} sans vainqueur`}
          {bilan.ecart_median !== null && bilan.ecart_median !== 0 && (
            <>
              {" · "}
              <span className="font-semibold text-white">
                {names[bilan.ecart_median < 0 ? "a" : "b"]}
              </span>{" "}
              devant de {absoluteGap(bilan.ecart_median)} (écart médian)
            </>
          )}
        </p>
      </section>

      {duel.segments.length > 0 && <SegmentSummary duel={duel} names={names} />}

      {duel.courses.length > 0 ? (
        <section className="space-y-4">
          <h2 className="text-2xl font-extrabold tracking-tight">Courses communes</h2>
          <ul className="space-y-3">
            {duel.courses.map((course) => (
              <CourseCard key={course.race_id} course={course} names={names} />
            ))}
          </ul>
          <p className="text-xs text-gray-500">
            Vainqueur : la meilleure place au classement officiel. Écarts calculés sur les temps
            publiés par la source ; un temps signalé comme suspect n’est pas comparé.
          </p>
        </section>
      ) : (
        <p className="rounded-xl border border-dashed border-gray-300 bg-white/60 px-6 py-10 text-center text-sm text-gray-500">
          {names.a} et {names.b} n’ont aucune course en commun dans nos données (même épreuve, même
          format).
        </p>
      )}
    </div>
  );
}

function DuelName({
  side,
  athlete,
  name,
  align = "left",
}: {
  side: DuelSide;
  athlete: Duel["a"];
  name: string;
  align?: "left" | "right";
}) {
  return (
    <div className={cn("min-w-0", align === "right" && "sm:text-right")}>
      <Link
        href={`/athletes/${athlete.id}`}
        className="text-2xl font-black text-white hover:underline sm:text-3xl"
      >
        {name}
      </Link>
      <p className={cn("mt-1 flex items-center gap-2 text-sm text-gray-300", align === "right" && "sm:justify-end")}>
        <Dot side={side} />
        {athlete.club ?? "Sans club connu"}
      </p>
    </div>
  );
}

function SegmentSummary({ duel, names }: { duel: Duel; names: Record<DuelSide, string> }) {
  return (
    <section className="space-y-4">
      <h2 className="text-2xl font-extrabold tracking-tight">Par segment</h2>
      <div className="overflow-hidden rounded-xl border border-gray-200 bg-white">
        <ul className="divide-y divide-gray-100">
          {duel.segments.map((segment) => {
            const total = segment.plus_rapide_a + segment.plus_rapide_b;
            const share = total > 0 ? (segment.plus_rapide_a / total) * 100 : 50;
            const leader = segment.ecart_median !== null ? fasterSide(segment.ecart_median) : null;
            return (
              <li
                key={segment.key}
                className="grid grid-cols-[6.5rem_1fr] items-center gap-x-4 gap-y-1 px-4 py-3 sm:grid-cols-[9rem_1fr_14rem]"
              >
                <span className="text-sm font-bold text-[#17202E]">{segment.label}</span>
                <span className="flex items-center gap-2 text-xs tabular-nums text-gray-500">
                  <span className={SIDE_STYLES.a.text}>{segment.plus_rapide_a}</span>
                  <span
                    className="flex h-2 flex-1 overflow-hidden rounded-full bg-gray-100"
                    role="img"
                    aria-label={`${names.a} plus rapide ${segment.plus_rapide_a} fois, ${names.b} ${segment.plus_rapide_b} fois, sur ${segment.courses} courses`}
                  >
                    {total > 0 && (
                      <>
                        <span className={SIDE_STYLES.a.bg} style={{ width: `${share}%` }} />
                        <span className={SIDE_STYLES.b.bg} style={{ width: `${100 - share}%` }} />
                      </>
                    )}
                  </span>
                  <span className={SIDE_STYLES.b.text}>{segment.plus_rapide_b}</span>
                </span>
                <span className="col-start-2 text-xs text-gray-500 sm:col-start-3 sm:text-right">
                  {leader ? (
                    <>
                      <span className={cn("font-semibold", SIDE_STYLES[leader].text)}>
                        {names[leader]}
                      </span>{" "}
                      {absoluteGap(segment.ecart_median ?? 0)} plus vite (médiane)
                    </>
                  ) : (
                    "Égalité (médiane)"
                  )}
                </span>
              </li>
            );
          })}
        </ul>
      </div>
      <p className="text-xs text-gray-500">
        Nombre de courses où chacun a été le plus rapide sur le segment, puis l’écart médian. Les
        segments ne sont comparés que si la source les publie pour les deux athlètes.
      </p>
    </section>
  );
}

function CourseCard({ course, names }: { course: DuelCourse; names: Record<DuelSide, string> }) {
  const winner = course.vainqueur;
  return (
    <li className="rounded-xl border border-gray-200 bg-white p-4 sm:p-5">
      <div className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
        <Link
          href={`/races/${course.race_id}/results`}
          className="font-bold text-[#17202E] hover:text-[#FC6B32]"
        >
          {course.name_epreuve ?? "Épreuve"}
        </Link>
        <p className="text-xs text-gray-500">
          {course.date ? formatShortDate(course.date) : course.year}
          {course.type_epreuve && ` · ${capitalize(course.type_epreuve)}`}
          {course.format_epreuve && ` ${course.format_epreuve}`}
          {course.classes > 0 && ` · ${course.classes} classés`}
          {course.natation_annulee && <SwimCancelledBadge />}
        </p>
      </div>

      <ResultsTable course={course} names={names} />

      <p className="mt-3 text-sm text-gray-600">
        {winner === null ? (
          "Pas de vainqueur (aucun des deux classé, ou même place)."
        ) : (
          <>
            <span className={cn("font-semibold", SIDE_STYLES[winner].text)}>{names[winner]}</span>{" "}
            devant
            {course.ecart !== null && course.ecart !== 0 && (
              <> de {absoluteGap(course.ecart)}</>
            )}
            {course.segment_decisif && (
              <>
                , surtout en{" "}
                <span className="font-semibold text-[#17202E]">
                  {course.segments
                    .find((segment) => segment.key === course.segment_decisif)
                    ?.label.toLowerCase()}
                </span>
              </>
            )}
            .
          </>
        )}
      </p>

      {course.segments.length > 0 && (
        <ul className="mt-3 flex flex-wrap gap-2" aria-label="Écart par segment">
          {course.segments.map((segment) => {
            const faster = fasterSide(segment.ecart);
            return (
              <li
                key={segment.key}
                className={cn(
                  "flex items-center gap-1.5 rounded-md border px-2 py-1 text-xs tabular-nums",
                  segment.key === course.segment_decisif
                    ? "border-[#17202E]/30 font-semibold"
                    : "border-gray-200"
                )}
              >
                {faster && <Dot side={faster} />}
                <span className="text-gray-500">{segment.label}</span>
                <span className="text-[#17202E]">
                  {faster ? absoluteGap(segment.ecart) : "="}
                </span>
                {faster && <span className="sr-only">en faveur de {names[faster]}</span>}
              </li>
            );
          })}
        </ul>
      )}
    </li>
  );
}

/**
 * Place, temps de chaque segment et temps total des deux athlètes sur une course commune. Seuls
 * les segments publiés pour l'un des deux sont affichés ; le plus rapide de chaque colonne est en
 * gras, de sa couleur.
 */
function ResultsTable({ course, names }: { course: DuelCourse; names: Record<DuelSide, string> }) {
  const columns = SEGMENT_COLUMNS.filter(
    (column) => column.key in course.a.segments || column.key in course.b.segments
  );
  // le plus rapide d'un temps (segment ou total) : seulement si les deux temps sont connus
  const faster = (timeA: string | undefined | null, timeB: string | undefined | null) => {
    const a = toSeconds(timeA);
    const b = toSeconds(timeB);
    return a === null || b === null || a === b ? null : a < b ? "a" : "b";
  };
  const totalFaster =
    course.a.temps_suspect || course.b.temps_suspect
      ? null
      : faster(course.a.total, course.b.total);

  return (
    <div className="mt-3 overflow-x-auto">
      <table className="w-full min-w-max text-sm tabular-nums">
        <thead>
          <tr className="text-xs text-gray-500">
            <th scope="col" className="sticky left-0 z-10 bg-white py-1 pr-3 text-left font-semibold">
              <span className="sr-only">Athlète</span>
            </th>
            <th scope="col" className="px-2 py-1 text-right font-semibold">
              Place
            </th>
            {columns.map((column) => (
              <th
                key={column.key}
                scope="col"
                title={column.title}
                className="px-2 py-1 text-right font-semibold"
              >
                {column.label}
              </th>
            ))}
            <th scope="col" className="py-1 pl-2 text-right font-semibold">
              Total
            </th>
          </tr>
        </thead>
        <tbody>
          {(["a", "b"] as const).map((side) => {
            const result = course[side];
            const isWinner = course.vainqueur === side;
            return (
              <tr key={side} className={isWinner ? SIDE_STYLES[side].light : undefined}>
                {/* nom figé à gauche quand le tableau défile (mobile) */}
                <th
                  scope="row"
                  className={cn(
                    "sticky left-0 z-10 max-w-32 rounded-l-lg py-2 pr-3 pl-2 text-left sm:max-w-44",
                    isWinner ? SIDE_STYLES[side].light : "bg-white"
                  )}
                >
                  <span className="flex items-center gap-2">
                    <Dot side={side} />
                    <span className="truncate font-semibold text-[#17202E]">{names[side]}</span>
                    {isWinner && (
                      <Trophy
                        size={14}
                        aria-label="Vainqueur"
                        className={cn("shrink-0", SIDE_STYLES[side].text)}
                      />
                    )}
                  </span>
                </th>
                <td className="px-2 py-2 text-right font-bold text-[#17202E]">
                  {result.clt !== null ? formatOrdinal(result.clt) : "NC"}
                </td>
                {columns.map((column) => {
                  const time = result.segments[column.key];
                  const best =
                    faster(course.a.segments[column.key], course.b.segments[column.key]) === side;
                  return (
                    <td
                      key={column.key}
                      className={cn(
                        "px-2 py-2 text-right font-mono",
                        best ? cn("font-bold", SIDE_STYLES[side].text) : "text-gray-600"
                      )}
                    >
                      {time ?? "—"}
                    </td>
                  );
                })}
                <td
                  className={cn(
                    "rounded-r-lg py-2 pr-2 pl-2 text-right font-mono",
                    totalFaster === side ? "font-bold text-[#17202E]" : "text-gray-600"
                  )}
                >
                  {result.total ?? "—"}
                  {result.temps_suspect && (
                    <span className="ml-1 text-xs text-amber-700" title="Temps signalé comme suspect">
                      ?
                    </span>
                  )}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
