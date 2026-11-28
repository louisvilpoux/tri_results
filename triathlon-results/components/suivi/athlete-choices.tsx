import Link from "next/link";
import { User } from "lucide-react";

import type { AthleteHit } from "@/types/search";

/** Athlètes trouvés par AthletePicker sans suggestion choisie (Entrée, ou sans JavaScript). */
export function AthleteChoices({
  athletes,
  athleteHref,
  query,
}: {
  athletes: AthleteHit[];
  /** Lien de chaque athlète, « {id} » remplacé par son id. */
  athleteHref: string;
  query: string;
}) {
  if (athletes.length === 0) {
    return <p className="text-sm text-gray-500">Aucun athlète ne correspond à « {query} ».</p>;
  }
  return (
    <ul className="divide-y divide-gray-100 overflow-hidden rounded-xl border border-gray-200 bg-white">
      {athletes.map((athlete) => (
        <li key={athlete.id}>
          <Link
            href={athleteHref.replace("{id}", String(athlete.id))}
            className="flex items-center gap-3 px-4 py-3 hover:bg-orange-50"
          >
            <User size={16} aria-hidden className="shrink-0 text-gray-400" />
            <span className="min-w-0">
              <span className="block truncate font-semibold text-[#17202E]">
                {athlete.nom ?? "Athlète"}
              </span>
              <span className="block truncate text-xs text-gray-500">
                {[athlete.club, `${athlete.nb_races} course${athlete.nb_races > 1 ? "s" : ""}`]
                  .filter(Boolean)
                  .join(" · ")}
              </span>
            </span>
          </Link>
        </li>
      ))}
    </ul>
  );
}
