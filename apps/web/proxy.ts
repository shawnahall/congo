import { getIronSession, nextProxyCookies } from "iron-session";
import { NextResponse, type NextRequest } from "next/server";
import * as client from "openid-client";
import { appSessionOptions, oidcConfig, storeTokens, type Session } from "@/lib/auth";

export async function proxy(request: NextRequest) {
  const response = NextResponse.next();
  const session = await getIronSession<Session>(
    nextProxyCookies(request, response), // lets this same render see the new cookie
    appSessionOptions(),
  );

  const { refreshToken, expiresAt = 0 } = session;
  if (!refreshToken || expiresAt - Date.now() > 30_000) return response;

  try {
    const tokens = await client.refreshTokenGrant(await oidcConfig(), refreshToken);
    storeTokens(session, tokens);
    await session.save();
    console.log("Token refreshed");
  } catch (error) {
    if (error instanceof client.ResponseBodyError && error.error === "invalid_grant") {
      session.destroy(); // Keycloak ended the login
    } else {
      console.error("Refresh failed:", error instanceof Error ? error.message : error);
    }
  }
  return response;
}

export const config = {
  matcher: ["/((?!auth|_next/static|_next/image|favicon.ico).*)"],
};
