import type { Schemas } from "../api/client";
import { AI_TIER_LABEL } from "../lib/labels";
import { confirmDialog } from "./ConfirmDialog";

type Op = Pick<Schemas["AiOperationOut"], "model" | "provider" | "tier" | "provider_slot">;
export type Secondary = Schemas["AiSecondaryOut"];

/** Model operacji z poziomem i dostawcą (ADR-26): „gemini-flash-lite · poziom mały”, a przy zapasowym — znacznik. */
export function ModelChip({ op }: { op: Op }) {
  if (op.provider === "skrypt") return null;
  return (
    <span className="model-chip" data-testid="model-chip">
      <span className="chip">
        {op.model ?? op.provider}
        {op.tier && ` · poziom ${AI_TIER_LABEL[op.tier]}`}
      </span>
      {op.provider_slot === "secondary" && <span className="chip warn">zapasowy dostawca</span>}
    </span>
  );
}

/**
 * Zgoda analityka na zapasowego dostawcę (Z11-1): przełączenie nigdy nie dzieje się po cichu — dane trafią do innej
 * firmy, na darmowym planie także do trenowania modeli.
 */
// eslint-disable-next-line react-refresh/only-export-components
export function askSecondary(secondary: Secondary, what: string): Promise<boolean> {
  return confirmDialog({
    title: `Użyć zapasowego dostawcy (${secondary.label ?? secondary.provider})?`,
    message:
      `Limit głównego modelu na dziś jest wyczerpany. ${what} wyślemy do zapasowego dostawcy` +
      (secondary.model ? ` (model ${secondary.model})` : "") +
      ". Treść trafi do innej firmy niż zwykle" +
      (secondary.free_plan ? ", a na darmowym planie może służyć do trenowania modeli — tylko dane fikcyjne" : "") +
      ". Dane osobowe są maskowane jak zawsze.",
    confirmLabel: "Użyj zapasowego",
  });
}

/** Przycisk „Użyj zapasowego dostawcy”, gdy trasa jest zablokowana, a zapasowy ma jeszcze limit. */
export function SecondaryOffer(props: { secondary?: Secondary | null; what: string; disabled?: boolean; onConfirm: () => void }) {
  const s = props.secondary;
  if (!s || s.blocked) return null;
  return (
    <button
      type="button"
      className="btn sm"
      disabled={props.disabled}
      onClick={() => void askSecondary(s, props.what).then((ok) => ok && props.onConfirm())}
    >
      Użyj zapasowego dostawcy ({s.label ?? s.provider})
    </button>
  );
}
