"use client";

import { Monitor, Moon, Sun } from "lucide-react";
import { ThemeProvider as Themes, useTheme } from "next-themes";
import { useSyncExternalStore, type ReactNode } from "react";

import { cn } from "@/lib/utils";

/** Light or dark, following the visitor's device until they choose (remembered in the browser). */
export function ThemeProvider({ children }: { children: ReactNode }) {
  return (
    <Themes attribute="class" defaultTheme="system" enableSystem disableTransitionOnChange>
      {children}
    </Themes>
  );
}

const subscribe = () => () => {};

/** Light, dark or the device's setting: three small buttons. */
export function ThemeSwitch({ className }: { className?: string }) {
  const { theme, setTheme } = useTheme();
  // The chosen theme is known only in the browser.
  const mounted = useSyncExternalStore(subscribe, () => true, () => false);
  const options = [
    { value: "light", label: "Light", Icon: Sun },
    { value: "system", label: "Device", Icon: Monitor },
    { value: "dark", label: "Dark", Icon: Moon },
  ] as const;
  return (
    <div role="radiogroup" aria-label="Colour theme" className={cn("inline-flex rounded-full border border-border p-0.5", className)}>
      {options.map(({ value, label, Icon }) => {
        const on = mounted && theme === value;
        return (
          <button
            key={value}
            type="button"
            role="radio"
            aria-checked={on}
            aria-label={label}
            title={label}
            onClick={() => setTheme(value)}
            className={cn(
              "flex size-7 items-center justify-center rounded-full text-muted-foreground transition-colors hover:text-foreground",
              on && "bg-accent text-foreground",
            )}
          >
            <Icon className="size-3.5" aria-hidden />
          </button>
        );
      })}
    </div>
  );
}
