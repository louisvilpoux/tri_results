"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useEffect, useMemo, useState } from "react";
import { Calculator, ChevronDown, RotateCcw, TriangleAlert } from "lucide-react";

import {
  SIMULATOR_CATEGORIE_PARAM,
  SIMULATOR_PARAM_PREFIX,
  SIMULATOR_SEXE_PARAM,
} from "@/lib/simulator";
import { trackEvent } from "@/lib/analytics";
import { categoryLabel, categoryShort, sortCategories } from "@/lib/categories";
import { formatGap } from "@/lib/time";
import type { MySimulation } from "@/components/results/my-simulation";
import type { RaceTimes, TimedAthlete } from "@/types/race";


type SexeFilter = "" | "M" | "F";

/**
 * Temps saisi → secondes : « 1:35:00 » (h:mm:ss) ou « 95:00 », « 32:00 » (minutes:secondes).
 * Le clavier numérique des téléphones n'a pas « : » : « . », « , » et l'espace en tiennent
 * lieu, et des chiffres seuls se lisent par paires depuis la droite (« 13500 » → 1:35:00,
 * « 3200 » → 32:00 ; au moins 3 chiffres). null si la case est vide, undefined si le temps est
 * mal écrit.
 */
function parseTime(text: string): number | null | undefined {
  let value = text.trim().replace(/[.,\s]+/g, ":");
  if (!value) return null;
  if (/^\d{3,6}$/.test(value)) {
    // chiffres seuls : secondes, minutes, puis heures, en partant de la droite
    value = value.replace(/(\d{1,2})(\d{2})(\d{2})$|(\d{1,2})(\d{2})$/, (...groups) =>
      groups
        .slice(1, 6)
        .filter((group) => group !== undefined)
        .join(":")
    );
  }
  const match = value.match(/^(\d{1,3}):(\d{1,2})(?::(\d{1,2}))?$/);
  if (!match) return undefined;
  const parts = match.slice(1).filter((part) => part !== undefined).map(Number);
  if (parts.slice(1).some((part) => part > 59)) return undefined;
  return parts.length === 3
    ? parts[0] * 3600 + parts[1] * 60 + parts[2]
    : parts[0] * 60 + parts[1];
}

function formatTime(seconds: number): string {
  const hours = Math.floor(seconds / 3600);
  const minutes = Math.floor((seconds % 3600) / 60);
  return [hours, minutes, seconds % 60].map((part) => String(part).padStart(2, "0")).join(":");
}

/** Nombre de valeurs strictement plus petites que `value` dans un tableau trié. */
function countFaster(sorted: number[], value: number): number {
  let low = 0;
  let high = sorted.length;
  while (low < high) {
    const middle = (low + high) >> 1;
    if (sorted[middle] < value) low = middle + 1;
    else high = middle;
  }
  return low;
}

function timesOf(athletes: TimedAthlete[], key: string): number[] {
  return athletes
    .map((athlete) => athlete[key])
    .filter((value): value is number => typeof value === "number")
    .sort((a, b) => a - b);
}

/** « Natation », « T1 et T2 », « Natation, T1 et T2 ». */
function joinLabels(labels: string[]): string {
  return labels.length <= 1
    ? (labels[0] ?? "")
    : `${labels.slice(0, -1).join(", ")} et ${labels[labels.length - 1]}`;
}

/**
 * Avertissement quand un champ (segment ou transition) est vide alors que l'utilisateur a
 * commencé à saisir (U10, retour utilisateur du 23/11/2026) : sans lui, T1 et T2 laissés vides
 * comptaient pour zéro dans le total calculé, sans que rien ne le signale.
 */
function missingFieldsWarning({
  missing,
  missingSegments,
  totalTyped,
  computedTotal,
}: {
  missing: string[];
  missingSegments: string[];
  totalTyped: boolean;
  computedTotal: number | null;
}): string | null {
  if (missing.length === 0) return null;
  const plural = missing.length > 1;
  // « Champ non rempli : Natation. » : formulation qui s'accorde avec tous les champs
  const subject = `${plural ? "Champs non remplis" : "Champ non rempli"} : ${joinLabels(missing)}.`;
  const fillIn = plural ? "saisis-les ou indique ton total" : "saisis-le ou indique ton total";

  if (totalTyped && missingSegments.length > 0) {
    return (
      `${subject} Pas de classement pour ${joinLabels(missingSegments)} ; ` +
      "ton total saisi est utilisé tel quel."
    );
  }
  if (totalTyped) {
    return `${subject} Ton total saisi est utilisé tel quel.`;
  }
  if (computedTotal !== null) {
    return (
      `${subject} ${plural ? "Ils comptent" : "Il compte"} pour 0 : ` +
      "le total calculé peut donc être trop optimiste."
    );
  }
  return `${subject} Le total ne peut pas être calculé : ${fillIn}.`;
}

interface Placement {
  label: string;
  place: number;
  count: number;
  /** Écarts en secondes au premier et à la médiane. */
  gapFirst: number;
  gapMedian: number;
}

/** Place d'un temps parmi des temps triés : 1 + nombre de classés plus rapides. */
function placement(label: string, sorted: number[], value: number): Placement | null {
  if (sorted.length === 0) return null;
  return {
    label,
    place: countFaster(sorted, value) + 1,
    count: sorted.length,
    gapFirst: value - sorted[0],
    gapMedian: value - sorted[Math.ceil(sorted.length / 2) - 1],
  };
}

/**
 * Bloc « Et moi ? » de la page classement : l'utilisateur saisit ses temps et voit où il se
 * serait classé, au général, dans chaque segment, chez les hommes ou les femmes et dans une
 * catégorie. Les temps des classés (GET /api/races/{id}/times) ne sont chargés qu'à l'ouverture ;
 * le calcul se fait ensuite dans le navigateur, à chaque frappe. Les temps saisis, le sexe et
 * la catégorie sont gardés dans l'adresse (moi_swim=…, moi_sexe=…, moi_categorie=…) pour
 * pouvoir partager la simulation. La simulation (temps valides en secondes, sexe, catégorie,
 * place au général) est remontée par onChange : les Repères la placent dans l'histogramme (U16)
 * et le classement l'insère comme une ligne « Toi ».
 */
export function RaceSimulator({
  raceId,
  initialTimes,
  initialSexe,
  initialCategorie,
  onChange,
}: {
  raceId: string;
  initialTimes: Record<string, string>;
  initialSexe: SexeFilter;
  initialCategorie: string;
  onChange?: (mine: MySimulation | null) => void;
}) {
  const [open, setOpen] = useState(
    Object.keys(initialTimes).length > 0 || initialSexe !== "" || initialCategorie !== ""
  );
  const [data, setData] = useState<RaceTimes | null>(null);
  const [failed, setFailed] = useState(false);
  const [inputs, setInputs] = useState<Record<string, string>>(initialTimes);
  const [sexe, setSexe] = useState<SexeFilter>(initialSexe);
  const [categorie, setCategorie] = useState(initialCategorie);

  useEffect(() => {
    if (!open || data || failed) return;
    fetch(`/api/races/${raceId}/times`)
      .then((response) => (response.ok ? response.json() : Promise.reject(response.status)))
      .then((times: RaceTimes) => setData(times))
      .catch(() => setFailed(true));
  }, [open, data, failed, raceId]);

  // simulateur fermé (ou temps pas encore chargés) : plus de simulation à montrer ailleurs
  useEffect(() => {
    if (!open || !data) onChange?.(null);
  }, [open, data, onChange]);

  // Temps saisis, sexe et catégorie gardés dans l'adresse, sans recharger la page. Remis après
  // chaque navigation du classement (pages, tri, filtres), dont les liens ne les portent pas.
  const search = useSearchParams().toString();
  useEffect(() => {
    const url = new URL(window.location.href);
    [...url.searchParams.keys()]
      .filter((key) => key.startsWith(SIMULATOR_PARAM_PREFIX))
      .forEach((key) => url.searchParams.delete(key));
    Object.entries(inputs).forEach(([key, value]) => {
      if (value.trim()) url.searchParams.set(`${SIMULATOR_PARAM_PREFIX}${key}`, value.trim());
    });
    if (sexe) url.searchParams.set(SIMULATOR_SEXE_PARAM, sexe);
    if (categorie) url.searchParams.set(SIMULATOR_CATEGORIE_PARAM, categorie);
    if (url.href !== window.location.href) window.history.replaceState(null, "", url);
  }, [inputs, sexe, categorie, search]);

  return (
    <section className="space-y-4" aria-labelledby="simulateur-titre">
      <button
        type="button"
        onClick={() => {
          if (!open) trackEvent("simulator_open", { race_id: raceId });
          setOpen(!open);
        }}
        aria-expanded={open}
        className="flex w-full items-center justify-between gap-3 rounded-xl border border-gray-200 bg-white px-5 py-4 text-left hover:border-[#FC6B32]"
      >
        <span>
          <span
            id="simulateur-titre"
            className="flex items-center gap-2 text-2xl font-extrabold tracking-tight"
          >
            <Calculator size={22} aria-hidden className="text-[#FC6B32]" />
            Et moi ?
          </span>
          <span className="mt-1 block text-sm text-gray-500">
            Saisis tes temps pour voir où tu te serais classé dans cette épreuve.
          </span>
        </span>
        <ChevronDown
          size={20}
          aria-hidden
          className={`shrink-0 text-gray-400 transition-transform ${open ? "rotate-180" : ""}`}
        />
      </button>

      {open && (
        <div className="space-y-5 rounded-xl border border-gray-200 bg-white p-5">
          {failed && <p className="text-sm text-red-600">Impossible de charger les temps.</p>}
          {!failed && !data && <p className="text-sm text-gray-500">Chargement des temps…</p>}
          {data && (
            <SimulatorBody
              data={data}
              inputs={inputs}
              setInputs={setInputs}
              sexe={sexe}
              setSexe={setSexe}
              categorie={categorie}
              setCategorie={setCategorie}
              onChange={onChange}
            />
          )}
        </div>
      )}
    </section>
  );
}

function SimulatorBody({
  data,
  inputs,
  setInputs,
  sexe,
  setSexe,
  categorie,
  setCategorie,
  onChange,
}: {
  data: RaceTimes;
  inputs: Record<string, string>;
  setInputs: (inputs: Record<string, string>) => void;
  sexe: SexeFilter;
  setSexe: (sexe: SexeFilter) => void;
  categorie: string;
  setCategorie: (categorie: string) => void;
  onChange?: (mine: MySimulation | null) => void;
}) {
  // temps triés de chaque segment et du total, calculés une fois
  const sorted = useMemo(() => {
    const keys = ["total", ...data.segments.map((segment) => segment.key)];
    return Object.fromEntries(keys.map((key) => [key, timesOf(data.athletes, key)]));
  }, [data]);
  const byTotal = useMemo(
    () =>
      data.athletes
        .filter((athlete) => typeof athlete.total === "number")
        .sort((a, b) => (a.total as number) - (b.total as number) || a.clt - b.clt),
    [data]
  );
  const categories = useMemo(
    () =>
      sortCategories(
        [...new Set(data.athletes.map((athlete) => athlete.categorie).filter(Boolean))] as string[]
      ),
    [data]
  );

  // dans l'ordre de la course : natation, T1, vélo, T2, course à pied ; une transition que la
  // source ne publie pas n'est pas demandée (U20)
  const t1 = data.transitions.find((transition) => transition.key === "t1");
  const t2 = data.transitions.find((transition) => transition.key === "t2");
  const fields =
    data.segments.length === 3
      ? [data.segments[0], t1, data.segments[1], t2, data.segments[2]].filter(
          (field): field is { key: string; label: string } => field !== undefined
        )
      : [...data.segments, ...data.transitions];
  const unpublished = data.transitions_non_publiees ?? [];
  const parsed = Object.fromEntries(
    [...fields.map((field) => field.key), "total"].map((key) => [key, parseTime(inputs[key] ?? "")])
  );

  // Total : celui saisi, sinon la somme des segments quand tous sont remplis (transitions
  // comptées si elles le sont).
  const segmentsFilled = data.segments.every((segment) => typeof parsed[segment.key] === "number");
  const computedTotal =
    data.segments.length > 0 && segmentsFilled
      ? fields.reduce((sum, field) => sum + ((parsed[field.key] as number | null) ?? 0), 0)
      : null;
  const totalTyped = (inputs.total ?? "").trim() !== "";
  const total = totalTyped ? parsed.total : computedTotal;

  // Simulation remontée aux Repères et au classement (segments, transitions et total valides) ;
  // la clé texte évite de la renvoyer à chaque rendu.
  const validTimes: Record<string, number> = Object.fromEntries(
    fields
      .map((field): [string, unknown] => [field.key, parsed[field.key]])
      .concat([["total", total]])
      .filter((entry): entry is [string, number] => typeof entry[1] === "number")
  );
  const general = typeof total === "number" ? placement("Général", sorted.total, total) : null;
  const simulation: MySimulation = {
    times: validTimes,
    sexe,
    categorie,
    place: general?.place ?? null,
    count: sorted.total.length,
  };
  const simulationKey = JSON.stringify(simulation);
  useEffect(() => {
    onChange?.(JSON.parse(simulationKey));
  }, [simulationKey, onChange]);

  const setInput = (key: string, value: string) => setInputs({ ...inputs, [key]: value });
  const hasInput = Object.values(inputs).some((value) => value.trim() !== "");
  // champs vides (segments et transitions), signalés dès que l'utilisateur a commencé à saisir
  const missingFields = fields.filter((field) => parsed[field.key] === null);
  const warning = hasInput
    ? missingFieldsWarning({
        missing: missingFields.map((field) => field.label),
        missingSegments: missingFields
          .filter((field) => data.segments.includes(field))
          .map((field) => field.label),
        totalTyped,
        computedTotal,
      })
    : null;

  const rows: Placement[] = [];
  if (typeof total === "number") {
    if (general) rows.push(general);
    if (sexe) {
      const subset = timesOf(
        data.athletes.filter((athlete) => athlete.sexe === sexe),
        "total"
      );
      const bySex = placement(sexe === "M" ? "Hommes" : "Femmes", subset, total);
      if (bySex) rows.push(bySex);
    }
    if (categorie) {
      // catégorie FFTRI sans le sexe : celui choisi la restreint (S3 hommes), comme « MS3 »
      const subset = timesOf(
        data.athletes.filter(
          (athlete) => athlete.categorie === categorie && (!sexe || athlete.sexe === sexe)
        ),
        "total"
      );
      const sexLabel = sexe ? (sexe === "M" ? " (hommes)" : " (femmes)") : "";
      const byCategory = placement(
        `Catégorie ${categoryShort(categorie)}${sexLabel}`,
        subset,
        total
      );
      if (byCategory) rows.push(byCategory);
    }
  }
  for (const segment of data.segments) {
    const value = parsed[segment.key];
    if (typeof value === "number") {
      const row = placement(segment.label, sorted[segment.key], value);
      if (row) rows.push(row);
    }
  }

  const faster = typeof total === "number" ? countFaster(sorted.total, total) : 0;
  const ahead = typeof total === "number" && faster > 0 ? byTotal[faster - 1] : null;
  const behind = typeof total === "number" ? byTotal[faster] ?? null : null;

  return (
    <>
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
        {fields.map((field) => (
          <TimeInput
            key={field.key}
            label={field.label}
            value={inputs[field.key] ?? ""}
            invalid={parsed[field.key] === undefined}
            onChange={(value) => setInput(field.key, value)}
          />
        ))}
        <TimeInput
          label={totalTyped || data.segments.length === 0 ? "Total" : "Total (calculé)"}
          value={totalTyped ? inputs.total : computedTotal !== null ? formatTime(computedTotal) : ""}
          placeholder={data.segments.length > 0 ? "automatique" : "hh:mm:ss"}
          invalid={totalTyped && parsed.total === undefined}
          onChange={(value) => setInput("total", value)}
        />
      </div>
      {data.segments.length > 0 && unpublished.length > 0 && (
        <p className="text-xs text-gray-500">
          {unpublished.join(" et ")}{" "}
          {unpublished.length > 1 ? "ne sont pas publiées" : "n’est pas publiée"} par la source
          pour cette épreuve : {unpublished.length > 1 ? "elles sont comprises" : "elle est comprise"}{" "}
          dans les autres segments.
        </p>
      )}

      <div className="flex flex-wrap items-center gap-3 text-sm">
        <label className="flex items-center gap-2 text-gray-500">
          Sexe
          <select
            value={sexe}
            onChange={(event) => setSexe(event.target.value as SexeFilter)}
            className="rounded-lg border border-gray-200 bg-white px-2 py-1.5 font-semibold text-[#17202E]"
          >
            <option value="">—</option>
            <option value="M">Homme</option>
            <option value="F">Femme</option>
          </select>
        </label>
        {categories.length > 0 && (
          <label className="flex items-center gap-2 text-gray-500">
            Catégorie
            <select
              value={categorie}
              onChange={(event) => setCategorie(event.target.value)}
              className="rounded-lg border border-gray-200 bg-white px-2 py-1.5 font-semibold text-[#17202E]"
            >
              <option value="">—</option>
              {categories.map((value) => (
                <option key={value} value={value}>
                  {categoryLabel(value)}
                </option>
              ))}
            </select>
          </label>
        )}
        {totalTyped && data.segments.length > 0 && (
          <button
            type="button"
            onClick={() => setInput("total", "")}
            className="text-xs font-semibold text-[#FC6B32] hover:underline"
          >
            Recalculer le total depuis les segments
          </button>
        )}
        {(hasInput || sexe || categorie) && (
          <button
            type="button"
            // vide les temps (et donc les paramètres moi_… de l'adresse), le sexe et la catégorie
            onClick={() => {
              setInputs({});
              setSexe("");
              setCategorie("");
            }}
            className="ml-auto inline-flex items-center gap-1.5 rounded-lg border border-gray-200 px-3 py-1.5 text-xs font-semibold text-gray-600 hover:border-[#FC6B32] hover:text-[#FC6B32]"
          >
            <RotateCcw size={14} aria-hidden />
            Réinitialiser
          </button>
        )}
      </div>

      {warning && (
        <p
          role="status"
          className="flex items-start gap-2 rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-sm text-amber-900"
        >
          <TriangleAlert size={16} aria-hidden className="mt-0.5 shrink-0" />
          {warning}
        </p>
      )}

      {rows.length > 0 ? (
        <div className="overflow-x-auto">
          <table className="w-full min-w-[520px] text-sm">
            <thead>
              <tr className="border-b border-gray-200 text-left text-xs text-gray-500">
                <th className="py-2 pr-3 font-semibold" />
                <th className="py-2 pr-3 text-right font-semibold">Place</th>
                <th className="py-2 pr-3 text-right font-semibold">Top</th>
                <th className="py-2 pr-3 text-right font-semibold">Écart au premier</th>
                <th className="py-2 text-right font-semibold">Écart à la médiane</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <tr key={row.label} className="border-b border-gray-100">
                  <td className="py-2 pr-3 font-semibold text-[#17202E]">{row.label}</td>
                  <td className="py-2 pr-3 text-right tabular-nums">
                    <span className="font-bold">{row.place}ᵉ</span>
                    <span className="text-gray-400"> / {row.count}</span>
                  </td>
                  <td className="py-2 pr-3 text-right tabular-nums">
                    {Math.max(1, Math.ceil((row.place / row.count) * 100))} %
                  </td>
                  <td className="py-2 pr-3 text-right font-mono tabular-nums">
                    {formatGap(row.gapFirst)}
                  </td>
                  <td className="py-2 text-right font-mono tabular-nums">
                    {formatGap(row.gapMedian)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <p className="text-sm text-gray-500">
          Saisis un temps (ex. « 1:35:00 » ou « 32:00 ») pour voir ta place.
        </p>
      )}

      {(ahead || behind) && (
        <p className="text-sm text-gray-600">
          {ahead && (
            <>
              Juste devant : <Neighbour athlete={ahead} />
            </>
          )}
          {ahead && behind && " · "}
          {behind && (
            <>
              Juste derrière : <Neighbour athlete={behind} />
            </>
          )}
        </p>
      )}

      <p className="text-xs text-gray-400">
        Comparaison avec les classés de cette édition (sans les temps suspects) : elle ne tient
        pas compte des conditions du jour ni des écarts de parcours.
      </p>
    </>
  );
}

function TimeInput({
  label,
  value,
  invalid,
  placeholder = "hh:mm:ss",
  onChange,
}: {
  label: string;
  value: string;
  invalid: boolean;
  placeholder?: string;
  onChange: (value: string) => void;
}) {
  return (
    <label className="block text-xs font-semibold text-gray-500">
      {label}
      <input
        type="text"
        inputMode="numeric"
        value={value}
        placeholder={placeholder}
        onChange={(event) => onChange(event.target.value)}
        // Saisie sans « : » (clavier numérique du téléphone) : remise au format hh:mm:ss en
        // quittant la case, pour que l'on voie comment le temps a été lu.
        onBlur={() => {
          const seconds = parseTime(value);
          if (typeof seconds === "number" && !/^\d{1,3}:\d{2}(:\d{2})?$/.test(value.trim())) {
            onChange(formatTime(seconds));
          }
        }}
        aria-label={label}
        aria-invalid={invalid}
        className={`mt-1 w-full rounded-lg border px-3 py-2 font-mono text-sm text-[#17202E] ${
          invalid ? "border-red-400" : "border-gray-200"
        }`}
      />
      {invalid && (
        <span className="mt-1 block font-normal text-red-600">
          Format : 1:35:00, ou 13500 sans « : »
        </span>
      )}
    </label>
  );
}

function Neighbour({ athlete }: { athlete: TimedAthlete }) {
  const time = typeof athlete.total === "number" ? formatTime(athlete.total) : "";
  const label = `${athlete.clt}ᵉ ${athlete.nom}`;
  return (
    <span className="whitespace-nowrap">
      {athlete.athlete_id ? (
        <Link
          href={`/athletes/${athlete.athlete_id}`}
          className="font-semibold text-[#17202E] hover:text-[#FC6B32]"
        >
          {label}
        </Link>
      ) : (
        <span className="font-semibold text-[#17202E]">{label}</span>
      )}{" "}
      <span className="font-mono tabular-nums text-gray-500">{time}</span>
    </span>
  );
}
