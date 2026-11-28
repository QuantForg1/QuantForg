import Script from "next/script";

/** Public GA4 Measurement ID (not a secret). Override with NEXT_PUBLIC_GA_MEASUREMENT_ID. */
const GA_ID = process.env.NEXT_PUBLIC_GA_MEASUREMENT_ID || "G-E9K4GHM0VS";

export function GoogleAnalytics() {
  if (process.env.NODE_ENV !== "production" || !GA_ID) return null;
  return (
    <>
      <Script src={`https://www.googletagmanager.com/gtag/js?id=${GA_ID}`} strategy="afterInteractive" />
      <Script id="ga4-init" strategy="afterInteractive">
        {`window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}gtag('js',new Date());gtag('config','${GA_ID}',{anonymize_ip:true});`}
      </Script>
    </>
  );
}
