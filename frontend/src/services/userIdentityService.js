const USER_ID_STORAGE_KEY = 'prepmate_user_id';

const UUID_REGEX =
  /^[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;

function generateUuidV4() {
  if (typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function') {
    return crypto.randomUUID();
  }

  return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, (char) => {
    const rand = Math.floor(Math.random() * 16);
    const value = char === 'x' ? rand : (rand & 0x3) | 0x8;
    return value.toString(16);
  });
}

export function isValidUuid(value) {
  return typeof value === 'string' && UUID_REGEX.test(value.trim());
}

/**
 * Return the persistent anonymous user UUID stored in localStorage,
 * generating one if absent or invalid.
 * @returns {string}
 */
export function getUserId() {
  try {
    const existing = localStorage.getItem(USER_ID_STORAGE_KEY);
    if (existing && isValidUuid(existing)) {
      return existing.trim();
    }
    const created = generateUuidV4();
    localStorage.setItem(USER_ID_STORAGE_KEY, created);
    return created;
  } catch {
    return generateUuidV4();
  }
}
