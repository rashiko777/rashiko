import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";

import { Breadcrumbs } from "@/components/breadcrumbs";
import { OrderForm } from "@/components/order-form";
import { formatPrice } from "@/lib/api/client";
import { getProducts } from "@/lib/server-api";

export const metadata: Metadata = { title: "Order your report" };

async function Form({ searchParams }: { searchParams: Promise<{ product?: string }> }) {
  const wanted = (await searchParams).product ?? "janma-kundli";
  const products = await getProducts();
  const product = products.find((p) => p.id === wanted && p.orderable);
  if (!product) {
    return (
      <>
        <h1 className="font-display text-4xl font-extrabold tracking-tight">This report is not available yet</h1>
        <p className="mt-4 max-w-xl text-lg leading-relaxed text-slate">
          {products.find((p) => p.id === wanted)?.coming_note ?? "Ordering is unavailable at the moment."}{" "}
          <Link href="/order?product=janma-kundli" className="text-ink underline underline-offset-4">Order the Detailed Horoscope</Link> instead.
        </p>
      </>
    );
  }
  return (
    <>
      <Breadcrumbs className="mb-5" trail={[{ label: "Reports", href: "/#reports" }, { label: product.name }]} />
      <h1 className="font-display text-4xl font-extrabold tracking-tight">Order your {product.name}</h1>
      {!product.available && (
        <p className="mt-3 font-semibold text-turmeric-deep">Not on sale yet: orderable here for testing only.</p>
      )}
      {product.beta_note && <p className="mt-3 max-w-xl text-turmeric-deep">{product.beta_note}</p>}
      <p className="mt-4 mb-10 max-w-xl text-lg leading-relaxed text-slate">
        The chart depends on the exact time and place of birth, so please check them carefully
        before you continue.
      </p>
      <OrderForm productId={product.id} price={formatPrice(product.amount, product.currency)} free={product.amount === 0} people={product.people} />
    </>
  );
}

export default function OrderPage({ searchParams }: { searchParams: Promise<{ product?: string }> }) {
  return (
    <div className="mx-auto w-full max-w-6xl px-6 pt-8 pb-10">
      <Suspense fallback={<p className="text-slate">Loading the order form</p>}>
        <Form searchParams={searchParams} />
      </Suspense>
    </div>
  );
}
