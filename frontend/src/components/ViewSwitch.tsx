import { Link } from "react-router-dom";

/** Przełącznik widoków w obrębie jednej zakładki paska (np. Źródła | Propozycje, Lista | Mapa) — iteracja 13, ADR-29. */
export function ViewSwitch({ label, current, views }: { label: string; current: string; views: { id: string; to: string; label: React.ReactNode }[] }) {
  return (
    <nav className="segmented view-switch" aria-label={label}>
      {views.map((v) => (
        <Link key={v.id} to={v.to} aria-current={v.id === current ? "page" : undefined}>
          {v.label}
        </Link>
      ))}
    </nav>
  );
}
