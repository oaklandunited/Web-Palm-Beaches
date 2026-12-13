# Web Palm Beaches

Marketing site for Web Palm Beaches (`webpalmbeaches.com`) — AI consulting and web services for South Florida businesses.

Static HTML/CSS/JS with PHP form endpoints, published to GoDaddy cPanel via the safe deploy system in [`deploy/README.md`](deploy/README.md).

## Business profile (NAP, reviews, awards, clients)

Canonical published facts live in [`data/business-profile.json`](data/business-profile.json) (schema v1). Pages and JSON-LD must include those values in the **served HTML** — there is no client-side fetch of the profile for SEO.

### How the marketing dashboard Publish flow updates it

1. In the [GM marketing dashboard](https://github.com/oaklandunited/gm-marketing-dashboard), open **Profile** for brand `web-palm-beaches`, edit NAP / awards / permissioned reviews / clients, and click **Publish to site**.
2. The dashboard API (with `GITHUB_TOKEN` + `DASHBOARD_PUBLISH_SECRET`) opens a PR on this repo that updates only `data/business-profile.json` (branch like `business-profile/v{N}-…`, title `chore: update business profile v{N}`).
3. After that PR is merged (or in the same follow-up commit), bake the JSON into HTML + LocalBusiness / Review / award schema:

```bash
python3 deploy/sync_business_profile.py
```

4. Commit the HTML changes the sync writes, then deploy with the usual [`deploy/`](deploy/README.md) flow. `python3 deploy/validate.py` fails if the HTML is out of sync with the JSON.

`data/business-profile.json` is the git source of truth for sync only — it is **not** listed in `deploy/publish-manifest.txt`, so the raw file (including any unpermissioned drafts) is not uploaded to the document root. Published values live in baked HTML/JSON-LD.

Empty street, GBP, awards, or unpermissioned reviews/clients are omitted (nothing blank or invented). Sync ignores `reviews` / `clients` unless `permissionGranted` is `true`. Clarity and privacy behavior are unchanged by this path.

## Microsoft Clarity (analytics)

Session analytics via Microsoft Clarity, loaded only after visitor consent.

- **Project ID:** `zrfgur59r4`, defined once as `CLARITY_PROJECT_ID` in [`clarity-consent.js`](clarity-consent.js).
- **Consent:** Public pages include that shared script. First visit shows an Accept / Decline bar (with a **Learn more** link to `/privacy`), unless Global Privacy Control or Do Not Track is active — then the banner is skipped and Clarity stays off. The choice is stored in `localStorage` under `wpb-analytics-consent`. Clarity’s tag and Consent API (`consentv2`) run only after Accept (`analytics_Storage` granted, `ad_Storage` denied). Forms and confirmation containers use `data-clarity-mask`.
- **Withdraw:** On the [Privacy Policy](privacy-policy.html) (`/privacy`), use **Reset cookie choice** to clear the stored preference, stop Clarity collection, and show the banner again (the banner is not reshown while GPC/DNT is active).
- **Insights:** [clarity.microsoft.com](https://clarity.microsoft.com) → project **zrfgur59r4**.
- **Headers:** This host does not ship a Content-Security-Policy today. If CSP is added later, allow `https://www.clarity.ms`, `https://*.clarity.ms`, and `https://c.bing.com` for scripts and `connect-src`.

## Privacy Policy

Published Privacy Policy (owner-reviewed): [`privacy-policy.html`](privacy-policy.html), clean URL `/privacy` (see `.htaccess`). Last updated December 11, 2026. Linked from site footers and the analytics consent banner; included in `sitemap.xml`. Documents form handling, Resend, reCAPTCHA, hosting, Clarity, GPC/DNT, and how to reset analytics consent.
