import Link from "next/link";

import { SwimCancelledBadge } from "@/components/shared/swim-cancelled-badge";
import { capitalize, formatRank, formatShortDate, isValidRank, topPercent } from "@/lib/format";
import { cn } from "@/lib/utils";
import type { AthleteResult } from "@/types/athlete";

/**
 * Derniers résultats de « Mon suivi », les plus récents d'abord ; ceux apparus depuis la
 * dernière visite portent le badge « Nouveau ».
 */
export function RecentResults({
  results,
  newRaceIds,
}: {
  results: AthleteResult[];
  newRaceIds: Set<number>;
}) {
  if (results.length === 0) {
    return <p className="text-sm text-gray-500">Aucun résultat individuel pour ce profil.</p>;
  }
  return (
    <ul className="divide-y divide-gray-100 overflow-hidden rounded-xl border border-gray-200 bg-white">
      {results.map((result) => {
        const isNew = newRaceIds.has(result.epreuve_id);
        const rank = result.clt !== null && isValidRank(result.clt) ? result.clt : null;
        return (
          <li
            key={result.id}
            className={cn(
              "flex flex-wrap items-center justify-between gap-x-4 gap-y-1 px-4 py-3",
              isNew && "bg-orange-50/60"
            )}
          >
            <div className="min-w-0">
              <p className="flex flex-wrap items-center gap-2">
                <Link
                  href={`/races/${result.epreuve_id}/results`}
                  className="font-semibold text-[#17202E] hover:text-[#FC6B32]"
                >
                  {result.name_epreuve ?? "Épreuve"}
                </Link>
                {isNew && (
                  <span className="rounded-full bg-[#FC6B32] px-2 py-0.5 text-xs font-bold text-white">
                    Nouveau
                  </span>
                )}
              </p>
              <p className="text-xs text-gray-500">
                {result.date_epreuve ? formatShortDate(result.date_epreuve) : result.year_epreuve}
                {result.type_epreuve && ` · ${capitalize(result.type_epreuve)}`}
                {result.format_epreuve && ` ${result.format_epreuve}`}
                {result.natation_annulee && <SwimCancelledBadge />}
              </p>
            </div>
            <p className="text-right text-sm tabular-nums">
              <span className="font-bold text-[#17202E]">
                {formatRank(result.clt, result.rang_global)}
              </span>
              {rank !== null && result.classes > 0 && (
                <span className="text-gray-500">
                  {" "}
                  / {result.classes} · {topPercent(rank / result.classes)}
                </span>
              )}
              <span className="ml-3 font-mono text-gray-600">{result.total_time ?? "—"}</span>
            </p>
          </li>
        );
      })}
    </ul>
  );
}
