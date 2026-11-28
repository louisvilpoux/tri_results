import Link from "next/link";
import { Activity, Search } from "lucide-react";

import { SearchForm } from "@/components/search/search-form";

// shortLabel : libellé sur mobile, pour que la navigation tienne à côté du logo.
const navigation: { label: string; shortLabel?: string; href: string }[] = [
  { label: "Courses", href: "/races" },
  { label: "Athlètes", href: "/athletes" },
  // profil choisi par « C'est moi », courses à venir, rivaux (cookies, sans compte)
  { label: "Mon suivi", shortLabel: "Suivi", href: "/moi" },
];

export function Header() {
  return (
    <header className="sticky top-0 z-50 border-b border-gray-200 bg-white/95 backdrop-blur">
      <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8">

        {/* Logo */}
        <Link href="/" aria-label="RANKED, accueil" className="flex items-center gap-2">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-[#FC6B32] text-white">
            <Activity size={21} strokeWidth={2.5} />
          </div>

          <span className="text-xl font-black tracking-tight text-[#17202E]">
            RANKED<span className="text-[#FC6B32]">.</span>
          </span>
        </Link>

        {/* Navigation */}
        <nav className="flex items-center gap-3 sm:gap-8">
          {navigation.map((item) => (
            <Link
              key={item.href}
              href={item.href}
              className="whitespace-nowrap text-sm font-semibold text-gray-600 transition-colors hover:text-[#FC6B32]"
            >
              {item.shortLabel ? (
                <>
                  <span className="sm:hidden">{item.shortLabel}</span>
                  <span className="hidden sm:inline">{item.label}</span>
                </>
              ) : (
                item.label
              )}
            </Link>
          ))}
        </nav>

        {/* Recherche : champ sur ordinateur, icône vers /search sur mobile */}
        <div className="hidden md:block">
          <SearchForm variant="header" />
        </div>
        <Link
          href="/search"
          aria-label="Rechercher"
          className="flex items-center rounded-lg border border-gray-200 p-2 text-gray-600 transition-colors hover:border-[#FC6B32] hover:text-[#FC6B32] md:hidden"
        >
          <Search size={17} />
        </Link>
      </div>
    </header>
  );
}