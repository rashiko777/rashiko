/** Loads Razorpay Checkout (https://razorpay.com/docs/payments/payment-gateway/web-integration/). */

export interface RazorpaySuccess {
  razorpay_payment_id: string;
  razorpay_order_id: string;
  razorpay_signature: string;
}

interface RazorpayOptions {
  key: string;
  amount: number;
  currency: string;
  order_id: string;
  name: string;
  description: string;
  handler: (response: RazorpaySuccess) => void;
  modal?: { ondismiss?: () => void };
  theme?: { color?: string };
}

declare global {
  interface Window {
    Razorpay?: new (options: RazorpayOptions) => { open: () => void };
  }
}

const SCRIPT = "https://checkout.razorpay.com/v1/checkout.js";

function loadScript(): Promise<void> {
  if (window.Razorpay) return Promise.resolve();
  return new Promise((resolve, reject) => {
    const tag = document.createElement("script");
    tag.src = SCRIPT;
    tag.async = true;
    tag.onload = () => resolve();
    tag.onerror = () => reject(new Error("Razorpay Checkout could not be loaded"));
    document.head.appendChild(tag);
  });
}

/** Opens Checkout; resolves with the signed result, or null if the customer closed it. */
export async function payWithRazorpay(
  options: Omit<RazorpayOptions, "handler" | "modal">,
): Promise<RazorpaySuccess | null> {
  await loadScript();
  return new Promise((resolve) => {
    const checkout = new window.Razorpay!({
      ...options,
      handler: (response) => resolve(response),
      modal: { ondismiss: () => resolve(null) },
    });
    checkout.open();
  });
}
