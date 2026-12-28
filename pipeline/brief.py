"""Build portable evidence from public fields only. No raw portal HTML or applicant data."""
from html import escape

STATES = {"triggered":"Triggered", "not_triggered":"Not triggered",
          "not_enough_data":"Not enough data to check"}
REQUESTS = (
    "The approved submission schedule and any recorded reasons for the period allowed.",
    "The bid receipt register and comparative evaluation statement, with personal details redacted.",
    "The award register for this buyer and financial year, showing tender references and award amounts.",
    "The approved estimate, price comparison statement and award approval note.",
    "The technical evaluation report and recorded reasons for disqualification, with personal details redacted.",
    "The dated corrigenda and the corresponding revisions to the submission deadline.",
)
DISCLAIMER = "Risk indicators are not proof of corruption."


def describe(d, mapped):
    heading = [f"Tender {d['tender_ref']} · OCID {d['ocid'] or 'unavailable'}",
               f"{d['state']} · {d['buyer'] or 'Buyer unavailable'} · FY {d['fiscal_year'] or 'unknown'}"]
    if d["inr"]:
        heading.append(f"Recorded INR award value: ₹{d['inr']:,.2f}")
    if d["assumption"]:
        heading.append(d["assumption"] if mapped else "Himachal method mapping disabled. Source method retained.")
    return heading


def citations(d):
    lines = []
    for r in d["evidence"]["files"]:
        row = f", row {r['line']}" if r["line"] else ""
        lines.append(f"{r['source']} · {r['file']}{row} · {r['page']}")
    return lines


def draft(d,mapped):
    requested = [REQUESTS[i] for i in d["flags"]] or [
        "The original tender notice, bid evaluation statement and award decision, where available."]
    context = []
    for i in d["flags"]:
        x = d["receipts"][i]
        context.append(f"{x['name']} — {x['formula']}. Threshold: {x['threshold']}. {x['calculation'] or x['reason']}")
    return "\n".join([
        "To the Public Information Officer", "[Verify and insert the public authority and address]",
        "", "Subject: Request for procurement records", *describe(d,mapped), "",
        "Please provide electronic copies of the following existing records, where held.",
        *[f"{i}. {q}" for i,q in enumerate(requested,1)], "",
        "Reference information from the public data", *context,
        "Some fields may be incomplete. " + DISCLAIMER,
        "The calculations above are screening observations only." if context else "No allegation is made.",
        *citations(d), "", "[Complete applicant information privately before filing]"])


def brief(d,mapped):
    parts = ['<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">',
             '<title>Paardarshi · '+escape(d["tender_ref"])+'</title>',
             """<style>@page{size:A4;margin:16mm}body{font:15px/1.52 system-ui,sans-serif;color:#153047;max-width:840px;margin:3em auto;padding:0 16px;overflow-wrap:anywhere}
             h1{font-size:1.55em}h2{font-size:1.18em;color:#086b59;border-top:1px solid #bad6d1;padding-top:12px;break-after:avoid}
             p{margin:.35em 0}article{break-inside:avoid;margin:1.2em 0}small{display:block;color:#415971}
             @media print{body{margin:0;padding:0;font-size:10pt}}</style><body><b>PAARDARSHI / PROCUREMENT EVIDENCE</b>"""]
    def add(tag, value):
        parts.append(f"<{tag}>{escape(str(value))}</{tag}>")
    add("h1",d["title"] or d["tender_ref"])
    for line in describe(d,mapped):
        add("p",line)
    add("p",DISCLAIMER)
    status = f"{len(d['flags'])} triggered" if d["flags"] else (
        "No defined risk indicators triggered" if d["tested"] else "Not enough data to check")
    add("p",f"{status} · {d['tested']} of {len(d['receipts'])} evaluated")
    for x in d["receipts"]:
        parts.append("<article>")
        add("h2",x["name"]+" · "+STATES[x["status"]])
        add("p",x["formula"]+" · "+x["threshold"])
        if x["calculation"]:
            add("p",x["calculation"])
        add("p",x["reason"])
        add("small",x["explanation"])
        rate=x["rate"]
        unit="buyer-years" if "members" in x else "tenders"
        add("small",f"State reference: {rate['hit']} triggered among {rate['tested']} evaluated {unit}.")
        for f in d["evidence"]["fields"]:
            if f["key"] in x["fields"]:
                add("small",f"{f['source']} · {f['path']} · {f['raw']} → {f['clean']}")
        parts.append("</article>")
        for bid in x.get("statuses",[]):
            add("small",f"Bid {bid['bid_number']} · {bid['status']}")
    add("h2","Source records and limitations")
    for src in citations(d):
        add("p",src)
    for x in d["evidence"]["edits"]:
        add("small",f"{x['source']} · {x['field']} · {x['raw']} → {x['clean']} · {x['reason']}")
    add("p","CivicDataLab and OCP Data Registry snapshots. Missing stages are unknown. Vendor matches are name-based. Award values are not final payments.")
    for r in d["receipts"]:
        if r.get("members"):
            add("h2","Buyer-year evidence · contributing awards")
            for a in r["members"]:
                add("small",f"{a['ref']} · {a['vendor']} · ₹{a['amount']:,.2f} · {a['path']}")
    return "\n".join(parts)+"</body></html>"
