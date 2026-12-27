import { NextRequest, NextResponse } from "next/server";
import * as client from "openid-client";
import { env, getLoginState, getSession, oidcConfig } from "@/lib/auth";

export async function GET(request: NextRequest) {
  const login = await getLoginState();
  const home = new URL("/", env("APP_URL"));

  try {
    const tokens = await client.authorizationCodeGrant(
      await oidcConfig(),
      new URL(`/auth/callback${request.nextUrl.search}`, env("APP_URL")),
      {
        pkceCodeVerifier: login.codeVerifier,
        expectedState: login.state,
        expectedNonce: login.nonce,
        idTokenExpected: true,
      },
    );
    const session = await getSession();
    session.accessToken = tokens.access_token;
    session.refreshToken = tokens.refresh_token;
    session.idToken = tokens.id_token;
    await session.save();
  } catch (error) {
    console.error("Login failed:", error instanceof Error ? error.message : error);
    home.searchParams.set("error", "login");
  }

  login.destroy();
  return NextResponse.redirect(home);
}
