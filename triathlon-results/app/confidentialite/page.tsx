import type { Metadata } from "next";
import type { ReactNode } from "react";
import Link from "next/link";
import { ArrowLeft } from "lucide-react";

import { pageMetadata } from "@/lib/seo";
import {
  MAX_PLANNED_RACES,
  MAX_SEEN_RESULTS,
  MY_ATHLETE_COOKIE,
  PLANNED_RACES_COOKIE,
  SEEN_RESULTS_COOKIE,
} from "@/lib/suivi";

export const metadata: Metadata = pageMetadata(
  "Confidentialité",
  "Données traitées par RANKED : résultats publics des athlètes, cookies de « Mon suivi », " +
    "mesure d'audience, suivi des erreurs et retours des utilisateurs, et comment exercer vos droits.",
  "/confidentialite"
);

const CONTACT_EMAIL = "contact@ranked.coach";
/** Date de la dernière mise à jour du texte, à changer à chaque modification. */
const UPDATED_ON = "30 novembre 2026";

/**
 * Politique de confidentialité. Le contenu décrit le fonctionnement réel du site (voir
 * frontend.md, backend.md, deploiement.md) : à mettre à jour avec lui (cookies, services tiers).
 */
export default function PrivacyPage() {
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
        <h1 className="mt-3 text-3xl font-black sm:text-4xl">Confidentialité</h1>
        <p className="mt-3 max-w-2xl text-sm text-gray-300">
          Quelles données le site traite, pourquoi, et comment exercer vos droits. Mise à jour le{" "}
          {UPDATED_ON}.
        </p>
      </section>

      <article className="max-w-3xl space-y-8 rounded-xl border border-gray-200 bg-white p-6 text-sm leading-relaxed text-gray-700 sm:p-8">
        <Section title="Responsable du traitement">
          <p>
            RANKED est édité à titre personnel par Louis Vilpoux (voir les{" "}
            <Link href="/mentions-legales" className="font-semibold text-[#FC6B32] hover:underline">
              mentions légales
            </Link>
            ). Pour toute question ou demande concernant vos données : <Mail />.
          </p>
        </Section>

        <Section title="Résultats des athlètes">
          <p>
            RANKED rassemble des résultats de triathlon, duathlon et autres sports d’endurance déjà
            publiés en ligne par les chronométreurs et organisateurs (FFTRI, prolivesport,
            chronoweb, protiming, timingzone). Pour chaque participant : nom et prénom, club, sexe,
            catégorie d’âge, place, temps total et temps intermédiaires, tels que publiés par la
            source. Ils servent à afficher les classements, les profils d’athlètes et leurs
            statistiques (progression, duels).
          </p>
          <p>
            Base légale : l’intérêt légitime à rendre consultables et comparables des résultats
            sportifs déjà publics. Les profils sont reconstitués automatiquement à partir des noms :
            deux homonymes peuvent être réunis, ou un même athlète apparaître deux fois.
          </p>
          <p>
            <strong className="text-[#17202E]">Ne plus apparaître sur RANKED</strong> : écrivez à{" "}
            <Mail /> en indiquant le lien de votre profil ou des classements concernés. Votre nom
            sera retiré des pages du site. Vous pouvez aussi demander la correction d’un résultat
            mal attribué. Le résultat reste publié par la source d’origine, à qui il faut s’adresser
            pour le faire retirer de son site.
          </p>
        </Section>

        <Section title="Cookies">
          <p>
            Le site n’utilise aucun cookie publicitaire ni de mesure d’audience. Seule la page
            « Mon suivi » dépose des cookies, quand vous l’utilisez : ils servent uniquement à cette
            fonction, restent sur votre appareil et ne sont pas lus par des tiers. Ils ne demandent
            donc pas de consentement.
          </p>
          <ul className="list-disc space-y-1 pl-5">
            <li>
              <Code>{MY_ATHLETE_COOKIE}</Code> : le profil que vous avez choisi avec « C’est moi ».
            </li>
            <li>
              <Code>{PLANNED_RACES_COOKIE}</Code> : vos courses à venir ({MAX_PLANNED_RACES} au
              plus), avec leur date d’ajout et la date prévue si vous l’indiquez.
            </li>
            <li>
              <Code>{SEEN_RESULTS_COOKIE}</Code> : les épreuves de vos derniers résultats déjà vus (
              {MAX_SEEN_RESULTS} au plus), pour signaler les nouveaux.
            </li>
          </ul>
          <p>
            Durée : un an, prolongée à chaque modification. « Ce n’est pas moi » sur la page Mon
            suivi efface le profil choisi ; vous pouvez aussi supprimer ces cookies depuis votre
            navigateur. Rien de tout cela n’est enregistré sur nos serveurs.
          </p>
        </Section>

        <Section title="Mesure d’audience">
          <p>
            Les pages vues et quelques actions (recherche, ouverture de « Et moi ? », « C’est moi »,
            « Je la cours », ouverture d’un duel) sont comptées avec Umami Cloud, sans cookie et
            sans identifier les visiteurs : seules des statistiques globales sont consultées. Aucune
            donnée saisie (temps, recherche d’un nom, message) n’est transmise avec ces actions.
          </p>
        </Section>

        <Section title="Suivi des erreurs">
          <p>
            Les erreurs du site et un échantillon des temps de chargement sont envoyés à Sentry
            (données hébergées dans l’Union européenne), pour corriger les problèmes. Sentry est
            configuré pour ne recevoir ni adresse IP, ni cookies, ni en-têtes, ni contenu des
            formulaires.
          </p>
        </Section>

        <Section title="Retours des utilisateurs">
          <p>
            Le bouton « Un avis ? Un bug ? » envoie votre message par e-mail à l’équipe RANKED, via
            le service d’envoi Brevo (France), avec l’adresse de la page et la taille de la
            fenêtre. Votre adresse e-mail est facultative : si vous la donnez, elle sert uniquement
            à vous répondre. Le message n’est pas enregistré dans une base de données du site.
            L’adresse IP sert seulement à limiter le nombre d’envois, en mémoire, sans être
            conservée.
          </p>
        </Section>

        <Section title="Hébergement">
          <p>
            Le site et sa base de données sont hébergés en France sur un serveur loué chez OVH. Le
            journal technique de l’application enregistre l’adresse et la durée de chaque requête,
            sans adresse IP ni texte des recherches.
          </p>
        </Section>

        <Section title="Vos droits">
          <p>
            Vous disposez d’un droit d’accès, de rectification, d’effacement et d’opposition sur
            les données qui vous concernent. Pour les exercer : <Mail />. Si vous estimez, après
            nous avoir contactés, que vos droits ne sont pas respectés, vous pouvez adresser une
            réclamation à la{" "}
            <a
              href="https://www.cnil.fr/fr/plaintes"
              className="font-semibold text-[#FC6B32] hover:underline"
              rel="noopener"
            >
              CNIL
            </a>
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

function Code({ children }: { children: ReactNode }) {
  return (
    <code className="rounded bg-gray-100 px-1.5 py-0.5 font-mono text-xs text-[#17202E]">
      {children}
    </code>
  );
}
