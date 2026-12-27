import { Suspense } from "react";
import { env, getSession } from "@/lib/auth";
import Link from "next/link"

async function Account() {
  const { accessToken } = await getSession();
  const signIn = <a href="/auth/login" className="underline">Sign in</a>;
  if (!accessToken) return signIn;

  const response = await fetch(`${env("API_URL")}/me`, {
    headers: { Authorization: `Bearer ${accessToken}` },
    cache: "no-store",
  });
  if (response.status === 401) return <p>Session expired. {signIn}</p>;
  if (!response.ok) return <p>Could not load your account ({response.status}).</p>;

  return (
    <>
      <pre>{JSON.stringify(await response.json(), null, 2)}</pre>
      <form action="/auth/logout" method="post">
        <button className="rounded border px-3 py-1">Sign out</button>
      </form>
    </>
  );
}

export default function Home() {
  return (
    <main className="space-y-4 p-8">
      <h1 className="text-2xl font-bold">Congo</h1>
      <Link href="/products" className="underline">Browse products</Link>
      <Suspense fallback={<p>Loading…</p>}>
        <Account />
      </Suspense>
    </main>
  );
}
