import Link from "next/link";
import { CalendarCheck, CalendarPlus } from "lucide-react";

import { addPlannedRace } from "@/app/moi/actions";
import { TrackedSubmit } from "@/components/shared/tracked-submit";
import { cn } from "@/lib/utils";

/**
 * « Je la cours » : ajoute la prochaine édition de cette épreuve (même course, discipline et
 * format) aux courses à venir de « Mon suivi », gardées dans un cookie du site. Déjà ajoutée :
 * lien vers /moi.
 */
export function PlanRaceButton({
  raceId,
  planned,
  from,
  dark = false,
}: {
  raceId: number;
  planned: boolean;
  /** Origine du clic, pour la mesure d'audience. */
  from: "classement" | "estimation";
  /** Bouton sur fond sombre (en-tête de la page classement). */
  dark?: boolean;
}) {
  const className =
    "inline-flex items-center gap-2 rounded-lg border px-3 py-1.5 text-sm font-semibold transition-colors";
  if (planned) {
    return (
      <Link
        href="/moi"
        className={cn(
          className,
          dark
            ? "border-white/20 bg-white/10 text-white hover:bg-white/20"
            : "border-[#FC6B32] bg-orange-50 text-[#FC6B32] hover:bg-orange-100"
        )}
      >
        <CalendarCheck size={16} aria-hidden />
        Dans mes courses à venir
      </Link>
    );
  }
  return (
    <form action={addPlannedRace.bind(null, raceId)}>
      <TrackedSubmit
        event="race_planned"
        data={{ from }}
        title="Ajouter la prochaine édition à mes courses à venir (Mon suivi)"
        className={cn(
          className,
          dark
            ? "border-[#FC6B32] bg-[#FC6B32] text-white hover:bg-[#e85a22]"
            : "border-gray-200 bg-white text-gray-600 hover:border-[#FC6B32] hover:text-[#FC6B32]"
        )}
      >
        <CalendarPlus size={16} aria-hidden />
        Je la cours
      </TrackedSubmit>
    </form>
  );
}
