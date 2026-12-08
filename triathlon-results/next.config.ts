import type { NextConfig } from "next";

type Redirect = Awaited<ReturnType<NonNullable<NextConfig["redirects"]>>>[number];

/**
 * www.<domaine> → <domaine> (308, même chemin et mêmes paramètres) : une seule adresse pour les
 * visiteurs, les liens partagés et Google. Le domaine vient de SITE_URL (lue au build) ; sans
 * SITE_URL, ou si elle est elle-même en www, aucune redirection.
 */
function wwwRedirects(): Redirect[] {
  const siteUrl = process.env.SITE_URL?.replace(/\/+$/, "");
  if (!siteUrl) return [];
  const { hostname } = new URL(siteUrl);
  if (hostname.startsWith("www.")) return [];
  return [
    {
      source: "/:path*",
      has: [{ type: "host", value: `www.${hostname}` }],
      destination: `${siteUrl}/:path*`,
      permanent: true,
    },
  ];
}

/**
 * Robots qui reçoivent les métadonnées (title, description, canonical, robots) dans le <head>.
 * Pour les autres visiteurs, Next.js les envoie en fin de page (« streaming metadata ») ; Google
 * ne lit pas un canonical placé dans le <body> (« Page en double sans URL canonique » dans la
 * Search Console, 08/12/2026). Liste par défaut de Next.js 16
 * (node_modules/next/dist/shared/lib/router/utils/html-bots.js), plus Googlebot.
 */
const HTML_LIMITED_BOTS = new RegExp(
  [
    "Googlebot",
    "[\\w-]+-Google",
    "Google-[\\w-]+",
    "Chrome-Lighthouse",
    "Slurp",
    "DuckDuckBot",
    "baiduspider",
    "yandex",
    "sogou",
    "bitlybot",
    "tumblr",
    "vkShare",
    "quora link preview",
    "redditbot",
    "ia_archiver",
    "Bingbot",
    "BingPreview",
    "applebot",
    "facebookexternalhit",
    "facebookcatalog",
    "Twitterbot",
    "LinkedInBot",
    "Slackbot",
    "Discordbot",
    "WhatsApp",
    "SkypeUriPreview",
    "Yeti",
    "googleweblight",
  ].join("|"),
  "i"
);

const nextConfig: NextConfig = {
  // Serveur Node autonome pour l'image Docker (Dockerfile, déploiement Coolify).
  output: "standalone",
  async redirects() {
    return wwwRedirects();
  },
  htmlLimitedBots: HTML_LIMITED_BOTS,
  /* config options here */
  experimental: {
    agentFeedback: true,
  },
  cacheComponents: true,
  partialPrefetching: true,
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
