import { ArrowRight, Check, FileText } from "lucide-react";
import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Suspense } from "react";

import { Breadcrumbs } from "@/components/breadcrumbs";
import { Button } from "@/components/ui/button";
import { formatPrice } from "@/lib/api/client";
import { getProducts, type Product } from "@/lib/server-api";
import { cn } from "@/lib/utils";

/** Every report's page, /reports/<id>: the product ids (products.yaml), for static params and the
 * sitemap. The text for each page comes from the API. */
export const REPORT_IDS = [
  "janma-kundli",
  "brihat-kundli",
  "comprehensive-horoscope",
  "career-report",
  "marriage-report",
  "wealth-report",
  "dasha-report",
  "divisional-charts-report",
  "kundli-milan",
] as const;

const GROUPS: { id: string; title: string; lead: string }[] = [
  {
    id: "main",
    title: "Complete horoscopes",
    lead: "Your whole chart in one report, from the Detailed Horoscope to the Comprehensive Vedic Horoscope with its remedies.",
  },
  {
    id: "focused",
    title: "Reports on one part of life",
    lead: "Only the houses, planets, divisional charts and periods that speak to one question.",
  },
];

const ROOT = { label: "Reports", href: "/reports" };

/** On sale, offered free for now, or coming. */
function state(p: Product): "free" | "sale" | "soon" {
  if (!p.available && !p.orderable) return "soon";
  return p.amount === 0 ? "free" : "sale";
}

/** The usual price struck through, the offer price, and "Free for now" while the site is free. */
export function PriceTag({ product, className }: { product: Product; className?: string }) {
  const s = state(product);
  const offer = formatPrice(product.offer_amount, product.currency);
  return (
    <p className={cn("flex flex-wrap items-baseline gap-x-2.5 gap-y-1", className)}>
      {product.list_amount != null && (
        <s className="text-[15px] text-muted-foreground" aria-label={`Usually ${formatPrice(product.list_amount, product.currency)}`}>
          {formatPrice(product.list_amount, product.currency)}
        </s>
      )}
      <span className="font-display text-[1.6rem] leading-none font-bold">{offer}</span>
      {s === "free" && <span className="rounded-full bg-primary/12 px-2.5 py-0.5 text-[13px] font-semibold text-primary-text">Free for now</span>}
      {s === "soon" && <span className="rounded-full bg-muted px-2.5 py-0.5 text-[13px] font-semibold text-muted-foreground">Coming soon</span>}
    </p>
  );
}

function OrderButton({ product, className }: { product: Product; className?: string }) {
  if (!product.orderable) return null;
  const label = product.amount === 0 ? `Get my ${product.name} free` : `Order my ${product.name}`;
  return (
    <Button asChild size="lg" className={className}>
      <Link href={`/order?product=${product.id}` as "/order"}>
        {label} <ArrowRight aria-hidden />
      </Link>
    </Button>
  );
}

function ReportCard({ product }: { product: Product }) {
  return (
    <li className="flex flex-col rounded-2xl border border-border bg-card p-6 text-card-foreground">
      <h3 className="font-display text-[1.45rem] leading-tight font-bold">
        <Link href={`/reports/${product.id}` as "/reports"} className="hover:text-primary-text">
          {product.name}
        </Link>
      </h3>
      {product.pages && <p className="mt-1 text-[14px] text-muted-foreground">{product.pages}</p>}
      <PriceTag product={product} className="mt-4" />
      <ul className="mt-5 flex-1 space-y-2 text-[15px] leading-snug text-muted-foreground">
        {product.highlights.map((line) => (
          <li key={line} className="flex gap-2.5">
            <Check aria-hidden className="mt-0.5 size-4 shrink-0 text-primary-text" />
            <span>{line}</span>
          </li>
        ))}
      </ul>
      <Link href={`/reports/${product.id}` as "/reports"} className="mt-6 text-[15px] font-semibold text-primary-text underline-offset-4 hover:underline">
        What is in it
      </Link>
    </li>
  );
}

async function Overview() {
  const products = await getProducts();
  const free = products.some((p) => p.orderable && p.amount === 0);
  return (
    <>
      {free && (
        <p className="max-w-3xl rounded-xl border border-border bg-card px-5 py-4 text-[16px] leading-relaxed">
          Every report that is ready is <strong>free for now</strong> while we check them. The prices show what each will cost
          later; you pay nothing today.
        </p>
      )}
      {GROUPS.map((g) => {
        const items = products.filter((p) => p.group === g.id);
        if (!items.length) return null;
        return (
          <section key={g.id} aria-labelledby={`group-${g.id}`}>
            <h2 id={`group-${g.id}`} className="font-display text-[1.9rem] leading-tight font-bold">{g.title}</h2>
            <p className="mt-2 max-w-2xl text-[16px] text-slate">{g.lead}</p>
            <ul className="mt-7 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
              {items.map((p) => <ReportCard key={p.id} product={p} />)}
            </ul>
          </section>
        );
      })}
    </>
  );
}

export function ReportsOverview() {
  return (
    <div className="mx-auto grid w-full max-w-7xl gap-14 px-5 pt-8 pb-16 sm:px-8">
      <header>
        <Breadcrumbs className="mb-4" trail={[{ label: "Reports" }]} />
        <h1 className="font-display text-4xl font-bold tracking-tight sm:text-5xl">Astrology reports</h1>
        <p className="mt-4 max-w-2xl text-lg leading-relaxed text-slate">
          Reports calculated from your exact birth time and place and written in plain words, as a PDF to download and keep.
        </p>
      </header>
      <Suspense fallback={<p className="text-slate">Loading the reports</p>}>
        <Overview />
      </Suspense>
    </div>
  );
}

async function ReportBody({ id }: { id: Promise<string> }) {
  const wanted = await id;
  const product = (await getProducts()).find((p) => p.id === wanted);
  if (!product) notFound();
  return (
    <>
      <Breadcrumbs className="mb-4" trail={[ROOT, { label: product.name }]} />
      <div className="grid gap-10 lg:grid-cols-[minmax(0,1.3fr)_minmax(0,1fr)]">
        <div>
          <h1 className="font-display text-4xl font-bold tracking-tight sm:text-5xl">{product.name}</h1>
          <p className="mt-5 max-w-2xl text-lg leading-relaxed text-slate">{product.description}</p>
          <h2 className="mt-10 font-display text-[1.6rem] font-bold">What is in it</h2>
          <ul className="mt-4 space-y-3 text-[16px] leading-snug">
            {product.highlights.map((line) => (
              <li key={line} className="flex gap-3">
                <Check aria-hidden className="mt-0.5 size-5 shrink-0 text-primary-text" />
                <span>{line}</span>
              </li>
            ))}
          </ul>
        </div>
        <aside className="h-fit rounded-2xl border border-border bg-card p-6 text-card-foreground lg:sticky lg:top-24">
          <p className="flex items-center gap-2 text-[15px] text-muted-foreground">
            <FileText aria-hidden className="size-4" /> {product.pages ?? "PDF report"}, as a PDF to download
          </p>
          <PriceTag product={product} className="mt-4" />
          {product.amount === 0 && product.orderable && (
            <p className="mt-3 text-[14px] text-muted-foreground">Free while we check the reports; the price shows what it will cost later.</p>
          )}
          {product.beta_note && <p className="mt-3 text-[14px] text-turmeric-deep">{product.beta_note}</p>}
          {!product.orderable && product.coming_note && <p className="mt-3 text-[15px]">{product.coming_note}</p>}
          <OrderButton product={product} className="mt-6 w-full" />
          {!product.orderable && (
            <Button asChild variant="outline" size="lg" className="mt-6 w-full">
              <Link href="/preview">Make your free Kundali meanwhile</Link>
            </Button>
          )}
        </aside>
      </div>
      <p className="mt-12">
        <Link href="/reports" className="text-[15px] font-semibold text-primary-text underline-offset-4 hover:underline">
          See all the reports
        </Link>
      </p>
    </>
  );
}

export function ReportPage({ id }: { id: Promise<string> }) {
  return (
    <div className="mx-auto w-full max-w-6xl px-5 pt-8 pb-16 sm:px-8">
      <Suspense fallback={<p className="text-slate">Loading the report</p>}>
        <ReportBody id={id} />
      </Suspense>
    </div>
  );
}

export async function reportMetadata(id: string): Promise<Metadata> {
  const product = (await getProducts()).find((p) => p.id === id);
  if (!product) notFound();
  return {
    title: `${product.name}: Vedic astrology report`,
    description: product.description,
    alternates: { canonical: `/reports/${id}` },
  };
}
