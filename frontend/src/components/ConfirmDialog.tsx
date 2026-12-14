import { useEffect, useRef, useState } from "react";

/**
 * Wspólne okno potwierdzenia — zamiast window.confirm / alert (zasada projektu, docs/dev/architektura.md).
 * Użycie: `if (!(await confirmDialog({ title, message, confirmLabel, danger }))) return;`
 * Komponent <ConfirmHost /> jest zamontowany raz, w main.tsx.
 */
export type ConfirmOptions = {
  title: string;
  message?: string;
  confirmLabel?: string;
  cancelLabel?: string;
  /** Czerwony przycisk potwierdzenia — dla operacji usuwających lub nieodwracalnych. */
  danger?: boolean;
};

type Pending = ConfirmOptions & { resolve: (ok: boolean) => void };

let show: ((p: Pending) => void) | null = null;

// eslint-disable-next-line react-refresh/only-export-components
export function confirmDialog(options: ConfirmOptions): Promise<boolean> {
  return new Promise((resolve) => {
    if (!show) return resolve(false);
    show({ ...options, resolve });
  });
}

export function ConfirmHost() {
  const [pending, setPending] = useState<Pending | null>(null);
  const cancelRef = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    show = (p) =>
      setPending((prev) => {
        prev?.resolve(false); // wcześniejsze, niezamknięte pytanie nie zostaje bez odpowiedzi
        return p;
      });
    return () => {
      show = null;
    };
  }, []);

  const close = (ok: boolean) => {
    pending?.resolve(ok);
    setPending(null);
  };

  useEffect(() => {
    if (!pending) return;
    cancelRef.current?.focus();
    // Faza przechwytywania: Esc zamyka tylko to okno, nie okno pod spodem.
    const onKey = (e: KeyboardEvent) => {
      if (e.key !== "Escape") return;
      e.stopImmediatePropagation();
      e.preventDefault();
      pending.resolve(false);
      setPending(null);
    };
    window.addEventListener("keydown", onKey, true);
    return () => window.removeEventListener("keydown", onKey, true);
  }, [pending]);

  if (!pending) return null;
  return (
    <div className="modal-bg confirm-bg">
      <div className="modal confirm" role="alertdialog" aria-modal="true" aria-labelledby="confirm-title">
        <h2 id="confirm-title">{pending.title}</h2>
        {pending.message && <p className="muted">{pending.message}</p>}
        <div className="row confirm-actions">
          <button ref={cancelRef} type="button" className="btn" onClick={() => close(false)}>
            {pending.cancelLabel ?? "Anuluj"}
          </button>
          <button type="button" className={`btn ${pending.danger ? "danger-fill" : "pri"}`} onClick={() => close(true)}>
            {pending.confirmLabel ?? "Potwierdź"}
          </button>
        </div>
      </div>
    </div>
  );
}
