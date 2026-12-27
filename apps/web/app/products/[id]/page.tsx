import Image from "next/image";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Suspense } from "react";
import { getProduct } from "@/lib/api";
import { formatPrice } from "@/lib/money";

type Props = { params: Promise<{ id: string }> };

async function Details({ params }: Props) {
  const product = await getProduct((await params).id);
  if (!product) notFound();

  return (
    <article className="space-y-3">
      {product.image_url && (
        // unoptimized: load the URL as is, with no image host allowlist needed
        <Image src={product.image_url} alt={product.name} width={320} height={320} unoptimized />
      )}
      <h1 className="text-2xl font-bold">{product.name}</h1>
      <p>{formatPrice(product.price_cents)}</p>
      <p>{product.description}</p>
      <p>{product.stock > 0 ? `${product.stock} in stock` : "Out of stock"}</p>
    </article>
  );
}

export default function ProductPage({ params }: Props) {
  return (
    <main className="space-y-4 p-8">
      <Link href="/products" className="underline">Back to products</Link>
      <Suspense fallback={<p>Loading…</p>}>
        <Details params={params} />
      </Suspense>
    </main>
  );
}
