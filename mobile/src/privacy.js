// Device-only, optional preferences. They are never identity or a push subscription.
const KEY = 'pb-mobile:privacy:v1';
const RECENT_KEY = 'pb-mobile:recent';
const DEFAULTS = Object.freeze({rememberRecent: false, invitationInterest: false, turnInterest: false});
const OPTIONS = Object.keys(DEFAULTS);

// This build contains no provider SDK, credentials, registration endpoint or token store.
// A future reviewed integration must replace this explicitly; draft choices cannot turn it on.
export const PUSH_SERVICE = Object.freeze({configured: false, reason: 'provider_not_configured'});

export function readPrivacy(storage) {
  try {
    const saved = JSON.parse(storage.getItem(KEY));
    return Object.fromEntries(OPTIONS.map(key => [key, saved?.[key] === true]));
  } catch {
    return {...DEFAULTS};
  }
}
export function writePrivacy(storage, key, value) {
  if (!OPTIONS.includes(key) || typeof value !== 'boolean') return false;
  try {
    const preferences = {...readPrivacy(storage), [key]: value};
    storage.setItem(KEY, JSON.stringify(preferences));
    return readPrivacy(storage)[key] === value;
  } catch {
    return false;
  }
}
export function forgetRecent(storage) {
  try { storage.removeItem(RECENT_KEY); } catch {}
}

// A real registration will need all these conditions from the future native adapter and
// authenticated server, never from untrusted notification data or the local-only account.
export function mayRegisterPush(context) {
  if (!context || Object.getPrototypeOf(context) !== Object.prototype) return false;
  const {providerConfigured, native, systemPermission, verifiedAccountBinding,
         confirmedActiveService, categories} = context;
  return providerConfigured === true && native === true &&
    systemPermission === 'granted' && verifiedAccountBinding === true &&
    confirmedActiveService === true && Array.isArray(categories) &&
    categories.length > 0 && categories.length <= 2 &&
    new Set(categories).size === categories.length &&
    categories.every(category => category === 'invitation' || category === 'turn');
}

// Future notification actions may only lead to an authenticated, fixed PlayBed destination.
// A push message is not a credential and cannot be used to enter a particular room.
export function notificationDestination(payload) {
  if (!payload || Object.getPrototypeOf(payload) !== Object.prototype ||
      Object.keys(payload).length !== 3 ||
      !Object.keys(payload).every(k => ['v','kind','eventId'].includes(k)) ||
      payload.v !== 1 || !['invitation','turn'].includes(payload.kind) ||
      typeof payload.eventId !== 'string' || !/^[A-Za-z0-9_-]{22,64}$/.test(payload.eventId)) return null;
  return 'https://playbed.fr/salles';
}
