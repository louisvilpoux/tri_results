// Frontière Suspense de la route : la page lit searchParams et les cookies.
export default function Loading() {
  return (
    <div className="space-y-8" aria-busy="true" aria-label="Chargement du duel">
      <div className="h-5 w-40 animate-pulse rounded bg-gray-200" />
      <div className="h-56 animate-pulse rounded-2xl bg-[#17202E]/90" />
      <div className="space-y-3">
        {Array.from({ length: 4 }, (_, index) => (
          <div key={index} className="h-36 animate-pulse rounded-xl bg-white" />
        ))}
      </div>
    </div>
  );
}
