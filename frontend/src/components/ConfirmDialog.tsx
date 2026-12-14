import { useEffect, useRef, useState } from "react";

/**
 * Wspólne okno potwierdzenia zamiast window.confirm (uwaga 6 z przeglądu iteracji 6).
 * Użycie: `if (!(await confirmDialog({ title, message, confirmLabel, danger }))) return;`
 * TYMCZASOWE: docelowa wersja przychodzi z wątku „Popraw komunikaty, rozwijanie i potwierdzenia” — przy merge bierzemy tamtą.
 */
export type ConfirmOptions = { title: string; message?: string; confirmLabel?: string; cancelLabel?: string; danger?: boolean };
type Pending = ConfirmOptions & { resolve: (ok: boolean) => void };

let show: ((p: Pending) => void) | null = null;

export function confirmDialog(options: ConfirmOptions): Promise<boolean> {
  return new Promise((resolve) => (show ? show({ ...options, resolve }) : resolve(false)));
}

export function ConfirmHost() {
  const [pending, setPending] = useState<Pending | null>(null);
  const confirmRef = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    show = setPending;
    return () => {
      show = null;
    };
  }, []);
  useEffect(() => {
    if (!pending) return;
    confirmRef.current?.focus();
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && close(false);
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  });
  if (!pending) return null;
  function close(ok: boolean) {
    pending?.resolve(ok);
    setPending(null);
  }
  return (
    <div className="modal-bg" onMouseDown={(e) => e.target === e.currentTarget && close(false)}>
      <div className="modal" role="alertdialog" aria-modal="true" aria-label={pending.title}>
        <h2>{pending.title}</h2>
        {pending.message && <p>{pending.message}</p>}
        <div className="row" style={{ justifyContent: "flex-end" }}>
          <button className="btn" onClick={() => close(false)}>
            {pending.cancelLabel ?? "Anuluj"}
          </button>
          <button ref={confirmRef} className={`btn ${pending.danger ? "danger-fill" : "pri"}`} onClick={() => close(true)}>
            {pending.confirmLabel ?? "Potwierdź"}
          </button>
        </div>
      </div>
    </div>
  );
}
