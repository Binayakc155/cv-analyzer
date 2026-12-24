type SupabaseSession = {
  access_token: string;
  refresh_token: string;
  expires_in?: number;
};

export type SupabaseOAuthSession = SupabaseSession & { user?: { id?: string; email?: string; identities?: Array<{ provider?: string }> } };

type SupabaseOtpType = "email" | "recovery";

export class SupabaseProviderError extends Error {
  constructor(public readonly category: "configuration" | "network" | "invalid_credentials" | "invalid_session" | "invalid_request" | "rate_limited" | "provider_unavailable" | "invalid_response") {
    super(category);
    this.name = "SupabaseProviderError";
  }
}

export function isSupabaseAuthMode() {
  return (process.env.AUTH_PROVIDER_MODE || "local").trim().toLowerCase() === "supabase";
}

function providerConfig() {
  const url = (process.env.SUPABASE_URL || "").replace(/\/$/, "");
  const key = process.env.SUPABASE_PUBLISHABLE_KEY || "";
  if (!url.startsWith("https://") || !key) throw new SupabaseProviderError("configuration");
  return { url, key };
}

async function requestProvider(path: string, body?: Record<string, unknown>, accessToken?: string, method = "POST") {
  const { url, key } = providerConfig();
  let response: Response;
  try {
    response = await fetch(`${url}${path}`, {
      method,
      headers: {
        Accept: "application/json",
        "Content-Type": "application/json",
        apikey: key,
        ...(accessToken ? { Authorization: `Bearer ${accessToken}` } : {}),
      },
      ...(body ? { body: JSON.stringify(body) } : {}),
      cache: "no-store",
    });
  } catch {
    throw new SupabaseProviderError("network");
  }

  if (!response.ok) {
    // Supabase may answer an expired or unusable bearer token with 403.
    // Treat failures on bearer-token requests as session failures so the
    // recovery UI does not mislabel them as a provider outage.
    if (response.status === 400) throw new SupabaseProviderError(accessToken ? "invalid_request" : "invalid_credentials");
    if (response.status === 401 || response.status === 403) throw new SupabaseProviderError(accessToken ? "invalid_session" : "invalid_credentials");
    if (response.status === 429) throw new SupabaseProviderError("rate_limited");
    throw new SupabaseProviderError("provider_unavailable");
  }
  if (response.status === 204) return null;
  try {
    return await response.json() as unknown;
  } catch {
    throw new SupabaseProviderError("invalid_response");
  }
}

function requireSession(value: SupabaseSession | null): SupabaseSession {
  if (!value || typeof value.access_token !== "string" || typeof value.refresh_token !== "string") {
    throw new SupabaseProviderError("invalid_response");
  }
  return value;
}

export function supabaseErrorDetail(error: unknown, fallback: string) {
  if (!(error instanceof SupabaseProviderError)) return fallback;
  switch (error.category) {
    case "configuration": return "Supabase authentication is not configured on the server.";
    case "invalid_credentials": return "Invalid email or password.";
    case "invalid_session": return "This recovery session is missing or expired.";
    case "invalid_request": return "Supabase rejected the password update. Check the password requirements and try again.";
    case "rate_limited": return "Too many authentication attempts. Try again shortly.";
    case "network":
    case "provider_unavailable": return "Supabase authentication is temporarily unavailable.";
    case "invalid_response": return "Supabase returned an invalid authentication response.";
  }
}

export async function supabasePasswordSignIn(email: string, password: string) {
  return requireSession(await requestProvider("/auth/v1/token?grant_type=password", { email, password }) as SupabaseSession);
}

export async function supabasePasswordSignUp(email: string, password: string, redirectTo: string) {
  const result = await requestProvider("/auth/v1/signup", { email, password, options: { email_redirect_to: redirectTo } }) as SupabaseSession | { access_token?: string; refresh_token?: string };
  if (!result || typeof result !== "object") throw new SupabaseProviderError("invalid_response");
  if (typeof result.access_token === "string" && typeof result.refresh_token === "string") return requireSession(result as SupabaseSession);
  return null;
}

export async function supabaseRefreshSession(refreshToken: string) {
  return requireSession(await requestProvider("/auth/v1/token?grant_type=refresh_token", { refresh_token: refreshToken }) as SupabaseSession);
}

export async function supabaseSignOut(accessToken: string) {
  await requestProvider("/auth/v1/logout", {}, accessToken);
}

export async function supabaseRequestPasswordReset(email: string, redirectTo: string) {
  await requestProvider("/auth/v1/recover", { email, redirect_to: redirectTo });
}

export async function supabaseResendConfirmation(email: string, redirectTo: string) {
  await requestProvider("/auth/v1/resend", { type: "signup", email, redirect_to: redirectTo });
}

export async function supabaseVerifyOtp(tokenHash: string, type: SupabaseOtpType) {
  return requireSession(await requestProvider("/auth/v1/verify", { token_hash: tokenHash, type }) as SupabaseSession);
}

export async function supabaseExchangeRecoverySession(accessToken: string, refreshToken: string) {
  await requestProvider("/auth/v1/user", undefined, accessToken, "GET");
  return { access_token: accessToken, refresh_token: refreshToken };
}

export type SupabaseUser = { id: string; email?: string; email_confirmed_at?: string | null };

export async function supabaseGetUser(accessToken: string) {
  const user = await requestProvider("/auth/v1/user", undefined, accessToken, "GET") as SupabaseUser;
  if (!user || typeof user.id !== "string") throw new SupabaseProviderError("invalid_response");
  return user;
}

export async function supabaseUpdatePassword(accessToken: string, password: string, currentPassword?: string) {
  await requestProvider("/auth/v1/user", { password, ...(currentPassword ? { current_password: currentPassword } : {}) }, accessToken, "PUT");
}

export function supabaseEmailRedirect(path: "/auth/confirm" | "/reset-password" | "/verify-email") {
  const configured = (process.env.SUPABASE_AUTH_SITE_URL || process.env.NEXT_PUBLIC_SITE_URL || "http://127.0.0.1:13000").replace(/\/$/, "");
  return `${configured}${path}`;
}

export function googleOAuthEnabled() {
  return isSupabaseAuthMode() && process.env.GOOGLE_OAUTH_ENABLED === "true";
}

export function supabaseGoogleAuthorizeUrl(redirectTo: string, state: string, codeChallenge: string) {
  const { url, key } = providerConfig();
  const authorize = new URL(`${url}/auth/v1/authorize`);
  authorize.searchParams.set("provider", "google");
  authorize.searchParams.set("redirect_to", redirectTo);
  authorize.searchParams.set("state", state);
  authorize.searchParams.set("code_challenge", codeChallenge);
  authorize.searchParams.set("code_challenge_method", "S256");
  authorize.searchParams.set("apikey", key);
  return authorize.toString();
}

export async function supabaseExchangeOAuthCode(code: string, verifier: string) {
  return requireSession(await requestProvider("/auth/v1/token?grant_type=pkce", { auth_code: code, code_verifier: verifier }) as SupabaseSession);
}
