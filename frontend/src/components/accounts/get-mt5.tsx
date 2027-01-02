const LINKS = [
  ["Android", "https://play.google.com/store/apps/details?id=net.metaquotes.metatrader5"],
  ["iPhone", "https://apps.apple.com/app/metatrader-5-forex-stocks/id413251709"],
  ["Computer", "https://www.metatrader5.com/en/download"],
] as const;

export function GetMt5() {
  return (
    <span className="flex flex-wrap gap-x-4 gap-y-1">
      {LINKS.map(([label, href]) => (
        <a
          key={label}
          href={href}
          target="_blank"
          rel="noopener noreferrer"
          className="inline-flex min-h-8 items-center text-[var(--accent)] underline underline-offset-4"
        >
          {label}
        </a>
      ))}
    </span>
  );
}
