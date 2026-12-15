import { confirmDialog } from "../components/ConfirmDialog";

/** Ochrona przed utratą pracy (uwaga 44): formularze z niezapisanymi zmianami mają atrybut data-dirty="true". */
export const confirmDiscard = async (dirty: boolean) =>
  !dirty ||
  confirmDialog({
    title: "Niezapisane zmiany",
    message: "Masz niezapisane zmiany. Zamknąć bez zapisywania?",
    confirmLabel: "Zamknij bez zapisywania",
    cancelLabel: "Wróć do edycji",
    danger: true,
  });

export const hasUnsavedForm = () => !!document.querySelector('form[data-dirty="true"]');
