"use client";

import { useCallback, useSyncExternalStore } from "react";

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Separator } from "@/components/ui/separator";
import { Switch } from "@/components/ui/switch";
import { NOT_COUNTED } from "@/lib/analytics";
import { ThemeSwitch } from "@/components/theme";

import { PeoplePanel } from "./people";

/** Dashboard preferences, kept in this browser. */
export type DashboardSettings = { days: number; compare: boolean };

const KEY = "rashiko.dashboard";
const DEFAULTS: DashboardSettings = { days: 30, compare: true };
const listeners = new Set<() => void>();
let cached: { raw: string | null; value: DashboardSettings } = { raw: null, value: DEFAULTS };

function read(): DashboardSettings {
  let raw: string | null = null;
  try {
    raw = localStorage.getItem(KEY);
  } catch {
    return DEFAULTS;
  }
  if (raw !== cached.raw) {
    try {
      cached = { raw, value: { ...DEFAULTS, ...(raw ? (JSON.parse(raw) as Partial<DashboardSettings>) : {}) } };
    } catch {
      cached = { raw, value: DEFAULTS };
    }
  }
  return cached.value;
}

function subscribe(listener: () => void) {
  listeners.add(listener);
  window.addEventListener("storage", listener);
  return () => {
    listeners.delete(listener);
    window.removeEventListener("storage", listener);
  };
}

function writeRaw(key: string, value: string | null) {
  try {
    if (value === null) localStorage.removeItem(key);
    else localStorage.setItem(key, value);
  } catch {
    // storage blocked: the setting lasts for this page only
  }
  for (const l of listeners) l();
}

export function useDashboardSettings(): [DashboardSettings, (s: Partial<DashboardSettings>) => void] {
  const settings = useSyncExternalStore(subscribe, read, () => DEFAULTS);
  const set = useCallback((s: Partial<DashboardSettings>) => writeRaw(KEY, JSON.stringify({ ...read(), ...s })), []);
  return [settings, set];
}

function useNotCounted(): [boolean, (v: boolean) => void] {
  const value = useSyncExternalStore(
    subscribe,
    () => {
      try {
        return localStorage.getItem(NOT_COUNTED) === "1";
      } catch {
        return false;
      }
    },
    () => false,
  );
  return [value, (v) => writeRaw(NOT_COUNTED, v ? "1" : null)];
}

function Row({ id, title, description, children }: { id: string; title: string; description: string; children: React.ReactNode }) {
  return (
    <div className="flex flex-wrap items-center justify-between gap-4">
      <div className="grid max-w-prose gap-1">
        <Label htmlFor={id}>{title}</Label>
        <p className="text-sm text-muted-foreground">{description}</p>
      </div>
      {children}
    </div>
  );
}

export function SettingsPanel() {
  const [settings, set] = useDashboardSettings();
  const [notCounted, setNotCounted] = useNotCounted();
  return (
    <div className="grid max-w-3xl gap-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Settings</h1>
        <p className="text-sm text-muted-foreground">Analytics and appearance are kept in this browser.</p>
      </div>
      <Card>
        <CardHeader>
          <CardTitle>Analytics</CardTitle>
          <CardDescription>How the overview opens</CardDescription>
        </CardHeader>
        <CardContent className="grid gap-5">
          <Row id="default-days" title="Default period" description="The period the overview shows when no period is in the address.">
            <Select value={String(settings.days)} onValueChange={(v) => set({ days: Number(v) })}>
              <SelectTrigger id="default-days" className="w-36">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                {[["1", "Today"], ["7", "7 days"], ["30", "30 days"], ["90", "90 days"], ["365", "12 months"]].map(([v, l]) => (
                  <SelectItem key={v} value={v}>
                    {l}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </Row>
          <Separator />
          <Row id="compare" title="Compare with the period before" description="Show each number's change from the period of the same length just before.">
            <Switch id="compare" checked={settings.compare} onCheckedChange={(v) => set({ compare: v })} />
          </Row>
          <Separator />
          <Row
            id="not-counted"
            title="Leave out my own visits"
            description="This browser stops sending page views and usage, so your own testing does not count. Turn it on in each browser you use."
          >
            <Switch id="not-counted" checked={notCounted} onCheckedChange={setNotCounted} />
          </Row>
        </CardContent>
      </Card>
      <PeoplePanel />
      <Card>
        <CardHeader>
          <CardTitle>Appearance</CardTitle>
          <CardDescription>Light, dark, or follow the device. Applies to the whole site in this browser.</CardDescription>
        </CardHeader>
        <CardContent>
          <ThemeSwitch />
        </CardContent>
      </Card>
    </div>
  );
}
