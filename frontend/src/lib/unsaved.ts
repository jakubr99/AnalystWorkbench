/** Ochrona przed utratą pracy (uwaga 44): formularze z niezapisanymi zmianami mają atrybut data-dirty="true". */
export const UNSAVED_MSG = "Masz niezapisane zmiany. Zamknąć bez zapisywania?";

export const confirmDiscard = (dirty: boolean) => !dirty || window.confirm(UNSAVED_MSG);

export const hasUnsavedForm = () => !!document.querySelector('form[data-dirty="true"]');
