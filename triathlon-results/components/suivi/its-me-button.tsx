import Link from "next/link";
import { UserCheck } from "lucide-react";

import { setMyAthlete } from "@/app/moi/actions";
import { TrackedSubmit } from "@/components/shared/tracked-submit";

/**
 * « C'est moi » du profil athlète (F8) : ce profil devient celui de « Mon suivi » (/moi), gardé
 * dans un cookie du site. Sur le profil déjà choisi, lien vers /moi.
 */
export function ItsMeButton({ athleteId, isMe }: { athleteId: number; isMe: boolean }) {
  const className =
    "inline-flex items-center gap-2 rounded-lg border px-3 py-1.5 text-sm font-semibold transition-colors";
  if (isMe) {
    return (
      <Link
        href="/moi"
        className={`${className} border-[#FC6B32] bg-orange-50 text-[#FC6B32] hover:bg-orange-100`}
      >
        <UserCheck size={16} aria-hidden />
        Mon suivi
      </Link>
    );
  }
  return (
    <form action={setMyAthlete.bind(null, athleteId)}>
      <TrackedSubmit
        event="its_me"
        data={{ from: "profil" }}
        title="Suivre ce profil comme le mien dans « Mon suivi » (gardé sur cet appareil)"
        className={`${className} border-gray-200 bg-white text-gray-600 hover:border-[#FC6B32] hover:text-[#FC6B32]`}
      >
        <UserCheck size={16} aria-hidden />
        C’est moi
      </TrackedSubmit>
    </form>
  );
}
