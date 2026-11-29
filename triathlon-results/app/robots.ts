import type { MetadataRoute } from "next";

import { getSitemapAthletesCount } from "@/lib/api";
import { SITE_URL } from "@/lib/seo";

/**
 * robots.txt : tout est explorable sauf la recherche, les duels et « Mon suivi » (pages sans
 * contenu propre, non indexées : les duels se combinent à l'infini et chaque profil en propose
 * une douzaine, qui coûteraient au robot et à l'API sans rien apporter au référencement). Liste les
 * sitemaps : /sitemap.xml (courses et classements) et les fichiers d'athlètes qui contiennent
 * des URL (app/athletes/sitemap.ts).
 */
export default async function robots(): Promise<MetadataRoute.Robots> {
  let athletePages = 0;
  try {
    athletePages = (await getSitemapAthletesCount()).pages;
  } catch {
    // API indisponible : seul le sitemap des courses est annoncé
  }

  return {
    rules: { userAgent: "*", allow: "/", disallow: ["/search", "/duel", "/moi"] },
    sitemap: [
      `${SITE_URL}/sitemap.xml`,
      ...Array.from(
        { length: athletePages },
        (_, page) => `${SITE_URL}/athletes/sitemap/${page}.xml`
      ),
    ],
  };
}
