import type { Metadata } from "next";

import { DashboardShell } from "@/components/dashboard/shell";

export const metadata: Metadata = {
  title: { default: "Dashboard", template: "%s | Rashiko dashboard" },
  robots: { index: false, follow: false },
};

/** The admin dashboard: its own layout (sidebar, no site header), signed-in admins only. */
export default function DashboardLayout({ children }: LayoutProps<"/dashboard">) {
  return <DashboardShell>{children}</DashboardShell>;
}
