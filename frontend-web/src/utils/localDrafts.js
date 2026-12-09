const DRAFT_PREFIX = 'bhs:unsaved:';

export function readLocalDraft(key) {
  if (!key) return null;
  try {
    const value = localStorage.getItem(`${DRAFT_PREFIX}${key}`);
    return value ? JSON.parse(value) : null;
  } catch {
    return null;
  }
}

export function writeLocalDraft(key, value) {
  if (!key) return;
  try {
    localStorage.setItem(`${DRAFT_PREFIX}${key}`, JSON.stringify(value));
  } catch {
    // Keep the form usable if browser storage is unavailable.
  }
}

export function clearLocalDraft(key) {
  if (!key) return;
  try {
    localStorage.removeItem(`${DRAFT_PREFIX}${key}`);
  } catch {
    // The server copy remains available if browser storage is unavailable.
  }
}