export const ACCESS_COOKIE = "cv_access_token";
export const REFRESH_COOKIE = "cv_refresh_token";
export const CSRF_COOKIE = "cv_csrf_token";
export const REGISTRATION_PROOF_COOKIE = "cv_registration_proof";

export const ACCESS_MAX_AGE = 15 * 60;
export const REFRESH_MAX_AGE = 7 * 24 * 60 * 60;
export const REGISTRATION_PROOF_MAX_AGE = 30 * 60;

export type AuthRole = "candidate" | "employer" | "administrator";
