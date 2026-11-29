"use client";

import type { ReactNode } from "react";

import { trackEvent, type AnalyticsEventName, type AnalyticsEvents } from "@/lib/analytics";

/**
 * Bouton d'envoi d'un formulaire (action serveur) qui compte son clic dans la mesure d'audience :
 * un composant serveur ne peut pas poser de onClick lui-même.
 */
export function TrackedSubmit<Name extends AnalyticsEventName>({
  event,
  data,
  className,
  title,
  children,
}: {
  event: Name;
  data: AnalyticsEvents[Name];
  className?: string;
  title?: string;
  children: ReactNode;
}) {
  return (
    <button
      type="submit"
      title={title}
      className={className}
      onClick={() => trackEvent(event, data)}
    >
      {children}
    </button>
  );
}
