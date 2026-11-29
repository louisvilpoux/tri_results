"use client";

import { useEffect } from "react";

import { replaceMyAthlete } from "@/app/moi/actions";

/**
 * Le profil de « Mon suivi » a été réuni à un autre (redirection) : la page affiche déjà le
 * nouveau profil ; on écrit son id dans le cookie, une fois, pour les visites suivantes et pour
 * le bouton « C'est moi » du profil.
 */
export function FollowMyAthlete({ athleteId }: { athleteId: number }) {
  useEffect(() => {
    void replaceMyAthlete(athleteId);
  }, [athleteId]);
  return null;
}
