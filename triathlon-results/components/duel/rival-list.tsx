import Link from "next/link";
import { Swords } from "lucide-react";

import { formatShortDate } from "@/lib/format";
import type { Rival } from "@/types/duel";

/** Url du duel entre deux athlètes (A à gauche). */
export function duelHref(athleteId: number | string, otherId: number | string): string {
  return `/duel?${new URLSearchParams({ a: String(athleteId), b: String(otherId) })}`;
}

/**
 * Rivaux habituels d'un athlète (GET /athletes/{id}/rivaux) : les plus souvent croisés, avec le
 * bilan des places vu par cet athlète ; chacun ouvre le duel.
 */
export function RivalList({ athleteId, rivals }: { athleteId: number | string; rivals: Rival[] }) {
  if (rivals.length === 0) {
    return (
      <p className="rounded-xl border border-dashed border-gray-300 bg-white/60 px-6 py-8 text-center text-sm text-gray-500">
        Aucun athlète croisé sur au moins deux courses. Cherche un rival ou un équipier par son
        nom pour comparer vos courses communes.
      </p>
    );
  }
  return (
    <ul className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
      {rivals.map((rival) => (
        <li key={rival.id}>
          <Link
            href={duelHref(athleteId, rival.id)}
            className="flex h-full flex-col rounded-xl border border-gray-200 bg-white p-4 transition-colors hover:border-[#FC6B32]"
          >
            <span className="flex items-start justify-between gap-3">
              <span className="min-w-0">
                <span className="block truncate font-bold text-[#17202E]">
                  {rival.nom ?? "Athlète"}
                </span>
                {rival.club && (
                  <span className="block truncate text-xs text-gray-500">{rival.club}</span>
                )}
              </span>
              <Swords size={16} aria-hidden className="mt-1 shrink-0 text-[#FC6B32]" />
            </span>
            <span className="mt-3 text-sm text-gray-600">
              <span className="font-bold tabular-nums text-[#17202E]">
                {rival.victoires} – {rival.defaites}
              </span>{" "}
              sur {rival.courses} courses communes
            </span>
            {rival.derniere_date && (
              <span className="mt-1 text-xs text-gray-400">
                Dernière le {formatShortDate(rival.derniere_date)}
              </span>
            )}
          </Link>
        </li>
      ))}
    </ul>
  );
}
