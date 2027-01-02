/** Email codes are 6 digits; up to 10 are accepted if the service sends longer ones. */
export const CODE_LENGTH = 6;
export const CODE_MAX = 10;

/** The code inside pasted text: "123456", "123 456", or the whole email. */
export function codeFrom(text: string): string {
  const whole = text.trim();
  if (/^[\d\s-]+$/.test(whole)) return whole.replace(/\D/g, "").slice(0, CODE_MAX);
  return (
    whole.match(/(?<!\d)\d{6,10}(?!\d)/)?.[0] ??
    whole.match(/(?<!\d)\d{3}[\s-]\d{3}(?!\d)/)?.[0].replace(/\D/g, "") ??
    ""
  );
}
