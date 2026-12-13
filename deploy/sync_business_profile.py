#!/usr/bin/env python3
"""
Bake data/business-profile.json into static HTML + JSON-LD.

No client-side fetch: Googlebot must see NAP / proof / schema in served HTML.
Run after the marketing dashboard Publish PR updates the JSON (or locally before commit):

  python3 deploy/sync_business_profile.py
  python3 deploy/sync_business_profile.py --check   # exit 1 if HTML would change

Permission rule: only reviews/clients with permissionGranted === true are rendered.
Empty fields are omitted (no blank tags, no invented street/GBP/awards/reviews).
"""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import sys
from typing import Any

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PROFILE_PATH = os.path.join(REPO_ROOT, "data", "business-profile.json")
MANIFEST_PATH = os.path.join(REPO_ROOT, "deploy", "publish-manifest.txt")

BUSINESS_TYPES = {
    "LocalBusiness",
    "ProfessionalService",
}

MARKER_RE = re.compile(
    r"<!--\s*bp:([a-z0-9-]+):start\s*-->(.*?)<!--\s*bp:\1:end\s*-->",
    re.DOTALL | re.IGNORECASE,
)

LD_JSON_RE = re.compile(
    r'(<script\s+type=["\']application/ld\+json["\']\s*>)(.*?)(</script>)',
    re.DOTALL | re.IGNORECASE,
)

# Phone / email links used in nav + footer (not educational blog samples).
PHONE_LINK_RE = re.compile(
    r'(<a\b(?=[^>]*\bclass=["\'][^"\']*\b(?:nav-phone|footer-phone|phone-link)\b)[^>]*\bhref=["\'])tel:[^"\']+(["\'][^>]*>)([^<]*)(</a>)',
    re.IGNORECASE,
)

MAILTO_CONTACT_RE = re.compile(
    r'(<a\b(?=[^>]*\bhref=["\']mailto:)[^>]*\bhref=["\'])mailto:[^"\']+(["\'][^>]*>)([^<]*)(</a>)',
    re.IGNORECASE,
)


def load_profile(path: str = PROFILE_PATH) -> dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise ValueError("business-profile.json must be an object")
    if data.get("schemaVersion") != 1:
        raise ValueError("Unsupported schemaVersion (expected 1)")
    if data.get("brandId") != "web-palm-beaches":
        raise ValueError("brandId must be web-palm-beaches for this repo")
    return data


def digits_only(phone: str) -> str:
    d = re.sub(r"\D", "", phone or "")
    if len(d) == 11 and d.startswith("1"):
        d = d[1:]
    return d


def format_phone_display(phone: str) -> str:
    d = digits_only(phone)
    if len(d) == 10:
        return f"{d[:3]}-{d[3:6]}-{d[6:]}"
    return (phone or "").strip()


def format_phone_tel(phone: str) -> str:
    d = digits_only(phone)
    return f"tel:{d}" if d else ""


def format_phone_schema(phone: str) -> str:
    d = digits_only(phone)
    if len(d) == 10:
        return f"+1-{d[:3]}-{d[3:6]}-{d[6:]}"
    return (phone or "").strip()


def permissioned(items: Any) -> list[dict[str, Any]]:
    if not isinstance(items, list):
        return []
    out = []
    for item in items:
        if isinstance(item, dict) and item.get("permissionGranted") is True:
            out.append(item)
    return out


def build_postal_address(street: dict[str, Any] | None) -> dict[str, Any] | None:
    if not isinstance(street, dict):
        return None
    addr: dict[str, Any] = {"@type": "PostalAddress"}
    if (street.get("street") or "").strip():
        addr["streetAddress"] = street["street"].strip()
    if (street.get("city") or "").strip():
        addr["addressLocality"] = street["city"].strip()
    if (street.get("region") or "").strip():
        addr["addressRegion"] = street["region"].strip()
    if (street.get("postalCode") or "").strip():
        addr["postalCode"] = street["postalCode"].strip()
    if (street.get("country") or "").strip():
        addr["addressCountry"] = street["country"].strip()
    return addr if len(addr) > 1 else None


def location_label(profile: dict[str, Any]) -> str:
    street = profile.get("streetAddress") or {}
    line1 = (street.get("street") or "").strip()
    city = (street.get("city") or "").strip()
    region = (street.get("region") or "").strip()
    postal = (street.get("postalCode") or "").strip()

    city_line = ", ".join(p for p in (city, region) if p)
    if postal:
        city_line = f"{city_line} {postal}".strip() if city_line else postal

    if line1 and city_line:
        label = f"{line1}, {city_line}"
    else:
        label = line1 or city_line

    if label:
        return html.escape(label)

    # Fallback: first clause of service area (no invented street)
    area = (profile.get("serviceArea") or "").strip()
    if area:
        return html.escape(area.split(";")[0].strip())
    return ""


def render_nap_block(profile: dict[str, Any]) -> str:
    """Contact-page NAP methods. Omits empty phone/email/address/GBP."""
    chunks: list[str] = []
    phone = (profile.get("phone") or "").strip()
    email = (profile.get("email") or "").strip()
    gbp = (profile.get("googleBusinessProfileUrl") or "").strip()
    loc = location_label(profile)
    area = (profile.get("serviceArea") or "").strip()

    if phone:
        disp = html.escape(format_phone_display(phone))
        tel = html.escape(format_phone_tel(phone), quote=True)
        chunks.append(
            f"""        <div class="contact-method">
          <div class="cm-icon">&#128222;</div>
          <div>
            <h4>Phone</h4>
            <p><a href="{tel}">{disp}</a></p>
            <p style="font-size:.8rem;color:var(--text-muted);margin-top:.15rem">Mon-Fri 9am-6pm ET</p>
          </div>
        </div>"""
        )

    if email:
        safe = html.escape(email)
        chunks.append(
            f"""        <div class="contact-method">
          <div class="cm-icon">&#128231;</div>
          <div>
            <h4>Email</h4>
            <p><a href="mailto:{safe}">{safe}</a></p>
            <p style="font-size:.8rem;color:var(--text-muted);margin-top:.15rem">We respond within 24 hours</p>
          </div>
        </div>"""
        )

    if loc:
        sub = "Serving clients locally and nationwide"
        if area and not (profile.get("streetAddress") or {}).get("street"):
            sub = html.escape(area.split(";")[0].strip())
        chunks.append(
            f"""        <div class="contact-method">
          <div class="cm-icon">&#128205;</div>
          <div>
            <h4>Location</h4>
            <p>{loc}</p>
            <p style="font-size:.8rem;color:var(--text-muted);margin-top:.15rem">{sub}</p>
          </div>
        </div>"""
        )

    if gbp:
        safe_url = html.escape(gbp, quote=True)
        chunks.append(
            f"""        <div class="contact-method">
          <div class="cm-icon">&#128506;</div>
          <div>
            <h4>Google Business Profile</h4>
            <p><a href="{safe_url}" rel="noopener noreferrer" target="_blank">View on Google</a></p>
          </div>
        </div>"""
        )

    chunks.append(
        """        <div class="contact-method">
          <div class="cm-icon">&#128337;</div>
          <div>
            <h4>Free Strategy Call</h4>
            <p>30 minutes, no obligation</p>
            <p style="font-size:.8rem;color:var(--text-muted);margin-top:.15rem">We'll identify your biggest AI opportunities</p>
          </div>
        </div>"""
    )
    return "\n\n".join(chunks)


def render_awards_block(profile: dict[str, Any]) -> str:
    awards = profile.get("awards") or []
    if not isinstance(awards, list) or not awards:
        return ""
    items = []
    for a in awards:
        if not isinstance(a, dict):
            continue
        title = (a.get("title") or "").strip()
        if not title:
            continue
        title_e = html.escape(title)
        issuer = html.escape((a.get("issuer") or "").strip())
        date = html.escape((a.get("date") or "").strip())
        url = (a.get("url") or "").strip()
        meta = " · ".join(p for p in (issuer, date) if p)
        if url:
            link = f'<a href="{html.escape(url, quote=True)}" rel="noopener noreferrer" target="_blank">{title_e}</a>'
        else:
            link = title_e
        items.append(
            f'<li class="bp-award"><strong>{link}</strong>'
            + (f'<span class="bp-award-meta"> — {meta}</span>' if meta else "")
            + "</li>"
        )
    if not items:
        return ""
    return (
        '<section class="bp-awards" aria-label="Awards and press">\n'
        '  <div class="container">\n'
        '    <div class="section-label">Awards &amp; Press</div>\n'
        '    <ul class="bp-award-list">\n      '
        + "\n      ".join(items)
        + "\n    </ul>\n  </div>\n</section>"
    )


def render_reviews_block(profile: dict[str, Any]) -> str:
    reviews = permissioned(profile.get("reviews"))
    if not reviews:
        return ""
    cards = []
    for r in reviews:
        quote = html.escape((r.get("quote") or "").strip())
        author = html.escape((r.get("author") or "").strip())
        source = html.escape((r.get("source") or "").strip())
        if not quote or not author:
            continue
        role = source or "Client review"
        initial = html.escape(author[:1].upper() if author else "?")
        cards.append(
            f"""      <div class="testimonial reveal">
        <div class="testimonial-stars">&#9733;&#9733;&#9733;&#9733;&#9733;</div>
        <blockquote>"{quote}"</blockquote>
        <div class="testimonial-author">
          <div class="testimonial-avatar">{initial}</div>
          <div>
            <div class="testimonial-name">{author}</div>
            <div class="testimonial-role">{role}</div>
          </div>
        </div>
      </div>"""
        )
    if not cards:
        return ""
    return (
        '<section class="bp-reviews" id="bp-reviews" aria-label="Client reviews">\n'
        '  <div class="container">\n'
        '    <div style="text-align:center;max-width:600px;margin:0 auto">\n'
        '      <div class="section-label reveal" style="justify-content:center">Reviews</div>\n'
        '      <h2 class="section-title reveal stagger-1">What clients say</h2>\n'
        "    </div>\n"
        '    <div class="testimonials-grid">\n'
        + "\n".join(cards)
        + "\n    </div>\n  </div>\n</section>"
    )


def render_clients_block(profile: dict[str, Any]) -> str:
    clients = permissioned(profile.get("clients"))
    if not clients:
        return ""
    items = []
    for c in clients:
        name = (c.get("name") or "").strip()
        if not name:
            continue
        name_e = html.escape(name)
        url = (c.get("url") or "").strip()
        if url:
            items.append(
                f'<li class="bp-client"><a href="{html.escape(url, quote=True)}" '
                f'rel="noopener noreferrer" target="_blank">{name_e}</a></li>'
            )
        else:
            items.append(f'<li class="bp-client">{name_e}</li>')
    if not items:
        return ""
    return (
        '<section class="bp-clients" aria-label="Named clients">\n'
        '  <div class="container">\n'
        '    <div class="section-label">Clients</div>\n'
        '    <ul class="bp-client-list">\n      '
        + "\n      ".join(items)
        + "\n    </ul>\n  </div>\n</section>"
    )


def render_marker(name: str, profile: dict[str, Any]) -> str:
    if name == "nap":
        return render_nap_block(profile)
    if name == "awards":
        return render_awards_block(profile)
    if name == "reviews":
        return render_reviews_block(profile)
    if name == "clients":
        return render_clients_block(profile)
    return ""


def apply_markers(content: str, profile: dict[str, Any]) -> str:
    def repl(match: re.Match[str]) -> str:
        name = match.group(1).lower()
        line_start = content.rfind("\n", 0, match.start()) + 1
        indent = content[line_start:match.start()]
        inner = render_marker(name, profile)
        if inner:
            return f"<!-- bp:{name}:start -->\n{inner}\n{indent}<!-- bp:{name}:end -->"
        return f"<!-- bp:{name}:start -->\n{indent}<!-- bp:{name}:end -->"

    return MARKER_RE.sub(repl, content)


def node_types(node: dict[str, Any]) -> set[str]:
    t = node.get("@type")
    if isinstance(t, list):
        return {str(x) for x in t}
    if isinstance(t, str):
        return {t}
    return set()


def is_business_node(node: dict[str, Any]) -> bool:
    return bool(node_types(node) & BUSINESS_TYPES)


def build_award_schema(awards: list[Any]) -> list[dict[str, Any]]:
    out = []
    for a in awards or []:
        if not isinstance(a, dict):
            continue
        title = (a.get("title") or "").strip()
        if not title:
            continue
        item: dict[str, Any] = {
            "@type": "Award",
            "name": title,
        }
        if (a.get("issuer") or "").strip():
            item["awardedBy"] = {"@type": "Organization", "name": a["issuer"].strip()}
        if (a.get("date") or "").strip():
            item["dateReceived"] = a["date"].strip()
        if (a.get("url") or "").strip():
            item["url"] = a["url"].strip()
        out.append(item)
    return out


def build_review_schema(reviews: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out = []
    for r in reviews:
        quote = (r.get("quote") or "").strip()
        author = (r.get("author") or "").strip()
        if not quote or not author:
            continue
        item: dict[str, Any] = {
            "@type": "Review",
            "reviewBody": quote,
            "author": {"@type": "Person", "name": author},
        }
        source = (r.get("source") or "").strip()
        if source:
            item["publisher"] = {"@type": "Organization", "name": source}
        out.append(item)
    return out


def patch_business_node(node: dict[str, Any], profile: dict[str, Any]) -> None:
    legal = (profile.get("legalName") or "").strip()
    if legal:
        node["name"] = legal

    phone = (profile.get("phone") or "").strip()
    if phone:
        node["telephone"] = format_phone_schema(phone)
    else:
        node.pop("telephone", None)

    email = (profile.get("email") or "").strip()
    if email:
        node["email"] = email
    else:
        node.pop("email", None)

    addr = build_postal_address(profile.get("streetAddress"))
    if addr:
        node["address"] = addr
    else:
        node.pop("address", None)

    # Do not invent areaServed: keep existing City arrays / strings as authored in HTML.
    existing_area = node.get("areaServed")
    area = (profile.get("serviceArea") or "").strip()
    if area and isinstance(existing_area, str):
        node["areaServed"] = area

    same_as: list[str] = []
    prior = node.get("sameAs")
    if isinstance(prior, list):
        same_as = [
            u for u in prior
            if isinstance(u, str) and u.strip()
            and "business.google" not in u
            and "maps.google" not in u
        ]
    elif isinstance(prior, str) and prior.strip():
        same_as = [prior.strip()]

    gbp = (profile.get("googleBusinessProfileUrl") or "").strip()
    if gbp and gbp not in same_as:
        same_as.append(gbp)

    if "sameAs" in node or same_as:
        node["sameAs"] = same_as

    award_nodes = build_award_schema(profile.get("awards") or [])
    if award_nodes:
        node["award"] = [
            (
                f'{a["name"]} — {a["awardedBy"]["name"]}'
                if isinstance(a.get("awardedBy"), dict) and a["awardedBy"].get("name")
                else a["name"]
            )
            for a in award_nodes
        ]
    else:
        node.pop("award", None)

    reviews = build_review_schema(permissioned(profile.get("reviews")))
    if reviews:
        node["review"] = reviews
    else:
        node.pop("review", None)


def walk_and_patch(obj: Any, profile: dict[str, Any]) -> None:
    if isinstance(obj, dict):
        if is_business_node(obj):
            patch_business_node(obj, profile)
        for v in obj.values():
            walk_and_patch(v, profile)
    elif isinstance(obj, list):
        for item in obj:
            walk_and_patch(item, profile)


def inject_award_nodes_into_graph(data: Any, profile: dict[str, Any]) -> None:
    """Keep schema.org Award objects on @graph in sync (including clearing when empty)."""
    if not isinstance(data, dict) or not isinstance(data.get("@graph"), list):
        return
    graph = data["@graph"]
    cleaned = [
        n for n in graph
        if not (isinstance(n, dict) and n.get("@type") == "Award")
    ]
    award_nodes = build_award_schema(profile.get("awards") or [])
    data["@graph"] = cleaned + award_nodes


def contains_business_node(obj: Any) -> bool:
    if isinstance(obj, dict):
        if is_business_node(obj):
            return True
        return any(contains_business_node(v) for v in obj.values())
    if isinstance(obj, list):
        return any(contains_business_node(item) for item in obj)
    return False


def profile_needs_structured_proof(profile: dict[str, Any]) -> bool:
    return bool(
        build_award_schema(profile.get("awards") or [])
        or build_review_schema(permissioned(profile.get("reviews")))
    )


def surgical_json_ld_body(body: str, profile: dict[str, Any]) -> str:
    """Update telephone/email/sameAs/address scalars in place to avoid reformatting FAQ graphs."""
    new_body = body
    phone = (profile.get("phone") or "").strip()
    if phone:
        ps = format_phone_schema(phone)

        def tel_sub(m: re.Match[str]) -> str:
            return f'{m.group(1)}{ps}{m.group(2)}'

        new_body = re.sub(r'("telephone"\s*:\s*")[^"]*(")', tel_sub, new_body)

    email = (profile.get("email") or "").strip()
    if email:
        if re.search(r'"email"\s*:', new_body):
            def email_sub(m: re.Match[str]) -> str:
                return f'{m.group(1)}{email}{m.group(2)}'

            new_body = re.sub(r'("email"\s*:\s*")[^"]*(")', email_sub, new_body)
        else:
            # Insert email after the first telephone field, matching that line's indent.
            def insert_email(m: re.Match[str]) -> str:
                indent = m.group(1)
                tel_prop = m.group(2)
                return f'{indent}{tel_prop},\n{indent}"email": "{email}"'

            new_body2, n = re.subn(
                r'^([ \t]*)("telephone"\s*:\s*"[^"]*")',
                insert_email,
                new_body,
                count=1,
                flags=re.MULTILINE,
            )
            if n:
                new_body = new_body2

    street = profile.get("streetAddress") or {}
    street_line = (street.get("street") or "").strip()
    if street_line:
        if re.search(r'"streetAddress"\s*:', new_body):
            new_body = re.sub(
                r'("streetAddress"\s*:\s*")[^"]*(")',
                lambda m: f'{m.group(1)}{street_line}{m.group(2)}',
                new_body,
            )
        else:
            # Insert streetAddress into the first PostalAddress object.
            def insert_street(m: re.Match[str]) -> str:
                return (
                    f'{m.group(1)}\n'
                    f'        "streetAddress": "{street_line}",'
                )

            new_body2, n = re.subn(
                r'("@type"\s*:\s*"PostalAddress")\s*,?',
                insert_street,
                new_body,
                count=1,
            )
            if n:
                new_body = new_body2
    # When street empty, do not invent a streetAddress key.

    for key, val in (
        ("addressLocality", (street.get("city") or "").strip()),
        ("addressRegion", (street.get("region") or "").strip()),
        ("postalCode", (street.get("postalCode") or "").strip()),
        ("addressCountry", (street.get("country") or "").strip()),
    ):
        if not val:
            continue
        if re.search(rf'"{key}"\s*:', new_body):
            new_body = re.sub(
                rf'("{key}"\s*:\s*")[^"]*(")',
                lambda m, v=val: f'{m.group(1)}{v}{m.group(2)}',
                new_body,
            )

    legal = (profile.get("legalName") or "").strip()
    # Only rename the business node name when it is clearly Web Palm Beaches today.
    if legal:
        new_body = re.sub(
            r'("name"\s*:\s*")Web Palm Beaches(")',
            lambda m: f'{m.group(1)}{legal}{m.group(2)}',
            new_body,
        )

    gbp = (profile.get("googleBusinessProfileUrl") or "").strip()
    if gbp:
        if re.search(r'"sameAs"\s*:\s*\[\s*\]', new_body):
            new_body = re.sub(
                r'"sameAs"\s*:\s*\[\s*\]',
                f'"sameAs": ["{gbp}"]',
                new_body,
                count=1,
            )
        elif re.search(r'"sameAs"\s*:', new_body):
            pass  # leave richer sameAs lists alone; full patch path handles merges
        else:
            new_body2, n = re.subn(
                r'("telephone"\s*:\s*"[^"]*")',
                lambda m: f'{m.group(1)},\n      "sameAs": ["{gbp}"]',
                new_body,
                count=1,
            )
            if n:
                new_body = new_body2

    return new_body


def apply_json_ld(content: str, profile: dict[str, Any]) -> str:
    needs_proof = profile_needs_structured_proof(profile)

    def repl(match: re.Match[str]) -> str:
        prefix, body, suffix = match.group(1), match.group(2), match.group(3)
        stripped = body.strip()
        if not stripped:
            return match.group(0)
        if "LocalBusiness" not in stripped and "ProfessionalService" not in stripped:
            return match.group(0)

        # Awards / permissioned reviews require structural JSON edits.
        if needs_proof:
            try:
                original = json.loads(stripped)
            except json.JSONDecodeError:
                return match.group(0)
            data = json.loads(stripped)
            walk_and_patch(data, profile)
            inject_award_nodes_into_graph(data, profile)
            if data == original:
                return match.group(0)
            dumped = json.dumps(data, indent=2, ensure_ascii=False)
            indented = "\n".join(
                ("  " + line if line else line) for line in dumped.splitlines()
            )
            return f"{prefix}\n{indented}\n{suffix}"

        updated = surgical_json_ld_body(body, profile)
        if updated == body:
            return match.group(0)
        return f"{prefix}{updated}{suffix}"

    return LD_JSON_RE.sub(repl, content)


_PHONE_IN_TEXT_RE = re.compile(
    r"(?:\+?1[\s.-]*)?\(?\d{3}\)?[\s.-]*\d{3}[\s.-]*\d{4}"
)


def apply_phone_links(content: str, profile: dict[str, Any]) -> str:
    phone = (profile.get("phone") or "").strip()
    if not phone:
        return PHONE_LINK_RE.sub("", content)

    disp = format_phone_display(phone)
    tel = format_phone_tel(phone)

    def repl(match: re.Match[str]) -> str:
        inner = match.group(3)
        if _PHONE_IN_TEXT_RE.search(inner):
            new_inner = _PHONE_IN_TEXT_RE.sub(disp, inner, count=1)
        else:
            new_inner = disp
        return f"{match.group(1)}{tel}{match.group(2)}{new_inner}{match.group(4)}"

    return PHONE_LINK_RE.sub(repl, content)


def apply_contact_mailto(content: str, profile: dict[str, Any], rel_path: str) -> str:
    """Update visible contact mailto on contact + privacy pages only."""
    if rel_path not in ("contact.html", "privacy-policy.html"):
        return content
    email = (profile.get("email") or "").strip()
    if not email:
        return content

    def repl(match: re.Match[str]) -> str:
        return f"{match.group(1)}mailto:{email}{match.group(2)}{email}{match.group(4)}"

    return MAILTO_CONTACT_RE.sub(repl, content)


def sync_html(content: str, profile: dict[str, Any], rel_path: str) -> str:
    out = apply_markers(content, profile)
    out = apply_json_ld(out, profile)
    out = apply_phone_links(out, profile)
    out = apply_contact_mailto(out, profile, rel_path)
    return out


def load_manifest_html(repo_root: str = REPO_ROOT) -> list[str]:
    files = []
    with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if line.endswith(".html"):
                files.append(line)
    return files


def sync_repo(check_only: bool = False) -> int:
    profile = load_profile()
    html_files = load_manifest_html()
    changed: list[str] = []
    errors: list[str] = []

    for rel in html_files:
        full = os.path.join(REPO_ROOT, rel)
        if not os.path.isfile(full):
            errors.append(f"Missing HTML file: {rel}")
            continue
        with open(full, "r", encoding="utf-8") as f:
            original = f.read()
        updated = sync_html(original, profile, rel)
        if updated != original:
            changed.append(rel)
            if not check_only:
                with open(full, "w", encoding="utf-8", newline="\n") as f:
                    f.write(updated)

    if errors:
        for e in errors:
            print(f"FAIL: {e}", file=sys.stderr)
        return 1

    if check_only:
        if changed:
            print("FAIL: business profile HTML is out of sync with data/business-profile.json", file=sys.stderr)
            for rel in changed:
                print(f"  would update: {rel}", file=sys.stderr)
            print("Run: python3 deploy/sync_business_profile.py", file=sys.stderr)
            return 1
        print("OK: business profile HTML matches data/business-profile.json")
        return 0

    if changed:
        print(f"Synced business profile into {len(changed)} HTML file(s):")
        for rel in changed:
            print(f"  {rel}")
    else:
        print("No HTML changes (already in sync).")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify HTML matches profile without writing files",
    )
    args = parser.parse_args()
    try:
        return sync_repo(check_only=args.check)
    except Exception as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
