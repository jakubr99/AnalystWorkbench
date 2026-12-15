import { useSearchParams } from "react-router-dom";

/** Otwiera panel szczegółów artefaktu (parametr ?a= w adresie — da się podlinkować). */
export function useOpenArtifact() {
  const [params, setParams] = useSearchParams();
  // `ac` (numer kryterium od 1) — podświetla kryterium akceptacji w otwartym artefakcie (z karty kandydata do biblioteki)
  return (id: string, ac?: number) => {
    const next = new URLSearchParams(params);
    next.set("a", id);
    if (ac) next.set("ac", String(ac));
    else next.delete("ac");
    setParams(next);
  };
}
