import { ViewTransition } from "react";

import { SiteFooter, SiteHeader } from "@/components/site-chrome";

/** The public site: header, page, footer. */
export default function SiteLayout({ children }: LayoutProps<"/">) {
  return (
    <>
      <SiteHeader />
      {/* the home page ends in its own dark section, so it meets the footer directly */}
      <main className="flex-1 pb-24 has-[[data-full-bleed]]:pb-0">
        {/* Moving between pages: the old page fades down, the new one rises in (the header stays). */}
        <ViewTransition default="page">{children}</ViewTransition>
      </main>
      <SiteFooter />
    </>
  );
}
