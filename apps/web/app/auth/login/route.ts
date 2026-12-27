import { NextResponse } from "next/server";
import * as client from "openid-client";
import { env, getLoginState, oidcConfig } from "@/lib/auth";

export async function GET() {
  const login = await getLoginState();
  login.codeVerifier = client.randomPKCECodeVerifier(); // PKCE: a stolen code is useless without it
  login.state = client.randomState(); // ties the callback to this browser
  login.nonce = client.randomNonce(); // ties the ID token to this login
  await login.save();

  const url = client.buildAuthorizationUrl(await oidcConfig(), {
    redirect_uri: `${env("APP_URL")}/auth/callback`,
    scope: "openid profile email",
    code_challenge: await client.calculatePKCECodeChallenge(login.codeVerifier),
    code_challenge_method: "S256",
    state: login.state,
    nonce: login.nonce,
  });
  return NextResponse.redirect(url);
}
