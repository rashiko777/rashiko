"use client";

import { BarChart3, BookOpenText, ExternalLink, LogOut, Package, Rocket, Settings, UserRound } from "lucide-react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import type { ReactNode } from "react";

import { LotusMark } from "@/components/art";
import { useAdminGuard } from "@/components/studio";
import { ThemeSwitch } from "@/components/theme";
import {
  Breadcrumb,
  BreadcrumbItem,
  BreadcrumbList,
  BreadcrumbPage,
  BreadcrumbSeparator,
} from "@/components/ui/breadcrumb";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { Separator } from "@/components/ui/separator";
import {
  Sidebar,
  SidebarContent,
  SidebarFooter,
  SidebarGroup,
  SidebarGroupContent,
  SidebarGroupLabel,
  SidebarHeader,
  SidebarInset,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
  SidebarProvider,
  SidebarRail,
  SidebarTrigger,
} from "@/components/ui/sidebar";
import { Skeleton } from "@/components/ui/skeleton";
import { ADMIN_WRITE } from "@/lib/admin";

const NAV = [
  {
    label: "Insights",
    items: [{ href: "/dashboard", title: "Overview", Icon: BarChart3, exact: true }],
  },
  {
    label: "Business",
    items: [{ href: "/dashboard/orders", title: "Orders", Icon: Package, also: "/dashboard/order" }],
  },
  {
    label: "Content",
    items: [
      { href: "/dashboard/rules", title: "Rule studio", Icon: BookOpenText, also: "/dashboard/rule" },
      { href: "/dashboard/releases", title: "Releases", Icon: Rocket },
    ],
  },
  {
    label: "Account",
    items: [{ href: "/dashboard/settings", title: "Settings", Icon: Settings }],
  },
] as const;

type NavItem = { href: string; title: string; exact?: boolean; also?: string };

function isActive(path: string, item: NavItem): boolean {
  if (item.exact) return path === item.href;
  return path.startsWith(item.href) || (!!item.also && path.startsWith(item.also));
}

function titleFor(path: string): string {
  for (const group of NAV) for (const item of group.items as readonly NavItem[]) if (isActive(path, item)) return item.title;
  return "Dashboard";
}

export function DashboardShell({ children }: { children: ReactNode }) {
  const path = usePathname();
  const router = useRouter();
  const email = useAdminGuard();

  async function signOut() {
    await fetch("/api/admin/sign-out", { method: "POST", headers: ADMIN_WRITE });
    router.replace("/admin/sign-in");
  }

  return (
    // One typeface in the dashboard: Figtree, with lining, even-width figures.
    <SidebarProvider className="dashboard">
      <Sidebar collapsible="icon" variant="inset">
        <SidebarHeader>
          <SidebarMenu>
            <SidebarMenuItem>
              <SidebarMenuButton size="lg" asChild>
                <Link href="/dashboard">
                  <span className="flex size-8 items-center justify-center rounded-lg bg-primary text-primary-foreground">
                    <LotusMark size={20} />
                  </span>
                  <span className="grid leading-tight">
                    <span className="font-semibold">Rashiko</span>
                    <span className="text-xs text-muted-foreground">Dashboard</span>
                  </span>
                </Link>
              </SidebarMenuButton>
            </SidebarMenuItem>
          </SidebarMenu>
        </SidebarHeader>
        <SidebarContent>
          {NAV.map((group) => (
            <SidebarGroup key={group.label}>
              <SidebarGroupLabel>{group.label}</SidebarGroupLabel>
              <SidebarGroupContent>
                <SidebarMenu>
                  {(group.items as readonly (NavItem & { Icon: typeof BarChart3 })[]).map((item) => (
                    <SidebarMenuItem key={item.href}>
                      <SidebarMenuButton asChild isActive={isActive(path, item)} tooltip={item.title}>
                        <Link href={item.href as "/dashboard"}>
                          <item.Icon />
                          <span>{item.title}</span>
                        </Link>
                      </SidebarMenuButton>
                    </SidebarMenuItem>
                  ))}
                </SidebarMenu>
              </SidebarGroupContent>
            </SidebarGroup>
          ))}
        </SidebarContent>
        <SidebarFooter>
          <SidebarMenu>
            <SidebarMenuItem>
              <SidebarMenuButton asChild tooltip="View the site">
                <Link href="/" target="_blank">
                  <ExternalLink />
                  <span>View the site</span>
                </Link>
              </SidebarMenuButton>
            </SidebarMenuItem>
            <SidebarMenuItem>
              <DropdownMenu>
                <DropdownMenuTrigger asChild>
                  <SidebarMenuButton size="lg" tooltip={email ?? "Account"}>
                    <span className="flex size-8 items-center justify-center rounded-full bg-muted">
                      <UserRound className="size-4" />
                    </span>
                    <span className="grid min-w-0 leading-tight">
                      <span className="truncate text-sm font-medium">{email ?? "Checking sign-in"}</span>
                      <span className="text-xs text-muted-foreground">Admin</span>
                    </span>
                  </SidebarMenuButton>
                </DropdownMenuTrigger>
                <DropdownMenuContent side="top" align="start" className="w-56">
                  <DropdownMenuLabel className="truncate">{email}</DropdownMenuLabel>
                  <DropdownMenuSeparator />
                  <DropdownMenuItem asChild>
                    <Link href="/dashboard/settings">
                      <Settings /> Settings
                    </Link>
                  </DropdownMenuItem>
                  <DropdownMenuItem onSelect={() => void signOut()}>
                    <LogOut /> Sign out
                  </DropdownMenuItem>
                </DropdownMenuContent>
              </DropdownMenu>
            </SidebarMenuItem>
          </SidebarMenu>
        </SidebarFooter>
        <SidebarRail />
      </Sidebar>
      <SidebarInset>
        <header className="sticky top-0 z-20 flex h-14 shrink-0 items-center gap-2 rounded-t-xl border-b bg-background/85 px-4 backdrop-blur">
          <SidebarTrigger className="-ml-1" />
          <Separator orientation="vertical" className="mr-1 data-[orientation=vertical]:h-4" />
          <Breadcrumb>
            <BreadcrumbList>
              <BreadcrumbItem className="hidden sm:block">Dashboard</BreadcrumbItem>
              <BreadcrumbSeparator className="hidden sm:block" />
              <BreadcrumbItem>
                <BreadcrumbPage>{titleFor(path)}</BreadcrumbPage>
              </BreadcrumbItem>
            </BreadcrumbList>
          </Breadcrumb>
          <ThemeSwitch className="ml-auto" />
        </header>
        <div className="flex-1 p-4 md:p-6">
          {/* The page is always rendered (it stays hidden until the sign-in is confirmed). */}
          <div hidden={!email}>{children}</div>
          {!email && (
            <div className="grid gap-4" aria-busy="true">
              <Skeleton className="h-10 w-64" />
              <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
                {Array.from({ length: 4 }, (_, i) => <Skeleton key={i} className="h-28" />)}
              </div>
              <Skeleton className="h-80" />
            </div>
          )}
        </div>
      </SidebarInset>
    </SidebarProvider>
  );
}
