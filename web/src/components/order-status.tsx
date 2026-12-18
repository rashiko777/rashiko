"use client";

import Link from "next/link";
import { useEffect, useMemo, useState, useSyncExternalStore } from "react";

import { analyticsHeaders } from "@/lib/analytics";
import { api, formatPrice, isApiError, type OrderView } from "@/lib/api/client";
import { parseStatusFragment } from "@/lib/order-link";
import { payWithRazorpay } from "@/lib/razorpay";

type Link_ = { orderId: string; token: string };

const IN_PROGRESS = new Set(["paid", "generating"]);

function reference(orderId: string) {
  return orderId.slice(0, 8).toUpperCase();
}

function subscribe(onChange: () => void) {
  window.addEventListener("hashchange", onChange);
  return () => window.removeEventListener("hashchange", onChange);
}

async function fetchOrder(current: Link_): Promise<OrderView | "not_found" | null> {
  const { data, response } = await api.GET("/api/orders/{order_id}", {
    params: { path: { order_id: current.orderId }, header: { "x-order-token": current.token } },
  });
  if (data) return data;
  return response.status === 404 ? "not_found" : null;
}

export function OrderStatus() {
  // The fragment is read on the client only (undefined while rendering on the server).
  const hash = useSyncExternalStore(subscribe, () => window.location.hash, () => undefined);
  const link = useMemo(() => (hash === undefined ? undefined : parseStatusFragment(hash)), [hash]);
  const [order, setOrder] = useState<OrderView | null>(null);
  const [notFound, setNotFound] = useState(false);
  const [version, setVersion] = useState(0);
  const [downloading, setDownloading] = useState(false);
  const [downloadError, setDownloadError] = useState("");
  const [paying, setPaying] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [deleted, setDeleted] = useState(false);
  const [message, setMessage] = useState("");

  useEffect(() => {
    if (!link) return;
    let active = true;
    void fetchOrder(link).then((result) => {
      if (!active) return;
      if (result === "not_found") setNotFound(true);
      else if (result) setOrder(result);
    });
    return () => {
      active = false;
    };
  }, [link, version]);

  // While the report is being prepared, check again every few seconds.
  useEffect(() => {
    if (!order || !IN_PROGRESS.has(order.status)) return;
    const timer = setInterval(() => setVersion((v) => v + 1), 3000);
    return () => clearInterval(timer);
  }, [order]);

  const refresh = () => setVersion((v) => v + 1);

  async function pay() {
    if (!link || !order) return;
    setPaying(true);
    setMessage("");
    const headers = { "x-order-token": link.token };
    const path = { order_id: link.orderId };
    try {
      const { data: checkout, error } = await api.POST("/api/orders/{order_id}/payment", {
        params: { path, header: headers },
      });
      if (!checkout) {
        setMessage(isApiError(error) ? error.error.message : "Payment could not be started. Please try again.");
        return;
      }
      if (checkout.gateway === "fake") {
        // Local development only: the server simulates a signed Razorpay checkout.
        await fetch(`/api/dev/fake-checkout/${link.orderId}`, { method: "POST", headers: { "X-Order-Token": link.token } });
      } else {
        const result = await payWithRazorpay({
          key: checkout.public_key,
          amount: checkout.amount,
          currency: checkout.currency,
          order_id: checkout.gateway_order_id,
          name: "Rashiko",
          description: order?.product_name ?? "Report",
          theme: { color: "#1f1e23" },
        });
        if (!result) {
          setMessage("Payment was not completed. You can try again whenever you are ready.");
          return;
        }
        const confirmed = await api.POST("/api/orders/{order_id}/payment/confirm", {
          params: { path, header: headers },
          body: {
            gateway_order_id: result.razorpay_order_id,
            payment_id: result.razorpay_payment_id,
            signature: result.razorpay_signature,
          },
        });
        if (confirmed.error) {
          // The payment provider will still notify us directly; the page catches up.
          setMessage("We are confirming your payment with the bank. This page will update.");
        }
      }
      refresh();
    } catch {
      setMessage("Payment could not be started. Check your connection and try again.");
    } finally {
      setPaying(false);
    }
  }

  async function download() {
    if (!link) return;
    setDownloading(true);
    setDownloadError("");
    try {
      const response = await fetch(`/api/orders/${link.orderId}/report`, {
        headers: { "X-Order-Token": link.token, ...analyticsHeaders() },
      });
      if (!response.ok) throw new Error(String(response.status));
      const url = URL.createObjectURL(await response.blob());
      const a = document.createElement("a");
      a.href = url;
      a.download = /filename="([^"]+)"/.exec(response.headers.get("Content-Disposition") ?? "")?.[1] ?? "rashiko-report.pdf";
      a.click();
      setTimeout(() => URL.revokeObjectURL(url), 10_000);
    } catch {
      setDownloadError(order?.amount === 0
        ? "The report could not be downloaded. Please try again in a minute."
        : "The report could not be downloaded. Try again in a minute, or use the emailed copy.");
    } finally {
      setDownloading(false);
    }
  }

  async function deleteNow() {
    if (!link) return;
    if (!window.confirm("Delete your birth details and this report now? The link will stop working.")) return;
    setDeleting(true);
    setMessage("");
    const { response } = await api.DELETE("/api/orders/{order_id}", {
      params: { path: { order_id: link.orderId }, header: { "x-order-token": link.token } },
    });
    setDeleting(false);
    if (response.ok) setDeleted(true);
    else setMessage("Your details could not be deleted just now. Please try again in a minute.");
  }

  if (deleted) {
    return (
      <div className="max-w-xl space-y-4" aria-live="polite">
        <h1 className="font-display text-4xl font-extrabold tracking-tight">Deleted</h1>
        <p className="text-lg text-slate">
          Your birth details and the report are gone from Rashiko. A copy you downloaded stays yours.
        </p>
      </div>
    );
  }
  if (link === undefined) return <p className="text-slate">Loading your order</p>;
  if (link === null || notFound) {
    return (
      <div className="max-w-xl space-y-4">
        <p className="text-lg">This order link is incomplete or no longer valid.</p>
        <p className="text-slate">
          Use the full link from the page you saw after ordering. Orders that were never paid expire
          after a day. <Link href="/order" className="text-ink underline underline-offset-4">Start a new order</Link>.
        </p>
      </div>
    );
  }
  if (!order) return <p className="text-slate">Loading your order</p>;

  const price = formatPrice(order.amount, order.currency);
  const free = order.amount === 0;
  return (
    <div className="max-w-xl">
      <p className="text-slate">Order reference {reference(order.order_id)}</p>

      {order.status === "pending_payment" && (
        <>
          <h1 className="mt-2 font-display text-4xl font-extrabold tracking-tight">Pay to receive your {order.product_name}</h1>
          <p className="mt-4 text-lg leading-relaxed text-slate">
            Your details are saved. Pay {price} with UPI, card or netbanking; your report is
            prepared as soon as the payment goes through.
          </p>
          <button type="button" onClick={pay} disabled={paying}
            className="mt-8 rounded-[10px] bg-turmeric px-6 py-3 text-lg font-semibold text-void hover:bg-turmeric-deep hover:text-ivory disabled:opacity-60">
            {paying ? "Opening payment" : `Pay ${price}`}
          </button>
          <p className="mt-4 text-sm text-slate">Keep this page&apos;s address to come back to your order. Unpaid orders expire after a day.</p>
        </>
      )}

      {IN_PROGRESS.has(order.status) && (
        <div aria-live="polite">
          <h1 className="mt-2 font-display text-4xl font-extrabold tracking-tight">
            {free ? `Making your ${order.product_name}` : "Payment received"}
          </h1>
          <p className="mt-4 text-lg leading-relaxed text-slate">
            {free
              ? "This takes a minute or two. Keep this page open: the download button appears here as soon as it is ready."
              : `We are preparing your ${order.product_name}. It will arrive by email in a few minutes; you can close this page.`}
          </p>
        </div>
      )}

      {order.status === "delivered" && (
        <div aria-live="polite">
          <h1 className="mt-2 font-display text-4xl font-extrabold tracking-tight">
            {free ? `Your ${order.product_name} is ready` : `Your ${order.product_name} is on its way`}
          </h1>
          <p className="mt-4 text-lg leading-relaxed text-slate">
            {free
              ? "Download it now and keep the PDF. You can come back to this page's address to download it again for 30 days, after which it is deleted."
              : "We have emailed it as a PDF. If it is not in your inbox within a few minutes, check the spam folder, or download it here."}
          </p>
          <button type="button" onClick={download} disabled={downloading}
            className="mt-6 rounded-[10px] bg-gold px-6 py-3 font-semibold text-void hover:bg-[#ffb627] disabled:opacity-60">
            {downloading ? "Preparing the PDF" : "Download your report (PDF)"}
          </button>
          {downloadError && <p role="alert" className="mt-3 text-kumkum">{downloadError}</p>}
          <p className="mt-10 text-sm text-slate">
            Finished with it?{" "}
            <button type="button" onClick={deleteNow} disabled={deleting}
              className="text-ink underline underline-offset-4 hover:text-kumkum disabled:opacity-60">
              {deleting ? "Deleting" : "Delete my details and this report now"}
            </button>
          </p>
        </div>
      )}

      {order.status === "refunded" && (
        <div>
          <h1 className="mt-2 font-display text-4xl font-extrabold tracking-tight">This order was refunded</h1>
          <p className="mt-4 text-lg leading-relaxed text-slate">
            The payment for your {order.product_name} has been returned. It usually reaches your account within
            5 to 7 working days, depending on your bank. Quote order reference {reference(order.order_id)} if you
            contact us.
          </p>
        </div>
      )}

      {order.status === "failed" && (
        <>
          <h1 className="mt-2 font-display text-4xl font-extrabold tracking-tight">We could not prepare your report</h1>
          <p className="mt-4 text-lg leading-relaxed text-slate">
            {free
              ? <>Something went wrong while making it, and the order is flagged for us to look at. Please <Link href="/order" className="text-ink underline underline-offset-4">try again</Link>, or quote order reference {reference(order.order_id)} if you contact us.</>
              : <>Your payment is safe and this order is flagged for follow-up: we will prepare the report or refund you. Quote order reference {reference(order.order_id)} if you contact us.</>}
          </p>
        </>
      )}

      {(order.status === "expired" || order.status === "cancelled") && (
        <>
          <h1 className="mt-2 font-display text-4xl font-extrabold tracking-tight">This order has expired</h1>
          <p className="mt-4 text-lg leading-relaxed text-slate">
            It was not paid within a day, so its details have been removed.{" "}
            <Link href="/order" className="text-ink underline underline-offset-4">Start a new order</Link>.
          </p>
        </>
      )}

      {message && <p role="alert" className="mt-6 rounded-sm bg-kumkum/10 px-4 py-3 text-kumkum">{message}</p>}
    </div>
  );
}
