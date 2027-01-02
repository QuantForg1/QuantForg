/**
 * The password rules the account service enforces. Shown while typing, so a
 * refused password never comes as a surprise after pressing the button.
 */
export const PASSWORD_RULES: { key: string; label: string; need: string; ok: (value: string) => boolean }[] = [
  { key: "length", label: "At least 8 characters", need: "more characters (8 in all)", ok: (v) => v.length >= 8 },
  { key: "lower", label: "A small letter (a-z)", need: "a small letter", ok: (v) => /[a-z]/.test(v) },
  { key: "upper", label: "A capital letter (A-Z)", need: "a capital letter", ok: (v) => /[A-Z]/.test(v) },
  { key: "digit", label: "A number (0-9)", need: "a number", ok: (v) => /[0-9]/.test(v) },
  {
    key: "symbol",
    label: "A symbol, such as ! or #",
    need: "a symbol such as ! or #",
    ok: (v) => /[!@#$%^&*()_+\-=[\]{};'\\:"|<>?,./`~]/.test(v),
  },
];

export function passwordOk(value: string): boolean {
  return PASSWORD_RULES.every((rule) => rule.ok(value));
}

export const PASSWORD_HELP =
  "Use at least 8 characters with a small letter, a capital letter, a number and a symbol.";
