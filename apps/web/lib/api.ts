import "server-only";
import { env } from "@/lib/auth";
import type { components } from "./api-types";

export type Product = components["schemas"]["ProductOut"];

const UUID = /^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i;

function apiGet(path: string) {
  return fetch(`${env("API_URL")}${path}`, { cache: "no-store" });
}

export async function getProducts(limit: number, offset: number): Promise<Product[]> {
  const response = await apiGet(`/products?limit=${limit}&offset=${offset}`);
  if (!response.ok) throw new Error(`Product list failed: ${response.status}`);
  return response.json();
}

export async function getProduct(id: string): Promise<Product | null> {
  if (!UUID.test(id)) return null; // never build an API path from unchecked input
  const response = await apiGet(`/products/${id}`);
  if (response.status === 404) return null;
  if (!response.ok) throw new Error(`Product failed: ${response.status}`);
  return response.json();
}
