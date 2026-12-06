"""Figures with answers known by construction, for measuring ``enhance.read_figures``.

Each figure is drawn from data (flowcharts, organisation charts, system diagrams, bar, line and pie charts, tables as
images, timelines), saved as an image and placed on a PDF page between paragraphs of text. ``truth.json`` lists the
facts of each: connections ``{from, to}`` or values ``{row, column, value}``.

    uv run --with matplotlib python research/benchmarks/figure_set.py OUT_DIR
    python research/benchmarks/figure_read_eval.py OUT_DIR
"""
import json, random, sys
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import pymupdf

OUT = Path(sys.argv[1]); OUT.mkdir(exist_ok=True)
R = random.Random(7)
items = []

def graph(name, kind, edges, horizontal=False, diamond=()):
    nodes = list(dict.fromkeys(n for a, b, *_ in edges for n in (a, b)))
    lvl = {nodes[0]: 0}; todo = [nodes[0]]   # distance from the first box, so branches sit side by side
    while todo:
        a_ = todo.pop(0)
        for x, y, *_ in edges:
            if x == a_ and y not in lvl: lvl[y] = lvl[a_] + 1; todo.append(y)
    for n in nodes: lvl.setdefault(n, 0)
    rows = {}
    for n in nodes: rows.setdefault(lvl[n], []).append(n)
    L, W = max(rows) + 1, max(len(v) for v in rows.values())
    fig, ax = plt.subplots(figsize=((3.0 * L, 1.5 * W + 1) if horizontal else (2.9 * W + 1, 1.45 * L)), dpi=110)
    pos = {}
    for l, ns in rows.items():
        for i, n in enumerate(ns):
            u, v = (i + 0.5) / len(ns), 1 - (l + 0.5) / L
            pos[n] = (1 - v, 1 - u) if horizontal else (u, v)
    bw, bh = (0.62 / L, 0.5 / W) if horizontal else (0.74 / W, 0.42 / L)
    import textwrap
    for n, (x, y) in pos.items():
        ax.add_patch(FancyBboxPatch((x - bw / 2, y - bh / 2), bw, bh, boxstyle="round,pad=0.004" if n not in diamond else "sawtooth,pad=0.004",
                                    fc="#eef3fb" if n not in diamond else "#fff4d6", ec="#33507a", lw=1.2))
        ax.text(x, y, "\n".join(textwrap.wrap(n, 20)), ha="center", va="center", fontsize=8.5)
    patches = {}
    for p_, n in zip(ax.patches, pos): patches[n] = p_
    for a, b, *lab in edges:
        (x1, y1), (x2, y2) = pos[a], pos[b]
        far = abs(lvl[a] - lvl[b]) != 1
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="-|>", color="#333", lw=1.1, patchA=patches[a], patchB=patches[b],
                    shrinkA=1, shrinkB=1, connectionstyle="arc3,rad=0.32" if far else "arc3,rad=0"))
        if lab:
            f = 0.38
            ax.text(x1 + (x2 - x1) * f, y1 + (y2 - y1) * f, lab[0], fontsize=7.5, color="#a02020", ha="center", va="center", bbox=dict(fc="white", ec="none", pad=0.6))
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
    save(fig, name, kind, "edges", [{"from": a, "to": b} for a, b, *_ in edges])

def save(fig, name, kind, form, facts, estimated=False):
    png = OUT / f"{name}.png"
    fig.savefig(png, bbox_inches="tight", pad_inches=0.08); plt.close(fig)
    doc = pymupdf.open(); page = doc.new_page(width=595, height=842)
    page.insert_text((56, 70), "Quarterly operations review", fontsize=16)
    t1 = ("This section summarises the process and results for the period. The teams reviewed the figures below with "
          "the regional leads, and the notes that follow record what was agreed. Earlier reports used a different "
          "layout, so numbers are not directly comparable with those printed before the reorganisation.")
    page.insert_textbox(pymupdf.Rect(56, 90, 539, 160), t1, fontsize=10.5)
    pm = pymupdf.Pixmap(str(png)); w, h = pm.width, pm.height
    s = min(483 / w, 470 / h); rect = pymupdf.Rect(56, 170, 56 + w * s, 170 + h * s)
    page.insert_image(rect, filename=str(png))
    page.insert_text((56, rect.y1 + 18), f"Figure 1. {kind.capitalize()} referred to in the text.", fontsize=9.5)
    t2 = ("The next review will take place after the close of the following quarter. Questions about this page go to "
          "the planning office. Appendix B lists the definitions used for every term in the figure above.")
    page.insert_textbox(pymupdf.Rect(56, rect.y1 + 34, 539, rect.y1 + 110), t2, fontsize=10.5)
    doc.save(OUT / f"{name}.pdf")
    items.append({"id": name, "kind": kind, "form": form, "facts": facts, "estimated": estimated,
                  "box": [rect.x0 / 595, rect.y0 / 842, rect.width / 595, rect.height / 842]})

# ---- flowcharts
graph("flow1", "flowchart", [("Application received", "Credit score above 680?"), ("Credit score above 680?", "Verify income documents", "Yes"),
    ("Credit score above 680?", "Request a guarantor", "No"), ("Request a guarantor", "Guarantor accepted?"), ("Guarantor accepted?", "Verify income documents", "Yes"),
    ("Guarantor accepted?", "Reject application", "No"), ("Verify income documents", "Debt ratio under 40%?"), ("Debt ratio under 40%?", "Approve loan", "Yes"),
    ("Debt ratio under 40%?", "Refer to senior underwriter", "No"), ("Refer to senior underwriter", "Approve loan", "Approved"), ("Refer to senior underwriter", "Reject application", "Declined"),
    ("Approve loan", "Send offer letter")], diamond=("Credit score above 680?", "Guarantor accepted?", "Debt ratio under 40%?"))
graph("flow2", "flowchart", [("Patient arrives with chest pain", "Record ECG within 10 minutes"), ("Record ECG within 10 minutes", "ST elevation present?"),
    ("ST elevation present?", "Activate catheter lab", "Yes"), ("ST elevation present?", "Measure troponin at 0 and 3 hours", "No"),
    ("Measure troponin at 0 and 3 hours", "Troponin raised?"), ("Troponin raised?", "Admit to cardiology ward", "Yes"), ("Troponin raised?", "Calculate risk score", "No"),
    ("Calculate risk score", "Discharge with follow-up in 72 hours", "Low"), ("Calculate risk score", "Stress test before discharge", "Intermediate"),
    ("Calculate risk score", "Admit to cardiology ward", "High"), ("Activate catheter lab", "Primary angioplasty"), ("Stress test before discharge", "Discharge with follow-up in 72 hours", "Normal")],
    diamond=("ST elevation present?", "Troponin raised?"))
graph("flow3", "flowchart", [("Ticket opened", "Classify severity"), ("Classify severity", "Page on-call engineer", "Sev 1"), ("Classify severity", "Assign to product queue", "Sev 2"),
    ("Classify severity", "Send self-help article", "Sev 3"), ("Page on-call engineer", "Mitigated within 1 hour?"), ("Mitigated within 1 hour?", "Write incident report", "Yes"),
    ("Mitigated within 1 hour?", "Escalate to director", "No"), ("Escalate to director", "Write incident report"), ("Assign to product queue", "Fix scheduled in sprint"),
    ("Send self-help article", "Customer confirms resolved?"), ("Customer confirms resolved?", "Close ticket", "Yes"), ("Customer confirms resolved?", "Assign to product queue", "No"),
    ("Fix scheduled in sprint", "Close ticket"), ("Write incident report", "Close ticket")], horizontal=True, diamond=("Mitigated within 1 hour?", "Customer confirms resolved?"))
# ---- org charts
graph("org1", "organisation chart", [("Maria Okafor, Chief Executive", "Daniel Reyes, Finance Director"), ("Maria Okafor, Chief Executive", "Priya Nair, Operations Director"),
    ("Maria Okafor, Chief Executive", "Tomas Lindqvist, Technology Director"), ("Daniel Reyes, Finance Director", "Aiko Tanaka, Controller"), ("Daniel Reyes, Finance Director", "Samuel Adeyemi, Treasury Lead"),
    ("Priya Nair, Operations Director", "Elena Petrova, Logistics Manager"), ("Priya Nair, Operations Director", "Marcus Bell, Plant Manager"), ("Tomas Lindqvist, Technology Director", "Hannah Weiss, Platform Lead"),
    ("Tomas Lindqvist, Technology Director", "Omar Haddad, Security Lead"), ("Marcus Bell, Plant Manager", "Lucia Romano, Shift Supervisor")])
graph("org2", "organisation chart", [("Board of Trustees", "Executive Dean"), ("Executive Dean", "Vice Dean, Research"), ("Executive Dean", "Vice Dean, Education"), ("Executive Dean", "Chief Administrative Officer"),
    ("Vice Dean, Research", "Office of Grants"), ("Vice Dean, Research", "Core Laboratories"), ("Vice Dean, Education", "Admissions"), ("Vice Dean, Education", "Student Affairs"),
    ("Chief Administrative Officer", "Facilities"), ("Chief Administrative Officer", "Human Resources"), ("Chief Administrative Officer", "Information Services")])
graph("org3", "organisation chart", [("Group Holdings plc", "Northern Retail Ltd"), ("Group Holdings plc", "Harbor Logistics BV"), ("Group Holdings plc", "Vale Insurance SA"),
    ("Northern Retail Ltd", "Northern Stores (Ireland) Ltd"), ("Northern Retail Ltd", "NR Online GmbH"), ("Harbor Logistics BV", "Harbor Freight Asia Pte"), ("Harbor Logistics BV", "Quay Warehousing Ltd"),
    ("Vale Insurance SA", "Vale Re (Bermuda) Ltd"), ("Harbor Freight Asia Pte", "HFA Shenzhen Co")], horizontal=True)
# ---- system diagrams
graph("arch1", "system diagram", [("Mobile app", "API gateway", "HTTPS"), ("Web client", "API gateway", "HTTPS"), ("API gateway", "Auth service", "gRPC"), ("API gateway", "Orders service", "gRPC"),
    ("Orders service", "Payments service", "REST"), ("Orders service", "Orders database", "SQL"), ("Orders service", "Event bus", "publish"), ("Event bus", "Email worker", "subscribe"),
    ("Event bus", "Analytics warehouse", "subscribe"), ("Payments service", "Card processor", "HTTPS"), ("Auth service", "User database", "SQL")], horizontal=True)
graph("arch2", "system diagram", [("Raw scans", "Deskew and crop"), ("Deskew and crop", "Layout detection"), ("Layout detection", "Text recognition"), ("Layout detection", "Table recognition"),
    ("Text recognition", "Reading order"), ("Table recognition", "Reading order"), ("Reading order", "Schema extraction"), ("Schema extraction", "Human review queue", "low confidence"),
    ("Schema extraction", "Export to ledger", "high confidence"), ("Human review queue", "Export to ledger")])
graph("arch3", "system diagram", [("Reservoir", "Intake pump station"), ("Intake pump station", "Coagulation tank"), ("Coagulation tank", "Sedimentation basin"), ("Sedimentation basin", "Sand filters"),
    ("Sedimentation basin", "Sludge thickener", "sludge"), ("Sand filters", "Chlorine contact tank"), ("Sand filters", "Backwash recovery", "backwash"), ("Backwash recovery", "Coagulation tank"),
    ("Chlorine contact tank", "Clear water reservoir"), ("Clear water reservoir", "Distribution network"), ("Sludge thickener", "Drying beds")], horizontal=True)

# ---- charts
def cells(d): return [{"row": r, "column": c, "value": v} for (r, c), v in d.items()]
for k, (cats, series, unit) in enumerate([(["North", "South", "East", "West", "Central"], ["2024", "2025"], "Revenue (USD m)"),
        (["Q1", "Q2", "Q3", "Q4"], ["Online", "Stores", "Wholesale"], "Orders (thousands)"), (["Diesel", "Petrol", "Hybrid", "Electric", "Hydrogen", "LPG"], ["Registrations"], "Vehicles")]):
    fig, ax = plt.subplots(figsize=(7.4, 4), dpi=110); d = {}
    w = 0.8 / len(series)
    for j, s in enumerate(series):
        vals = [round(R.uniform(12, 96), 1) if k < 2 else R.randint(120, 4800) for _ in cats]
        bars = ax.bar([i + j * w for i in range(len(cats))], vals, w, label=s)
        ax.bar_label(bars, fontsize=7, padding=1)
        for c, v in zip(cats, vals): d[(c, s)] = v
    ax.set_xticks([i + w * (len(series) - 1) / 2 for i in range(len(cats))]); ax.set_xticklabels(cats); ax.set_ylabel(unit)
    if len(series) > 1: ax.legend(fontsize=8)
    save(fig, f"bar{k+1}", "bar chart", "cells", cells(d))
for k, (xs, series, unit) in enumerate([(["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug"], ["Plant A", "Plant B"], "Output (tonnes)"),
        (["2019", "2020", "2021", "2022", "2023", "2024", "2025"], ["Admissions"], "Patients (thousands)"), (["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"], ["This week", "Last week", "Target"], "Calls answered (%)")]):
    fig, ax = plt.subplots(figsize=(7.4, 4), dpi=110); d = {}
    for s in series:
        vals = [R.randrange(20, 100, 5) for _ in xs]  # on grid lines, so they can be read
        ax.plot(xs, vals, marker="o", label=s)
        for c, v in zip(xs, vals): d[(c, s)] = v
    ax.set_ylim(0, 100); ax.set_yticks(range(0, 101, 10)); ax.grid(True, alpha=0.4); ax.set_ylabel(unit)
    if len(series) > 1: ax.legend(fontsize=8)
    save(fig, f"line{k+1}", "line chart without value labels", "cells", cells(d), estimated=True)
for k, (labs, title) in enumerate([(["Salaries", "Rent", "Marketing", "Software", "Travel", "Other"], "Operating costs"), (["Cardiology", "Oncology", "Orthopaedics", "Paediatrics", "Emergency"], "Admissions by department"),
        (["Solar", "Wind", "Hydro", "Gas", "Nuclear", "Coal", "Biomass"], "Generation mix")]):
    cuts = sorted(R.sample(range(4, 96), len(labs) - 1)); vals = [b - a for a, b in zip([0] + cuts, cuts + [100])]
    fig, ax = plt.subplots(figsize=(5.6, 4.2), dpi=110)
    ax.pie(vals, labels=labs, autopct=lambda p: f"{p:.0f}%", textprops={"fontsize": 8}); ax.set_title(title, fontsize=10)
    save(fig, f"pie{k+1}", "pie chart", "cells", cells({(l, title): v for l, v in zip(labs, vals)}))
# ---- tables that are images
for k, (rows, cols) in enumerate([(["Lisbon", "Nairobi", "Osaka", "Toronto", "Lima", "Perth"], ["Headcount", "Revenue", "Costs", "Margin %"]),
        (["Aspirin 75 mg", "Atorvastatin 20 mg", "Metformin 500 mg", "Lisinopril 10 mg", "Omeprazole 20 mg"], ["Units issued", "Unit cost", "Returned", "Wasted"]),
        (["Line 1", "Line 2", "Line 3", "Line 4", "Line 5", "Line 6", "Line 7"], ["Uptime %", "Units", "Rejects", "Energy kWh", "Stops"])]):
    d = {(r, c): (round(R.uniform(1, 99), 2) if "%" in c or "cost" in c else R.randint(11, 9800)) for r in rows for c in cols}
    fig, ax = plt.subplots(figsize=(7.2, 0.42 * (len(rows) + 1) + 0.3), dpi=120); ax.axis("off")
    t = ax.table(cellText=[[r] + [f"{d[(r, c)]:,}" for c in cols] for r in rows], colLabels=[""] + cols, loc="center", cellLoc="right")
    t.auto_set_font_size(False); t.set_fontsize(8.5); t.scale(1, 1.35)
    save(fig, f"imgtable{k+1}", "table printed as an image", "cells", cells(d))
# ---- timelines
M = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
for k, tasks in enumerate([["Site survey", "Permits", "Foundations", "Structure", "Fit-out", "Handover"], ["Discovery", "Design", "Build", "Pilot", "Rollout"],
        ["Protocol approval", "Recruitment", "Dosing", "Follow-up", "Data lock", "Report", "Submission"]]):
    fig, ax = plt.subplots(figsize=(7.4, 0.45 * len(tasks) + 1), dpi=110); d = {}; s = 0
    for i, t in enumerate(tasks):
        n = R.randint(1, 3); s = min(s + R.randint(0, 1), 12 - n); ax.barh(len(tasks) - i, n, left=s, height=0.55, color="#4a79b8")
        d[(t, "start month")] = M[s]; d[(t, "end month")] = M[s + n - 1]; s += n - 1 if s + n < 12 else 0
    ax.set_yticks(range(1, len(tasks) + 1)); ax.set_yticklabels(tasks[::-1], fontsize=8); ax.set_xticks([i + 0.5 for i in range(12)]); ax.set_xticklabels(M, fontsize=8)
    ax.set_xticks(range(13), minor=True); ax.grid(True, axis="x", which="minor", alpha=0.5); ax.set_xlim(0, 12); ax.tick_params(axis="x", which="major", length=0)
    save(fig, f"gantt{k+1}", "project timeline", "cells", cells(d))
json.dump(items, open(OUT / "truth.json", "w"), indent=1)
print(len(items), "figures;", sum(len(i["facts"]) for i in items), "facts")
