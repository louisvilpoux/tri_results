import type { Metadata } from "next";
import type { ReactNode } from "react";
import Link from "next/link";
import { ArrowLeft } from "lucide-react";

import { pageMetadata } from "@/lib/seo";

export const metadata: Metadata = pageMetadata(
  "Mentions légales",
  "Éditeur, directeur de la publication, hébergeur et origine des résultats publiés sur RANKED.",
  "/mentions-legales"
);

const CONTACT_EMAIL = "contact@ranked.coach";
/** Date de la dernière mise à jour du texte, à changer à chaque modification. */
const UPDATED_ON = "30 novembre 2026";

/**
 * Mentions légales (loi n° 2004-575 du 21 juin 2004, article 6). Site édité par un particulier, à
 * titre non professionnel. À mettre à jour en cas de changement d'éditeur ou d'hébergeur
 * (deploiement.md).
 */
export default function LegalNoticePage() {
  return (
    <div className="space-y-8">
      <Link
        href="/"
        className="inline-flex items-center gap-2 text-sm font-semibold text-gray-500 hover:text-[#FC6B32]"
      >
        <ArrowLeft size={16} />
        Retour à l’accueil
      </Link>

      <section className="rounded-2xl bg-[#17202E] p-6 text-white sm:p-8">
        <p className="text-xs font-bold uppercase tracking-widest text-[#FC6B32]">RANKED</p>
        <h1 className="mt-3 text-3xl font-black sm:text-4xl">Mentions légales</h1>
        <p className="mt-3 max-w-2xl text-sm text-gray-300">Mise à jour le {UPDATED_ON}.</p>
      </section>

      <article className="max-w-3xl space-y-8 rounded-xl border border-gray-200 bg-white p-6 text-sm leading-relaxed text-gray-700 sm:p-8">
        <Section title="Éditeur">
          <p>
            RANKED est édité par Louis Vilpoux, particulier, à titre non professionnel.
            <br />
            Contact : <Mail />
          </p>
          <p>Directeur de la publication : Louis Vilpoux.</p>
        </Section>

        <Section title="Hébergeur">
          <p>
            OVH SAS
            <br />
            2 rue Kellermann, 59100 Roubaix, France
            <br />
            <a
              href="https://www.ovhcloud.com"
              className="font-semibold text-[#FC6B32] hover:underline"
              rel="noopener"
            >
              www.ovhcloud.com
            </a>
          </p>
        </Section>

        <Section title="Origine des résultats">
          <p>
            Les résultats affichés sont repris des classements publiés en ligne par les
            chronométreurs et organisateurs (FFTRI, prolivesport, chronoweb, protiming,
            timingzone). Ils sont rassemblés, mis en forme et rapprochés automatiquement : des
            erreurs de la source ou du rapprochement (homonymes, temps mal publiés) sont possibles.
            Les statistiques, estimations et comparaisons (repères, « Et moi ? », progression,
            duels, prochaines éditions estimées) sont calculées à partir de ces résultats et sont
            données à titre indicatif.
          </p>
          <p>
            Pour signaler une erreur : le bouton « Un avis ? Un bug ? » de chaque page, ou <Mail />.
            Le classement officiel reste celui de l’organisateur.
          </p>
        </Section>

        <Section title="Données personnelles">
          <p>
            Les données traitées, les cookies et la façon d’exercer vos droits, dont le retrait de
            votre nom, sont décrits dans la page{" "}
            <Link href="/confidentialite" className="font-semibold text-[#FC6B32] hover:underline">
              Confidentialité
            </Link>
            .
          </p>
        </Section>
      </article>
    </div>
  );
}

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="space-y-3">
      <h2 className="text-lg font-extrabold tracking-tight text-[#17202E]">{title}</h2>
      {children}
    </section>
  );
}

function Mail() {
  return (
    <a
      href={`mailto:${CONTACT_EMAIL}`}
      className="font-semibold text-[#FC6B32] hover:underline"
    >
      {CONTACT_EMAIL}
    </a>
  );
}
