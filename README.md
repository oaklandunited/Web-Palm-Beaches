# Web Palm Beaches

Marketing site for Web Palm Beaches (`webpalmbeaches.com`) — AI consulting and web services for South Florida businesses.

Static HTML/CSS/JS with PHP form endpoints, published to GoDaddy cPanel via the safe deploy system in [`deploy/README.md`](deploy/README.md).

## Microsoft Clarity (analytics)

Session analytics via Microsoft Clarity, loaded only after visitor consent.

- **Project ID:** `zrfgur59r4`, defined once as `CLARITY_PROJECT_ID` in [`clarity-consent.js`](clarity-consent.js).
- **Consent:** Public pages include that shared script. First visit shows an Accept / Decline bar (with a **Learn more** link to `/privacy`). The choice is stored in `localStorage` under `wpb-analytics-consent`. Clarity’s tag and Consent API (`consentv2`) run only after Accept (`analytics_Storage` granted, `ad_Storage` denied). Global Privacy Control and Do Not Track skip the tag. Forms and confirmation containers use `data-clarity-mask`.
- **Withdraw:** On the [Privacy Policy](privacy-policy.html) (`/privacy`), use **Reset cookie choice** to clear the stored preference and show the banner again.
- **Insights:** [clarity.microsoft.com](https://clarity.microsoft.com) → project **zrfgur59r4**.
- **Headers:** This host does not ship a Content-Security-Policy today. If CSP is added later, allow `https://www.clarity.ms`, `https://*.clarity.ms`, and `https://c.bing.com` for scripts and `connect-src`.

## Privacy Policy

The privacy policy lives at [`privacy-policy.html`](privacy-policy.html) and is available at the clean URL `/privacy` (see `.htaccess`). It documents form handling, Resend, reCAPTCHA, hosting, Clarity, GPC/DNT, and how to reset analytics consent.
