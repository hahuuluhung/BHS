import AsyncStorage from '@react-native-async-storage/async-storage';

const DRAFT_PREFIX = 'bhs:unsaved:';

export async function readDraft(key) {
  if (!key) return null;
  try {
    const value = await AsyncStorage.getItem(`${DRAFT_PREFIX}${key}`);
    return value ? JSON.parse(value) : null;
  } catch {
    return null;
  }
}

export async function writeDraft(key, value) {
  if (!key) return;
  try {
    await AsyncStorage.setItem(`${DRAFT_PREFIX}${key}`, JSON.stringify(value));
  } catch {
    // Keep the form usable if device storage is unavailable.
  }
}

export async function clearDraft(key) {
  if (!key) return;
  try {
    await AsyncStorage.removeItem(`${DRAFT_PREFIX}${key}`);
  } catch {
    // The server copy remains available if device storage is unavailable.
  }
}