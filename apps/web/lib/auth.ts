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

type Session = { accessToken?: string; refreshToken?: string; idToken?: string };
type LoginState = { codeVerifier?: string; state?: string; nonce?: string };

async function cookieSession<T extends object>(name: string, ttl: number) {
  return getIronSession<T>(await cookies(), {
    cookieName: name,
    password: env("SESSION_SECRET"),
    ttl,
    chunk: true,
    cookieOptions: {
      httpOnly: true,
      sameSite: "lax",
      secure: process.env.NODE_ENV === "production",
    },
  });
}

export const getSession = () => cookieSession<Session>("congo_session", 60 * 60 * 8);
export const getLoginState = () => cookieSession<LoginState>("congo_login", 600);
