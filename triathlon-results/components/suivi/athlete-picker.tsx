import Form from "next/form";
import { Search } from "lucide-react";

import { SuggestInput } from "@/components/search/suggest-input";

/**
 * Choix d'un athlète (rival du duel, « Qui es-tu ? » de /moi) : suggestions pendant la frappe,
 * dont le lien est `athleteHref` (« {id} » remplacé par l'id de l'athlète). Entrée sans
 * suggestion choisie, ou sans JavaScript, envoie `q` à la page `action`, qui liste les athlètes
 * trouvés (AthleteChoices), avec les paramètres `hidden` gardés.
 */
export function AthletePicker({
  action,
  athleteHref,
  hidden = {},
  label,
  placeholder,
  defaultValue,
  dark = false,
}: {
  action: string;
  athleteHref: string;
  hidden?: Record<string, string>;
  label: string;
  placeholder: string;
  defaultValue?: string;
  /** Champ sur fond sombre (en-tête). */
  dark?: boolean;
}) {
  return (
    <Form action={action} role="search" className="flex w-full max-w-xl gap-2">
      {Object.entries(hidden).map(([name, value]) => (
        <input key={name} type="hidden" name={name} value={value} />
      ))}
      <SuggestInput
        type="athletes"
        athleteHref={athleteHref}
        required
        defaultValue={defaultValue}
        ariaLabel={label}
        placeholder={placeholder}
        className="min-w-0 flex-1"
        inputClassName={`h-11 w-full rounded-lg border px-3 text-sm text-[#17202E] outline-none placeholder:text-gray-400 focus:border-[#FC6B32] focus:ring-2 focus:ring-[#FC6B32]/20 ${dark ? "border-white/20 bg-white" : "border-gray-200 bg-white"}`}
        panelClassName="left-0 w-full"
      />
      <button
        type="submit"
        className="inline-flex h-11 items-center gap-2 rounded-lg bg-[#FC6B32] px-4 text-sm font-bold text-white hover:bg-[#e85a22]"
      >
        <Search size={16} aria-hidden />
        <span className="hidden sm:inline">Chercher</span>
      </button>
    </Form>
  );
}
