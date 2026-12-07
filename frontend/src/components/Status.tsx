import type { Schemas } from "../api/client";
import { STATUS_LABEL } from "../lib/labels";

/** Etykieta statusu w kolorze gotowości (czerwony → zielony). */
export function StatusChip({ status }: { status: Schemas["ArtifactStatus"] }) {
  return <span className={`status st-${status}`}>{STATUS_LABEL[status]}</span>;
}
