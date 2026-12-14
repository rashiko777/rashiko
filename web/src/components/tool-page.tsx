import { Breadcrumbs } from "@/components/breadcrumbs";
import { itemOf, sectionOf } from "@/lib/site-menu";

/** The frame of a menu page: breadcrumbs from the menu (Home › section › page), the heading and
 * its lead, then the page. */
export function ToolPage({
  path,
  title,
  lead,
  children,
}: {
  /** The page's own address, as in the menu. */
  path: string;
  title: string;
  lead: React.ReactNode;
  children: React.ReactNode;
}) {
  const section = sectionOf(path);
  const item = itemOf(path);
  const trail = [
    ...(section && section.href !== path ? [{ label: section.label, href: section.href }] : []),
    { label: item?.label ?? title },
  ];
  return (
    <div className="mx-auto w-full max-w-6xl px-5 pt-8 pb-16 sm:px-8">
      <Breadcrumbs trail={trail} />
      <h1 className="mt-5 font-display text-4xl font-bold tracking-tight sm:text-5xl">{title}</h1>
      <div className="mt-4 mb-10 max-w-3xl text-lg leading-relaxed text-slate">{lead}</div>
      {children}
    </div>
  );
}
