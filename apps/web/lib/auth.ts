import "server-only";
import { getIronSession } from "iron-session";
import { cookies } from "next/headers";
import * as client from "openid-client";

export function env(name: string): string {
  const value = process.env[name];
  if (!value) throw new Error(`Missing environment variable ${name}`);
  return value;
}

let config: Promise<client.Configuration> | undefined;

export function oidcConfig() {
  if (!config) {
    const issuer = new URL(env("KEYCLOAK_ISSUER"));
    config = client
      .discovery(
        issuer,
        env("KEYCLOAK_CLIENT_ID"),
        env("KEYCLOAK_CLIENT_SECRET"),
        undefined,
        // Plain HTTP is only acceptable for local Keycloak
        issuer.hostname === "localhost"
          ? { execute: [client.allowInsecureRequests] }
          : undefined,
      )
      .catch((error) => {
        config = undefined; // retry next time if Keycloak was down
        throw error;
      });
  }
  return config;
}

export type Session = {
  accessToken?: string;
  refreshToken?: string;
  idToken?: string;
  expiresAt?: number; // ms since epoch
};

export function storeTokens(
  session: Session,
  tokens: client.TokenEndpointResponse & client.TokenEndpointResponseHelpers,
) {
  session.accessToken = tokens.access_token;
  session.refreshToken = tokens.refresh_token ?? session.refreshToken;
  session.idToken = tokens.id_token ?? session.idToken;
  session.expiresAt = Date.now() + (tokens.expiresIn() ?? 0) * 1000;
}

type LoginState = { codeVerifier?: string; state?: string; nonce?: string };

export function sessionOptions(cookieName: string, ttl: number) {
  return {
    cookieName,
    password: env("SESSION_SECRET"),
    ttl,
    chunk: true,
    cookieOptions: {
      httpOnly: true,
      sameSite: "lax" as const,
      secure: process.env.NODE_ENV === "production",
    },
  };
}

export const appSessionOptions = () => sessionOptions("congo_session", 60 * 60 * 8);

export async function getSession() {
  return getIronSession<Session>(await cookies(), appSessionOptions());
}

export async function getLoginState() {
  return getIronSession<LoginState>(await cookies(), sessionOptions("congo_login", 600));
}
