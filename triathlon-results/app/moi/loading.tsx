// Frontière Suspense de la route : la page lit les cookies et searchParams.
export default function Loading() {
  return (
    <div className="space-y-8" aria-busy="true" aria-label="Chargement de mon suivi">
      <div className="h-5 w-40 animate-pulse rounded bg-gray-200" />
      <div className="h-48 animate-pulse rounded-2xl bg-[#17202E]/90" />
      <div className="grid gap-3 lg:grid-cols-2">
        {Array.from({ length: 4 }, (_, index) => (
          <div key={index} className="h-48 animate-pulse rounded-xl bg-white" />
        ))}
      </div>
    </div>
  );
}
