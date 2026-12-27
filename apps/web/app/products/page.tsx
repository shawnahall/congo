import Link from "next/link";
import { Suspense } from "react";
import { getProducts } from "@/lib/api";
import { formatPrice } from "@/lib/money";

const PAGE_SIZE = 12;
type Props = { searchParams: Promise<{ page?: string }> };

async function ProductGrid({ searchParams }: Props) {
  const requested = Number((await searchParams).page);
  const page = Number.isInteger(requested) && requested > 0 ? Math.min(requested, 10_000) : 1;
  // One extra item tells us whether there is a next page
  const rows = await getProducts(PAGE_SIZE + 1, (page - 1) * PAGE_SIZE);

  return (
    <>
      {rows.length === 0 && <p>No products found.</p>}
      <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {rows.slice(0, PAGE_SIZE).map((product) => (
          <li key={product.id} className="rounded border p-4">
            <Link href={`/products/${product.id}`} className="font-medium underline">
              {product.name}
            </Link>
            <p>{formatPrice(product.price_cents)}</p>
            {product.stock <= 0 && <p>Out of stock</p>}
          </li>
        ))}
      </ul>
      <nav className="flex gap-4">
        {page > 1 && <Link href={`/products?page=${page - 1}`}>Previous</Link>}
        {rows.length > PAGE_SIZE && <Link href={`/products?page=${page + 1}`}>Next</Link>}
      </nav>
    </>
  );
}

export default function ProductsPage({ searchParams }: Props) {
  return (
    <main className="space-y-4 p-8">
      <h1 className="text-2xl font-bold">Products</h1>
      <Suspense fallback={<p>Loading…</p>}>
        <ProductGrid searchParams={searchParams} />
      </Suspense>
    </main>
  );
}
