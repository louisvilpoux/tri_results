"use client";

import { useEffect } from "react";

/**
 * Mémorise, après l'affichage de /moi, les épreuves des derniers résultats (cookie
 * ranked_vus, voir lib/suivi.ts) : à la visite suivante, seuls les résultats apparus depuis
 * portent le badge « Nouveau ». Écrit par le navigateur et non par une action serveur, qui ferait
 * rendre à nouveau la page et retirerait tout de suite les badges.
 */
export function MarkSeen({
  cookieName,
  raceIds,
  maxAge,
}: {
  cookieName: string;
  raceIds: number[];
  maxAge: number;
}) {
  const value = raceIds.join(".");
  useEffect(() => {
    const secure = window.location.protocol === "https:" ? "; secure" : "";
    document.cookie = `${cookieName}=${value}; path=/; max-age=${maxAge}; samesite=lax${secure}`;
  }, [cookieName, value, maxAge]);
  return null;
}
