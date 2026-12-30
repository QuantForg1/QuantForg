"use client";

import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { myContactApi } from "@/lib/api/endpoints";
import { ApiError } from "@/lib/api/client";
import { asRecord, str } from "@/lib/desk";

const FIELDS = [
  { key: "phone", label: "Phone", placeholder: "+250 7xx xxx xxx", max: 32 },
  { key: "country_code", label: "Country (2 letters)", placeholder: "RW", max: 2 },
  { key: "region", label: "Province / state", placeholder: "Kigali City", max: 160 },
  { key: "city", label: "City", placeholder: "Kigali", max: 160 },
  { key: "address_line1", label: "Address", placeholder: "Street and number", max: 160 },
  { key: "address_line2", label: "Address line 2", placeholder: "Apartment, building (optional)", max: 160 },
  { key: "postal_code", label: "Postal code", placeholder: "Optional", max: 16 },
] as const;

type Form = Record<(typeof FIELDS)[number]["key"], string>;
const EMPTY = Object.fromEntries(FIELDS.map((f) => [f.key, ""])) as Form;

/** Private contact details: used by QuantForg support and billing, never shown publicly. */
export function ContactCard() {
  const qc = useQueryClient();
  const q = useQuery({ queryKey: ["my-contact"], queryFn: myContactApi.get, retry: false });
  const [form, setForm] = useState<Form>(EMPTY);
  useEffect(() => {
    if (!q.data) return;
    const d = asRecord(q.data);
    setForm(Object.fromEntries(FIELDS.map((f) => [f.key, str(d[f.key], "")])) as Form);
  }, [q.data]);
  const save = useMutation({
    mutationFn: () =>
      myContactApi.save(
        Object.fromEntries(
          FIELDS.map((f) => [f.key, form[f.key].trim() ? form[f.key].trim() : null]),
        ),
      ),
    onSuccess: async () => {
      toast.success("Contact details saved");
      await qc.invalidateQueries({ queryKey: ["my-contact"] });
    },
    onError: (e) => {
      const msg =
        e instanceof ApiError ? str(asRecord(asRecord(e.details).detail).message, "") : "";
      toast.error(msg || "Could not save. Check the fields and try again.");
    },
  });
  return (
    <Card>
      <CardHeader>
        <CardTitle>Contact details</CardTitle>
        <p className="text-xs text-[var(--fg-muted)]">
          Private. Used only by QuantForg support and billing; never shown publicly.
        </p>
      </CardHeader>
      <CardContent>
        <form
          className="grid gap-3 sm:grid-cols-2"
          onSubmit={(e) => {
            e.preventDefault();
            save.mutate();
          }}
        >
          {FIELDS.map((f) => (
            <div key={f.key} className={f.key.startsWith("address") ? "space-y-1 sm:col-span-2" : "space-y-1"}>
              <Label htmlFor={`contact-${f.key}`}>{f.label}</Label>
              <Input
                id={`contact-${f.key}`}
                value={form[f.key]}
                maxLength={f.max}
                placeholder={f.placeholder}
                autoComplete={
                  f.key === "phone"
                    ? "tel"
                    : f.key === "country_code"
                      ? "country"
                      : f.key === "city"
                        ? "address-level2"
                        : f.key === "region"
                          ? "address-level1"
                          : f.key === "postal_code"
                            ? "postal-code"
                            : f.key === "address_line1"
                              ? "address-line1"
                              : "address-line2"
                }
                onChange={(e) =>
                  setForm((old) => ({
                    ...old,
                    [f.key]: f.key === "country_code" ? e.target.value.toUpperCase() : e.target.value,
                  }))
                }
              />
            </div>
          ))}
          <div className="sm:col-span-2">
            <Button type="submit" disabled={save.isPending || q.isLoading}>
              {save.isPending ? "Saving…" : "Save contact details"}
            </Button>
          </div>
        </form>
      </CardContent>
    </Card>
  );
}
