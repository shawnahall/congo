import { NextResponse } from "next/server";
import * as client from "openid-client";
import { env, getSession, oidcConfig } from "@/lib/auth";

// POST, so another site can't log you out with a simple link or image
export async function POST() {
  const session = await getSession();
  const idToken = session.idToken;
  session.destroy();

  const url = client.buildEndSessionUrl(await oidcConfig(), {
    post_logout_redirect_uri: `${env("APP_URL")}/`,
    ...(idToken ? { id_token_hint: idToken } : {}),
  });
  return NextResponse.redirect(url, 303); // 303 turns the POST into a GET
}
