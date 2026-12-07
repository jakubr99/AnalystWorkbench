import { useSearchParams } from "react-router-dom";

/** Otwiera panel szczegółów artefaktu (parametr ?a= w adresie — da się podlinkować). */
export function useOpenArtifact() {
  const [params, setParams] = useSearchParams();
  return (id: string) => {
    const next = new URLSearchParams(params);
    next.set("a", id);
    setParams(next);
  };
}
