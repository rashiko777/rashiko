"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";

import { PlaceSearch } from "@/components/place-search";
import { api, isApiError, type Place } from "@/lib/api/client";
import { placeName, useMyChart } from "@/lib/me";
import { statusUrl } from "@/lib/order-link";

type FieldErrors = Partial<Record<string, string>>;
type ChartStyle = "north" | "south" | "both";

/** Server messages are short and technical; say what to do instead. */
const FIELD_MESSAGES: Record<string, string> = {
  name: "Enter the name to print on the report.",
  birth_date: "Enter a birth date from the year 1800 onwards.",
  birth_time: "Enter the birth time, for example 22:10.",
  geonames_id: "Choose the birth place from the list.",
  email: "Enter an email address we can send the report to.",
  accept_terms: "Please accept the terms and privacy policy to continue.",
};

interface Person {
  name: string;
  gender: string;
  birthDate: string;
  birthTime: string;
  timeUnsure: boolean;
  place: Place | null;
  fold: 0 | 1 | null;
  askFold: boolean;
}

const EMPTY: Person = { name: "", gender: "", birthDate: "", birthTime: "", timeUnsure: false, place: null, fold: null, askFold: false };

/** One person's birth details. ``prefix`` keeps ids and error keys apart for the second person. */
function PersonFields({ person, onChange, errors, prefix, heading }: {
  person: Person;
  onChange: (next: Person) => void;
  errors: FieldErrors;
  prefix: "" | "partner.";
  heading?: string;
  /** Offer "I don't know the birth time" (single-person reports only; matching needs times). */
}) {
  const key = (field: string) => `${prefix}${field}`;
  const id = (field: string) => `${prefix.replace(".", "-")}${field}`;
  const set = (patch: Partial<Person>) => onChange({ ...person, ...patch });
  const err = (field: string) =>
    errors[key(field)] ? <p id={`${id(field)}-error`} className="mt-1.5 text-sm text-kumkum">{errors[key(field)]}</p> : null;
  const described = (field: string, hint?: string) =>
    [errors[key(field)] ? `${id(field)}-error` : null, hint].filter(Boolean).join(" ") || undefined;

  const fields = (
    <>
      <div>
        <label htmlFor={id("name")} className="label">Name</label>
        <input id={id("name")} className="field" value={person.name} maxLength={100} autoComplete={prefix ? "off" : "name"}
          aria-invalid={Boolean(errors[key("name")]) || undefined} aria-describedby={described("name")}
          onChange={(e) => set({ name: e.target.value })} />
        {err("name")}
      </div>

      {!heading && (
        <div>
          <label htmlFor={id("gender")} className="label">Gender <span className="font-normal text-slate">(optional)</span></label>
          <select id={id("gender")} className="field" value={person.gender} onChange={(e) => set({ gender: e.target.value })}>
            <option value="">Prefer not to say</option>
            <option value="female">Female</option>
            <option value="male">Male</option>
            <option value="other">Other</option>
          </select>
        </div>
      )}

      <div className="grid gap-6 sm:grid-cols-2">
        <div>
          <label htmlFor={id("birth_date")} className="label">Date of birth</label>
          <input id={id("birth_date")} type="date" className="field" min="1800-01-01" value={person.birthDate}
            aria-invalid={Boolean(errors[key("birth_date")]) || undefined} aria-describedby={described("birth_date")}
            onChange={(e) => set({ birthDate: e.target.value, askFold: false, fold: null })} />
          {err("birth_date")}
        </div>
        <div>
          <label htmlFor={id("birth_time")} className="label">Time of birth</label>
          <input id={id("birth_time")} type="time" step={1} className="field disabled:opacity-50" value={person.birthTime}
            aria-invalid={Boolean(errors[key("birth_time")]) || undefined}
            aria-describedby={described("birth_time", `${id("birth_time")}-hint`)}
            onChange={(e) => set({ birthTime: e.target.value, askFold: false, fold: null })} />
          <p id={`${id("birth_time")}-hint`} className="mt-1.5 text-sm text-slate">Local clock time, as on the birth certificate.</p>
          {err("birth_time")}
        </div>
      </div>

      <label className="-mt-3 flex items-start gap-3 text-[15px]">
        <input type="checkbox" className="mt-1 size-4 accent-ink" checked={person.timeUnsure} onChange={(e) => set({ timeUnsure: e.target.checked })} />
        <span>I am not sure the birth time is exact. <span className="text-slate">The report will note which parts depend on it.</span></span>
      </label>

      {person.askFold && (
        <fieldset className="rounded-sm border border-turmeric p-4">
          <legend className="px-1 font-semibold">This time happened twice that day</legend>
          <p className="text-[15px] text-slate">Clocks went back an hour that night. Which one was it?</p>
          <div className="mt-3 flex flex-col gap-2">
            <label className="flex gap-3"><input type="radio" name={id("fold")} checked={person.fold === 0} onChange={() => set({ fold: 0 })} /> The first time (before clocks went back)</label>
            <label className="flex gap-3"><input type="radio" name={id("fold")} checked={person.fold === 1} onChange={() => set({ fold: 1 })} /> The second time (after clocks went back)</label>
          </div>
        </fieldset>
      )}

      <div>
        <label htmlFor={id("place")} className="label">Place of birth</label>
        <PlaceSearch id={id("place")} value={person.place} onChange={(place) => set({ place })}
          invalid={Boolean(errors[key("geonames_id")])} describedBy={described("geonames_id", `${id("place")}-hint`)} />
        <p id={`${id("place")}-hint`} className="mt-1.5 text-sm text-slate">
          {person.place ? `Time zone ${person.place.timezone}, ${person.place.latitude.toFixed(2)}°, ${person.place.longitude.toFixed(2)}°.` : "For a village, choose the nearest town."}
        </p>
        {err("geonames_id")}
      </div>
    </>
  );
  if (!heading) return fields;
  return (
    <fieldset className="grid gap-7 border-t-[3px] border-ink pt-5">
      <legend className="float-left mb-1 font-display text-2xl font-bold">{heading}</legend>
      {fields}
    </fieldset>
  );
}

function missing(person: Person, prefix: string): FieldErrors {
  const local: FieldErrors = {};
  if (!person.name.trim()) local[`${prefix}name`] = FIELD_MESSAGES.name;
  if (!person.birthDate) local[`${prefix}birth_date`] = FIELD_MESSAGES.birth_date;
  if (!person.birthTime) local[`${prefix}birth_time`] = FIELD_MESSAGES.birth_time;
  if (!person.place) local[`${prefix}geonames_id`] = FIELD_MESSAGES.geonames_id;
  return local;
}

function body(person: Person) {
  return {
    name: person.name,
    gender: (person.gender || null) as "male" | "female" | "other" | null,
    birth_date: person.birthDate,
    birth_time: person.birthTime,
    time_unknown: false, // every order needs the birth time
    time_unsure: person.timeUnsure,
    geonames_id: person.place?.geonames_id ?? 0,
    fold: person.fold,
  };
}

export function OrderForm({ productId, price, free = false, people = 1 }: {
  productId: string;
  price: string;
  /** The free site: no email and no payment; the report is downloaded from the next page. */
  free?: boolean;
  people?: number;
}) {
  const router = useRouter();
  const matching = people === 2;
  const [first, setFirst] = useState<Person>(matching ? { ...EMPTY, gender: "male" } : EMPTY);
  const [second, setSecond] = useState<Person>({ ...EMPTY, gender: "female" });
  const [email, setEmail] = useState("");
  const [chartStyle, setChartStyle] = useState<ChartStyle>(matching ? "north" : "both");
  const [accept, setAccept] = useState(false);
  const [errors, setErrors] = useState<FieldErrors>({});
  const [formError, setFormError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const me = useMyChart();
  const fromChart = Boolean(
    me && first.birthDate === me.birthDate && first.birthTime === me.birthTime && first.place?.geonames_id === me.place.geonames_id,
  );

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    const local: FieldErrors = { ...missing(first, ""), ...(matching ? missing(second, "partner.") : {}) };
    if (!free && !email.trim()) local.email = FIELD_MESSAGES.email;
    if (!accept) local.accept_terms = FIELD_MESSAGES.accept_terms;
    setErrors(local);
    setFormError("");
    if (Object.keys(local).length > 0) return;

    setSubmitting(true);
    const { data, error } = await api.POST("/api/orders", {
      body: {
        product_id: productId,
        ...body(first),
        email: free ? null : email,
        chart_style: chartStyle,
        partner: matching ? body(second) : null,
        accept_terms: true,
      },
    });
    setSubmitting(false);
    if (data) {
      router.push(statusUrl(data.order_id, data.status_token));
      return;
    }
    if (!isApiError(error)) {
      setFormError("We could not reach Rashiko. Check your connection and try again.");
      return;
    }
    const { code, message, details } = error.error;
    const prefix = details.person === "partner" ? "partner." : "";
    const setPerson = prefix ? setSecond : setFirst;
    if (code === "invalid_request" && Array.isArray(details.fields)) {
      const fromServer: FieldErrors = {};
      for (const f of details.fields as { field: string }[]) {
        const last = f.field.split(".").pop() ?? f.field;
        fromServer[f.field] = FIELD_MESSAGES[last] ?? "Please check this field.";
      }
      setErrors(fromServer);
    } else if (code === "ambiguous_local_time") {
      setPerson((p) => ({ ...p, askFold: true }));
      setFormError(message);
    } else if (code === "nonexistent_local_time" || code === "birth_in_future") {
      setErrors({ [`${prefix}birth_time`]: message });
    } else if (code === "unknown_place") {
      setErrors({ [`${prefix}geonames_id`]: FIELD_MESSAGES.geonames_id });
    } else {
      setFormError(message);
    }
  }

  const err = (field: string) =>
    errors[field] ? <p id={`${field}-error`} className="mt-1.5 text-sm text-kumkum">{errors[field]}</p> : null;

  return (
    <form onSubmit={submit} noValidate className="grid max-w-xl gap-7">
      {matching ? (
        <>
          <p className="text-slate">
            Ashtakoota matching reads the two charts in different roles, so please enter the groom (boy) first and
            the bride (girl) second.
          </p>
          <PersonFields person={first} onChange={setFirst} errors={errors} prefix="" heading="Groom (boy)" />
          <PersonFields person={second} onChange={setSecond} errors={errors} prefix="partner." heading="Bride (girl)" />
        </>
      ) : (
        <>
          {me && !fromChart && (
            <div className="rounded-lg border border-gold-soft bg-surface/70 p-4">
              <p className="text-[15px] text-ink">
                Your chart is remembered on this device ({me.moonSign} Moon, born {me.birthDate} in {placeName(me.place)}).
              </p>
              <button type="button" className="mt-2 font-semibold text-turmeric-deep underline underline-offset-4 hover:text-ink"
                onClick={() => setFirst({ ...first, birthDate: me.birthDate, birthTime: me.birthTime, place: me.place, fold: null, askFold: false })}>
                Fill in my birth details
              </button>
            </div>
          )}
          <PersonFields person={first} onChange={setFirst} errors={errors} prefix="" />
        </>
      )}

      <fieldset>
        <legend className="label">Chart style</legend>
        <div className="flex flex-wrap gap-x-6 gap-y-2">
          {([["north", "North Indian"], ["south", "South Indian"], ["both", "Both"]] as const).map(([value, label]) => (
            <label key={value} className="flex items-center gap-2">
              <input type="radio" name="chart_style" className="accent-ink" checked={chartStyle === value} onChange={() => setChartStyle(value)} />
              {label}
            </label>
          ))}
        </div>
      </fieldset>

      {!free && <div>
        <label htmlFor="email" className="label">Email for the report</label>
        <input id="email" type="email" className="field" value={email} autoComplete="email"
          aria-invalid={Boolean(errors.email) || undefined} aria-describedby={errors.email ? "email-error" : undefined}
          onChange={(e) => setEmail(e.target.value)} />
        {err("email")}
      </div>}

      <div>
        <label className="flex items-start gap-3 text-[15px]">
          <input type="checkbox" className="mt-1 size-4 accent-ink" checked={accept}
            aria-invalid={Boolean(errors.accept_terms) || undefined} aria-describedby={errors.accept_terms ? "accept_terms-error" : undefined}
            onChange={(e) => setAccept(e.target.checked)} />
          <span>
            I accept the <Link href="/terms" className="underline underline-offset-4">terms</Link> and the{" "}
            <Link href="/privacy" className="underline underline-offset-4">privacy policy</Link>.
          </span>
        </label>
        {err("accept_terms")}
      </div>

      {formError && <p role="alert" className="rounded-sm bg-kumkum/10 px-4 py-3 text-kumkum">{formError}</p>}

      <div>
        <button type="submit" disabled={submitting}
          className="rounded-[10px] bg-turmeric px-6 py-3 text-lg font-semibold text-void hover:bg-turmeric-deep hover:text-ivory disabled:opacity-60">
          {submitting ? "Saving your details" : free ? "Make my report" : `Continue to payment (${price})`}
        </button>
        <p className="mt-3 text-sm text-slate">
          {free
            ? "Your report is made in a minute or two and downloaded on the next page. Your details are encrypted, and deleted after 30 days or whenever you choose."
            : "Your details are encrypted before they are stored."}
        </p>
      </div>
    </form>
  );
}
