"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useEffect, useState } from "react";

import { useAdminGuard } from "@/components/studio";
import { ADMIN_WRITE } from "@/lib/admin";
import { formatPrice } from "@/lib/api/client";
import type { components } from "@/lib/api/schema";

type OrderRow = components["schemas"]["OrderRow"];
type OrderDetail = components["schemas"]["OrderDetail"];

const FILTERS = [
  ["all", "All"],
  ["attention", "Needs attention"],
  ["failed", "Failed"],
  ["delivered", "Delivered"],
  ["pending_payment", "Awaiting payment"],
  ["refunded", "Refunded"],
] as const;

const when = (iso: string) => new Date(iso).toLocaleString("en-IN", { dateStyle: "medium", timeStyle: "short" });
const words = (status: string) => status.replace(/_/g, " ");

export function OrdersList() {
  const email = useAdminGuard();
  const [filter, setFilter] = useState<string>("attention");
  const [q, setQ] = useState("");
  const [rows, setRows] = useState<OrderRow[] | null>(null);

  useEffect(() => {
    if (!email) return;
    let active = true;
    const params = new URLSearchParams({ status: filter });
    if (q.trim()) params.set("q", q.trim());
    const timer = setTimeout(() => {
      void fetch(`/api/admin/orders?${params}`, { cache: "no-store" })
        .then((r) => (r.ok ? r.json() : []))
        .then((data: OrderRow[]) => active && setRows(data));
    }, 200);
    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [email, filter, q]);

  if (!email) return <p className="text-slate">Checking your sign-in</p>;
  return (
    <div className="space-y-6">
      <div>
        <Link href="/admin" className="text-slate underline underline-offset-4">Rule Studio</Link>
        <h2 className="mt-3 font-display text-3xl font-bold">Orders</h2>
      </div>
      <div className="flex flex-wrap items-end gap-6">
        <div role="tablist" aria-label="Which orders" className="flex flex-wrap gap-1">
          {FILTERS.map(([value, label]) => (
            <button key={value} type="button" role="tab" aria-selected={filter === value} onClick={() => setFilter(value)}
              className={`rounded-sm px-3 py-1.5 text-[15px] ${filter === value ? "bg-surface text-ivory" : "text-slate hover:text-ink"}`}>
              {label}
            </button>
          ))}
        </div>
        <div className="min-w-64 flex-1">
          <label htmlFor="order-search" className="label">Order reference or email</label>
          <input id="order-search" className="field" placeholder="For example: 9FEACCB4 or name@example.com" value={q}
            onChange={(e) => setQ(e.target.value)} />
        </div>
      </div>
      {rows === null ? (
        <p className="text-slate">Loading orders</p>
      ) : rows.length === 0 ? (
        <p className="text-slate">{filter === "attention" && !q ? "Nothing needs attention." : "No orders match."}</p>
      ) : (
        <table className="w-full text-left text-[15px]">
          <caption className="sr-only">Orders, newest first</caption>
          <thead>
            <tr className="border-b border-rule text-slate">
              <th className="py-2 pr-4 font-medium">Reference</th>
              <th className="py-2 pr-4 font-medium">Placed</th>
              <th className="py-2 pr-4 font-medium">Report</th>
              <th className="py-2 pr-4 font-medium">Amount</th>
              <th className="py-2 font-medium">Status</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.id} className={`border-b border-rule/60 align-top ${r.attention ? "bg-kumkum/5" : ""}`}>
                <td className="py-2 pr-4 font-mono">
                  <Link href={`/admin/order?id=${r.id}`} className="underline decoration-rule underline-offset-4 hover:decoration-turmeric">{r.reference}</Link>
                </td>
                <td className="py-2 pr-4 text-slate">{when(r.created_at)}</td>
                <td className="py-2 pr-4">{r.product}</td>
                <td className="py-2 pr-4 text-slate">{formatPrice(r.amount, r.currency)}</td>
                <td className="py-2">
                  <span className="capitalize">{words(r.status)}</span>
                  {r.attention && <span className="block text-sm text-kumkum">{r.attention}</span>}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}

function Facts({ rows }: { rows: [string, React.ReactNode][] }) {
  return (
    <dl className="grid grid-cols-[minmax(8rem,auto)_1fr] gap-x-6 gap-y-1.5 text-[15px]">
      {rows.map(([k, v]) => (
        <div key={k} className="contents">
          <dt className="text-slate">{k}</dt>
          <dd>{v}</dd>
        </div>
      ))}
    </dl>
  );
}

export function OrderPage() {
  const email = useAdminGuard();
  const id = useSearchParams().get("id") ?? "";
  const [order, setOrder] = useState<OrderDetail | null | "missing">(null);
  const [reloads, setReloads] = useState(0);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!email) return;
    let active = true;
    void fetch(`/api/admin/orders/${encodeURIComponent(id)}`, { cache: "no-store" }).then(async (r) => {
      if (active) setOrder(r.ok ? ((await r.json()) as OrderDetail) : "missing");
    });
    return () => {
      active = false;
    };
  }, [email, id, reloads]);

  async function act(path: "retry" | "resend", done: string) {
    setBusy(true);
    setError("");
    const response = await fetch(`/api/admin/orders/${id}/${path}`, { method: "POST", headers: ADMIN_WRITE });
    setBusy(false);
    if (response.ok) {
      setNotice(done);
      setReloads((n) => n + 1);
    } else {
      const data = (await response.json().catch(() => ({}))) as { detail?: string };
      setError(data.detail ?? "That did not work. Reload the page and try again.");
    }
  }

  async function download() {
    const response = await fetch(`/api/admin/orders/${id}/report`);
    if (!response.ok) return setError("This order has no report yet.");
    const url = URL.createObjectURL(await response.blob());
    const a = document.createElement("a");
    a.href = url;
    a.download = /filename="([^"]+)"/.exec(response.headers.get("Content-Disposition") ?? "")?.[1] ?? "report.pdf";
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 10_000);
  }

  if (!email) return <p className="text-slate">Checking your sign-in</p>;
  if (order === null) return <p className="text-slate">Loading the order</p>;
  if (order === "missing") return <p>This order does not exist. <Link href="/admin/orders" className="underline">All orders</Link></p>;
  const o = order.order;
  const button = "rounded-sm px-5 py-2.5 font-semibold disabled:opacity-60";
  return (
    <article className="max-w-4xl space-y-8">
      <div>
        <Link href="/admin/orders" className="text-slate underline underline-offset-4">All orders</Link>
        <h2 className="mt-3 font-display text-3xl font-bold">Order {o.reference}</h2>
        <p className="mt-1 text-slate">
          {o.product}, {formatPrice(o.amount, o.currency)}, placed {when(o.created_at)}. Status: <span className="font-semibold capitalize text-ink">{words(o.status)}</span>.
        </p>
        {o.attention && <p role="alert" className="mt-3 border-l-[3px] border-kumkum pl-4 text-kumkum">{o.attention}</p>}
      </div>

      {notice && <p role="status" className="font-semibold">{notice}</p>}
      {error && <p role="alert" className="text-kumkum">{error}</p>}
      <div className="flex flex-wrap gap-3">
        {order.can_retry && (
          <button type="button" disabled={busy} className={`${button} bg-surface text-ivory hover:bg-turmeric-deep`}
            onClick={() => act("retry", "Queued: the report will be made again and emailed.")}>Retry the report</button>
        )}
        {order.can_resend && (
          <button type="button" disabled={busy} className={`${button} border border-ink/40 text-ink hover:border-ink`}
            onClick={() => act("resend", "Queued: the report will be emailed again.")}>Resend the email</button>
        )}
        {order.report && (
          <button type="button" className={`${button} border border-ink/40 text-ink hover:border-ink`} onClick={download}>Download the PDF</button>
        )}
      </div>

      <section className="space-y-3">
        <h3 className="text-lg font-semibold">Customer</h3>
        <Facts rows={[["Email", order.email], ["Chart style", order.chart_style]]} />
        {order.people.map((p) => (
          <div key={p.role} className="border-t border-rule pt-3">
            <Facts rows={[[p.role, p.name], ["Born", p.birth + (p.time_unknown ? " (time not known: noon used)" : p.time_unsure ? " (time not certain)" : "")], ["Place", p.place]]} />
          </div>
        ))}
      </section>

      <section className="space-y-2">
        <h3 className="text-lg font-semibold">Payment</h3>
        {order.payments.length === 0 ? <p className="text-slate">No payment started.</p> : order.payments.map((p) => (
          <Facts key={String(p.gateway_order_id)} rows={[
            ["Status", String(p.status)], ["Gateway", String(p.gateway)],
            ["Gateway order", String(p.gateway_order_id)], ["Payment id", String(p.gateway_payment_id ?? "none")],
            ["Updated", when(String(p.at))],
          ]} />
        ))}
      </section>

      <section className="space-y-2">
        <h3 className="text-lg font-semibold">Report and emails</h3>
        {order.report ? (
          <Facts rows={[["Made", when(String(order.report.created_at))], ["Size", `${Math.round(Number(order.report.size) / 1024)} KB`],
            ["Rules", String(order.report.rule_set_version ?? "none (Kundli)")]]} />
        ) : <p className="text-slate">No report yet.</p>}
        {order.deliveries.map((d, i) => (
          <p key={i} className={d.status === "sent" ? "" : "text-kumkum"}>
            Email {String(d.status)} {when(String(d.at))} via {String(d.backend)}{d.error ? `: ${String(d.error)}` : ""}
          </p>
        ))}
      </section>

      {order.jobs.length > 0 && (
        <section className="space-y-2">
          <h3 className="text-lg font-semibold">Background work</h3>
          <ul className="space-y-1 text-[15px]">
            {order.jobs.map((j, i) => (
              <li key={i}>
                {String(j.kind).replace(/_/g, " ")}: {String(j.status)}, {String(j.attempts)} attempt(s)
                {j.last_error ? <span className="block text-sm text-kumkum">{String(j.last_error)}</span> : null}
              </li>
            ))}
          </ul>
        </section>
      )}

      <section className="space-y-2">
        <h3 className="text-lg font-semibold">History</h3>
        <ul className="space-y-1 text-[15px] text-slate">
          {order.history.map((h, i) => (
            <li key={i}>{when(String(h.at))}: {String(h.action).replace(/_/g, " ")} <span className="text-sm">({String(h.actor)})</span></li>
          ))}
        </ul>
      </section>
    </article>
  );
}
