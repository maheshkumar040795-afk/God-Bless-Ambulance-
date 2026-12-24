"""Pages for the states outside Tamil Nadu (Kerala, Karnataka, Andhra Pradesh, Telangana).

Data: tools/states/<state-slug>.json  ->  {district: [area, area, ...]}
Writes:
  /<state>/                       state hub (all districts)
  /<state>/<district>/            one page per district (all its areas)
  /<state>/<district>/<area>/     one page per area / town
Called from build_pages.build(); `B` is the build_pages module (shared template and helpers).
"""
import json
import os
import re
import shutil
from urllib.parse import quote

STATES = [
    ("kerala", "Kerala"),
    ("karnataka", "Karnataka"),
    ("andhra-pradesh", "Andhra Pradesh"),
    ("telangana", "Telangana"),
]

# nearest big hospital city for specialist care, per district (state default first)
REFERRAL = {
    "Kerala": ("Kochi", {
        "Thiruvananthapuram": "Thiruvananthapuram", "Kollam": "Thiruvananthapuram", "Pathanamthitta": "Thiruvananthapuram",
        "Malappuram": "Kozhikode", "Kozhikode": "Kozhikode", "Wayanad": "Kozhikode", "Kannur": "Kozhikode",
        "Kasaragod": "Mangaluru", "Palakkad": "Coimbatore"}),
    "Karnataka": ("Bengaluru", {
        "Dakshina Kannada": "Mangaluru", "Udupi": "Mangaluru", "Kodagu": "Mysuru", "Mysuru": "Bengaluru",
        "Mandya": "Mysuru", "Chamarajanagar": "Mysuru", "Hassan": "Bengaluru",
        "Belagavi": "Hubballi", "Dharwad": "Hubballi", "Gadag": "Hubballi", "Haveri": "Hubballi", "Bagalkote": "Hubballi",
        "Vijayapura": "Hubballi", "Uttara Kannada": "Hubballi", "Kalaburagi": "Kalaburagi", "Bidar": "Hyderabad",
        "Yadgir": "Kalaburagi", "Raichur": "Kalaburagi", "Koppal": "Hubballi", "Ballari": "Bengaluru",
        "Vijayanagara": "Hubballi"}),
    "Andhra Pradesh": ("Vijayawada", {
        "Srikakulam": "Visakhapatnam", "Vizianagaram": "Visakhapatnam", "Parvathipuram Manyam": "Visakhapatnam",
        "Alluri Sitharama Raju": "Visakhapatnam", "Anakapalli": "Visakhapatnam", "Visakhapatnam": "Visakhapatnam",
        "Kakinada": "Rajamahendravaram", "East Godavari": "Rajamahendravaram", "Dr. B. R. Ambedkar Konaseema": "Rajamahendravaram",
        "Polavaram": "Rajamahendravaram", "Sri Potti Sriramulu Nellore": "Chennai", "Tirupati": "Tirupati",
        "Chittoor": "Vellore", "Annamayya": "Tirupati", "Kurnool": "Kurnool", "Nandyal": "Kurnool",
        "Anantapur": "Bengaluru", "Sri Sathya Sai": "Bengaluru", "Prakasam": "Vijayawada", "Markapuram": "Vijayawada"}),
    "Telangana": ("Hyderabad", {}),
}

SHORT = {"Dr. B. R. Ambedkar Konaseema": "Konaseema", "Sri Potti Sriramulu Nellore": "Nellore",
         "Kumuram Bheem Asifabad": "Asifabad", "Jayashankar Bhupalpally": "Bhupalpally"}

STATE_CSS = (".dg{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:12px}"
             ".dg a{display:block;text-decoration:none;border:1px solid #e2e8f0;border-radius:12px;padding:12px 14px;background:#fff}"
             ".dg b{display:block;color:#1a2340}.dg small{color:#718096;font-size:13px}")


def clean(t):
    return re.sub(r"\s*\(.*?\)", "", t).strip()


def alt_name(t):
    m = re.search(r"\((.*?)\)", t)
    return m.group(1) if m else ""


def build_states(B, urls):
    root = B.ROOT
    data = {}
    for sdir, sname in STATES:
        path = os.path.join(root, "tools", "states", sdir + ".json")
        if not os.path.exists(path):
            continue
        with open(path, encoding="utf-8") as f:
            data[(sdir, sname)] = json.load(f)
        shutil.rmtree(os.path.join(root, sdir), ignore_errors=True)

    esc, PHONE, PHONE_DISPLAY, WA = B.esc, B.PHONE, B.PHONE_DISPLAY, B.WA
    summary = []

    def hero(h1, intro, wa_text):
        return (f'<section class="hero"><h1>{esc(h1)}</h1><p>{esc(intro)}</p>'
                f'<div class="acts"><a class="btn ghost" href="tel:{PHONE}">&#128222; Call {PHONE_DISPLAY}</a>'
                f'<a class="btn green" href="https://wa.me/{WA}?text={quote(wa_text)}">WhatsApp</a>'
                f'<a class="btn ghost" href="/#booking">Book online</a></div></section>')

    for (sdir, sname), dists in data.items():
        ref_default, ref_map = REFERRAL.get(sname, ("Chennai", {}))
        dist_url = {d: "/%s/%s/" % (sdir, B.slug(d)) for d in dists}
        area_urls = {}
        for d, areas in dists.items():
            used = set()
            lst = []
            for a in areas:
                s = B.slug(clean(a))
                if s == B.slug(d) or s == B.slug(SHORT.get(d, d)) or s in used:
                    continue  # the district page itself covers its headquarters town
                used.add(s)
                lst.append((a, dist_url[d] + s + "/"))
            area_urls[d] = lst
        n_areas = sum(len(v) for v in area_urls.values())
        summary.append((sdir, sname, dist_url, area_urls))

        # ---- area pages
        for d, lst in area_urls.items():
            dshort = SHORT.get(d, d)
            ref = ref_map.get(d, ref_default)
            dlabel = "%s district" % dshort
            chips_all = [(clean(a), u) for a, u in lst]
            for a, path in lst:
                tname = clean(a)
                alt = alt_name(a)
                place = "%s, %s" % (tname, dshort)
                title = "Ambulance Service in %s, %s | 24/7 | God Bless" % (tname, dshort)
                if len(title) > 75:
                    title = "Ambulance Service in %s, %s | God Bless" % (tname, dshort)
                desc = ("God Bless Ambulance %s%s: 24/7 ICU, ALS, BLS and freezer box ambulances in %s, %s. "
                        "Transfers to %s, Chennai and any city. Call %s."
                        % (tname, " (%s)" % alt if alt else "", dlabel, sname, ref, PHONE_DISPLAY))
                intro = B.pick(sdir + d + a, [
                    "Need an ambulance in %s? God Bless Ambulance arranges ICU, ALS and BLS ambulances for %s and the rest of %s, %s, day and night, with transfers to hospitals in %s and Chennai." % (tname, tname, dlabel, sname, ref),
                    "God Bless Ambulance covers %s in %s, %s. Call once for an emergency pickup, a discharge or a long-distance transfer to %s, Chennai or any other city." % (tname, dlabel, sname, ref),
                    "From %s to the nearest hospital, or to a specialist hospital in %s or Chennai, God Bless Ambulance runs 24/7 with trained staff and oxygen on board." % (tname, ref),
                ])
                facts = ['<li><b>Area</b>%s%s</li>' % (esc(tname), (" (also called %s)" % esc(alt)) if alt else ""),
                         '<li><b>District</b><a href="%s">%s</a></li>' % (esc(dist_url[d]), esc(dlabel)),
                         '<li><b>State</b><a href="/%s/">%s</a></li>' % (sdir, esc(sname)),
                         '<li><b>Nearest major hospital city</b>%s</li>' % esc(ref),
                         '<li><b>Availability</b>24 hours, 7 days a week</li>']
                others = "".join('<a href="%s">%s</a>' % (esc(u), esc(t)) for t, u in chips_all if u != path)
                faqs = [
                    ("How do I book an ambulance in %s?" % tname,
                     "Call %s or WhatsApp us with the pickup address in %s. We confirm the ambulance type and arrange the nearest available vehicle." % (PHONE_DISPLAY, tname)),
                    ("Can you take a patient from %s to %s or Chennai?" % (tname, ref),
                     "Yes. We do long-distance and hospital-to-hospital transfers from %s to %s, Chennai and other cities, including ICU transfers with a ventilator." % (tname, ref)),
                    ("Do you have a freezer box ambulance in %s?" % tname,
                     "Yes. Mortuary vans with a freezer box can be arranged for %s and the rest of %s." % (tname, dlabel)),
                    ("Is the ambulance service in %s available at night?" % tname,
                     "Yes. God Bless Ambulance works 24 hours a day, including nights, Sundays and holidays."),
                ]
                crumbs = [("Home", "/"), (sname, "/%s/" % sdir), (dshort, dist_url[d]), (tname, None)]
                body = (hero("Ambulance Service in %s" % place, intro, "I need an ambulance in %s, %s, %s" % (tname, dlabel, sname))
                        + f'<section class="card"><h2>God Bless Ambulance {esc(tname)}</h2><ul class="facts">{"".join(facts)}</ul></section>'
                        + B.services_html(tname)
                        + B.map_block("%s, %s, %s" % (tname, dshort, sname), "%s on the map" % tname)
                        + (f'<section class="card"><h2>Other areas we serve in {esc(dlabel)}</h2><div class="chips">{others}</div></section>' if others else "")
                        + B.faq_html(faqs))
                ld = [B.business_ld(place, sname), B.crumb_ld(crumbs), B.faq_ld(faqs)]
                B.write(path, B.page(path, title, desc, body, ld, crumbs, "Hello, I need an ambulance in %s, %s." % (tname, dlabel)))
                urls.append((B.SITE + path, "0.6"))

        # ---- district pages
        for d, lst in area_urls.items():
            dshort = SHORT.get(d, d)
            ref = ref_map.get(d, ref_default)
            path = dist_url[d]
            title = "Ambulance Service in %s, %s | 24/7 ICU Ambulance | God Bless" % (dshort, sname)
            if len(title) > 80:
                title = "Ambulance Service in %s | 24/7 | God Bless" % dshort
            desc = ("God Bless Ambulance %s: 24/7 ICU, ALS, BLS and freezer box ambulances across %s district, %s%s. Call %s."
                    % (dshort, dshort, sname, (", %d areas covered" % len(lst)) if lst else "", PHONE_DISPLAY))
            intro = B.pick(sdir + d, [
                "God Bless Ambulance serves every town and village in %s district, %s. ICU, ALS and BLS ambulances for emergencies, discharges and long-distance transfers to %s and Chennai." % (dshort, sname, ref),
                "Need an ambulance in %s? Call God Bless Ambulance any time. We arrange ICU, basic and freezer box ambulances across %s district and transfer patients to %s, Chennai or any city." % (dshort, dshort, ref),
            ])
            chips = "".join('<a href="%s">%s</a>' % (esc(u), esc(clean(a))) for a, u in lst)
            other_d = "".join('<a href="%s">%s</a>' % (esc(u), esc(SHORT.get(x, x))) for x, u in dist_url.items() if x != d)
            faqs = [
                ("How do I book an ambulance in %s?" % dshort,
                 "Call %s or WhatsApp us with the pickup address anywhere in %s district." % (PHONE_DISPLAY, dshort)),
                ("Do you have ICU ambulances in %s?" % dshort,
                 "Yes. ICU ambulances with ventilator and cardiac monitor, as well as ALS, BLS and freezer box ambulances, can be arranged for %s district." % dshort),
                ("Can you shift a patient from %s to Chennai or %s?" % (dshort, ref),
                 "Yes. We handle long-distance and inter-state transfers from %s to %s, Chennai, Bengaluru, Hyderabad and other cities." % (dshort, ref)),
            ]
            crumbs = [("Home", "/"), (sname, "/%s/" % sdir), (dshort, None)]
            body = (hero("Ambulance Service in %s, %s" % (dshort, sname), intro, "I need an ambulance in %s district, %s" % (dshort, sname))
                    + (f'<section class="card"><h2>Areas we serve in {esc(dshort)} district</h2><div class="chips">{chips}</div></section>' if chips else "")
                    + B.services_html(dshort)
                    + B.map_block("%s district, %s" % (dshort, sname), "%s on the map" % dshort)
                    + f'<section class="card"><h2>Other districts in {esc(sname)}</h2><div class="chips">{other_d}</div></section>'
                    + B.faq_html(faqs))
            ld = [B.business_ld(dshort, sname), B.crumb_ld(crumbs), B.faq_ld(faqs)]
            B.write(path, B.page(path, title, desc, body, ld, crumbs, "Hello, I need an ambulance in %s district, %s." % (dshort, sname)))
            urls.append((B.SITE + path, "0.8"))

        # ---- state hub
        path = "/%s/" % sdir
        cards = "".join('<a href="%s"><b>%s</b><small>%s</small></a>' % (
            esc(dist_url[d]), esc(SHORT.get(d, d)),
            esc(", ".join(clean(a) for a, _ in area_urls[d][:4]) or "District headquarters")) for d in dists)
        crumbs = [("Home", "/"), (sname, None)]
        title = "Ambulance Service in %s | 24/7 ICU Ambulance | God Bless Ambulance" % sname
        desc = ("God Bless Ambulance %s: 24/7 ICU, ALS and BLS ambulances in all %d districts and %d+ towns of %s. Call %s."
                % (sname, len(dists), n_areas // 10 * 10, sname, PHONE_DISPLAY))
        body = (hero("Ambulance Service Across %s" % sname,
                     "Choose your district to see the towns and areas we cover in %s. ICU, ALS, BLS and freezer box ambulances, local and long-distance, 24/7." % sname,
                     "I need an ambulance in %s" % sname)
                + f'<style>{STATE_CSS}</style><section class="card"><h2>{len(dists)} districts in {esc(sname)}</h2><div class="dg">{cards}</div></section>'
                + B.services_html(sname))
        B.write(path, B.page(path, title, desc, body, [B.crumb_ld(crumbs)], crumbs, "Hello, I need an ambulance in %s." % sname))
        urls.append((B.SITE + path, "0.9"))
    return summary
