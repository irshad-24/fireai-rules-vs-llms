"""Offline interactive review. No inference calls or credentials needed."""

from html import escape
import json
import pandas as pd
import streamlit as st
from project_a.tax import solve
from project_a.intake import read_profile
from program_replay import reviewed, totals
from project_b.quality import prepare, inject, hybrid, names
from project_b.alerts import explain
from verify_official import verify

st.set_page_config(page_title="Fire AI • Rules vs LLMs", layout="wide")
st.html(
    """<style>
.block-container{max-width:1230px;padding-top:5.5rem;padding-bottom:3rem}
.hero{background:#102b42;color:white;border-radius:17px;padding:24px 28px;display:flex;align-items:center;justify-content:space-between;gap:14px;flex-wrap:wrap}
.hero b{font-size:clamp(24px,3vw,34px);letter-spacing:-1px}
.tag{color:#87e6d0;font-weight:650;letter-spacing:2px;font-size:11px;margin-bottom:5px}
.badge{border:1px solid #426175;border-radius:25px;padding:7px 14px;font-size:13px;color:#cbebe5}
[data-testid=stMetric]{background:white;padding:15px 18px;border:1px solid #dbe4eb;border-radius:13px}
[data-testid=stMetricValue]{font-weight:650;font-size:clamp(20px,2.2vw,31px);letter-spacing:-.6px}
.panel{border-radius:14px;border:1px solid #dbe4eb;background:white;padding:18px 22px;margin-bottom:5px}
.line{display:flex;justify-content:space-between;gap:15px;font-size:14px;margin:8px 0}
.track{height:12px;background:#edf1f5;border-radius:6px;margin-bottom:15px;overflow:hidden}
.track div{height:100%;border-radius:6px}
.note{background:#ddf4ed;color:#075748;padding:13px 19px;border-radius:10px}
</style>
<div class="hero"><div><div class="tag">FIRE AI &nbsp; / &nbsp; ENGINEERING REVIEW</div><b>Rules vs LLMs</b></div>
<div class="badge">● &nbsp; Offline &nbsp; · &nbsp; Recorded Gemini trials</div></div>"""
)


def money(v):
    a = f"{abs(v):.2f}"
    n, frac = a.split(".")
    groups = []
    if len(n) > 3:
        groups = [n[-3:]]
        n = n[:-3]
        while len(n) > 2:
            groups.insert(0, n[-2:])
            n = n[:-2]
    return (
        ("−" if v < 0 else "")
        + "₹"
        + ",".join([n] + groups)
        + ("" if frac == "00" else "." + frac)
    )


def bars(title, rows, cap=None):
    cap = cap or max([abs(v) for _, v, _, _ in rows] + [1])
    html = '<div class="panel"><b>' + escape(title) + "</b>"
    for label, value, display, color in rows:
        html += f'<div class="line"><span>{escape(label)}</span><b>{escape(display)}</b></div><div class="track"><div style="background:{color};width:{100*abs(value)/cap:.3f}%"></div></div>'
    st.html(html + "</div>")


green, blue, amber = "#008371", "#426dac", "#c77823"


def metrics(items):
    for c, (k, v) in zip(st.columns(len(items)), items):
        c.metric(k, v)


def table(rows):
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")


def csv(name):
    return pd.read_csv(name + ".csv")


def preset():
    st.session_state.description = examples[st.session_state.preset]
    st.session_state.approved = False
    st.session_state.extra = ""


def restart():
    st.session_state.preset = "My own profile"
    preset()


def changed():
    st.session_state.approved = False
    st.session_state.preset = "My own profile"
    st.session_state.extra = ""


def supplement():
    extra = st.session_state.extra.strip()
    if extra:
        st.session_state.description += " " + extra
        changed()


examples = {
    "My own profile": "",
    "Deductions": "Age 30 resident salary 15 lakh 80C 1.5 lakh NPS 50k no other deductions",
    "Hinglish": "Meri umar 26 hai, resident, meri tankhwa 12.5 lakh, koi deduction nahi",
    "HRA": "Age 38 resident salary 18 lakh basic 6 lakh hra 3 lakh rent 240000 metro no other deductions",
    "Missing details": "Resident age 35 salary 15 lakh 80C 1 lakh and 80D 25000 no other deductions",
    "Conflicting salary": "Resident age 35 salary 15 lakh no deductions 12 lakh",
}
labels = [
    "Column rename",
    "Type change",
    "Date format",
    "Swapped coordinates",
    "Exact duplicate",
    "Near duplicate",
    "Agency null spike",
    "Reversed dates",
    "ZIP and borough",
    "Complaint and descriptor",
    "Status contradiction",
    "Personal data",
]


@st.cache_data
def dataset():
    return prepare(write_profile=False)


salary, quality, bench, design = st.tabs(
    ["Salary calculator", "NYC 311 checks", "Benchmark results", "Design decisions"]
)
with salary:
    c, d = st.columns([1, 2])
    with c:
        fy = st.radio(
            "Financial year",
            [2024, 2025],
            format_func=lambda y: f"{y}–{str(y+1)[2:]}",
            horizontal=True,
        )
    with d:
        st.selectbox(
            "Optional interview examples",
            list(examples),
            key="preset",
            on_change=preset,
        )
    if "description" not in st.session_state:
        st.session_state.description = ""
    q = st.text_area(
        "Describe your salary in your own words",
        key="description",
        height=105,
        on_change=changed,
        placeholder="I am 32 years old, an Indian resident. I earn ₹18 lakh annually and invest ₹1.2 lakh under 80C. No other deductions.",
    )
    st.caption(
        "English or Hinglish • Annual INR amounts • Resident salary only • Your text stays in this local app. Omit names, IDs and account numbers."
    )
    st.button("Clear profile", on_click=restart)
    x = read_profile(q)
    if not q.strip():
        st.markdown(
            "**Start with your age, residency and annual gross salary.** Include any deductions or say “no deductions”. You can also load and edit an example above."
        )
    elif "ask" in x:
        st.info(x["ask"])
        st.caption(
            "Edit the description above to correct conflicting figures. For missing facts, add them below."
        )
        with st.form("followup"):
            st.text_input(
                "Add missing details",
                key="extra",
                placeholder="For example, age 32, resident, no deductions",
            )
            st.form_submit_button("Add details and check again", on_click=supplement)
    else:
        st.markdown("**Review the extracted profile**")
        st.caption(
            "Edit your description to correct these fields. Only the listed claims will be used."
        )
        st.dataframe(
            pd.DataFrame([x]).rename(
                columns={
                    "salary": "Salary ₹",
                    "age": "Age",
                    "c80": "80C ₹",
                    "nps": "NPS ₹",
                    "hra": "HRA ₹",
                    "basic": "Basic ₹",
                    "rent": "Rent ₹",
                    "health": "Health ₹",
                    "interest": "Interest ₹",
                    "parents": "Parents ₹",
                }
            ),
            hide_index=True,
            width="stretch",
        )
        with st.expander("Structured input • JSON"):
            st.json(x)
        if st.checkbox(
            "I confirm these annual amounts and all applicable claims. Calculate both regimes.",
            key="approved",
        ):
            try:
                r = solve(x, fy)
                old, new = r["old"]["288B"], r["new"]["288B"]
                metrics(
                    [
                        ("Old regime", money(old)),
                        ("New regime", money(new)),
                        ("Annual saving", money(r["saving"])),
                    ]
                )
                verdict = (
                    "Both regimes have the same liability."
                    if old == new
                    else f"The <b>{r['choice']} regime</b> saves <b>{money(r['saving'])}</b> for this profile."
                )
                st.html('<div class="note">' + verdict + "</div>")
                c, d = st.columns(2)
                with c:
                    bars(
                        "Final liability including cess",
                        [
                            ("Old regime", old, money(old), blue),
                            ("New regime", new, money(new), green),
                        ],
                    )
                with d:
                    names_map = {
                        "salary": "Gross salary",
                        "age": "Age",
                        "c80": "Section 80C",
                        "nps": "Additional NPS",
                        "hra": "HRA received",
                        "basic": "Eligible basic salary",
                        "metro": "Metro",
                        "parents": "Parents’ insurance",
                        "health": "Health insurance",
                        "interest": "Home loan interest",
                        "senior_parent": "Senior parent",
                        "senior_spouse": "Senior spouse",
                    }
                    st.html(
                        '<div class="panel"><b>Check extracted details</b>'
                        + "".join(
                            f'<div class="line"><span>{names_map.get(k,k.title())}</span><b>{str(v) if k=="age" or isinstance(v,bool) else money(v)}</b></div>'
                            for k, v in x.items()
                        )
                        + "</div>"
                    )
                st.caption(
                    "Unlisted claims default to zero. Confirm the extracted details before interpreting the result."
                )
                with st.expander("Calculation by clause and marginal band"):
                    rows = []
                    for k in [
                        "gross salary",
                        *r["old"]["deductions"],
                        "288A",
                        "before rebate",
                        "87A",
                        "after rebate",
                        "Finance Act surcharge",
                        "marginal relief",
                        "HEC",
                        "rounding adjustment",
                        "288B",
                    ]:
                        row = {
                            "Component": {
                                "288A": "Taxable income · §288A",
                                "288B": "Final liability · §288B",
                                "87A": "Rebate · §87A",
                                "HEC": "Health and education cess",
                            }.get(k, k.capitalize() if k.islower() else k)
                        }
                        for reg in ("old", "new"):
                            val = r[reg].get(k, r[reg]["deductions"].get(k))
                            row[reg.title()] = money(val) if val is not None else "—"
                        rows.append(row)
                    table(rows)
                    table(
                        [
                            {
                                "Regime": reg.title(),
                                "Above": money(v["above"]),
                                "Rate": str(v["rate percent"]) + "%",
                                "Tax": money(v["charge"]),
                            }
                            for reg in ("old", "new")
                            for v in r[reg]["tax per marginal band"]
                        ]
                    )
                    if totals(reviewed(fy)(x)) != totals(r):
                        st.error("The two engines disagree. Review this profile before using the totals.")
                    else:
                        st.success(
                            "Both totals match the reviewed Gemini program executed locally by a separate interpreter."
                        )
            except ValueError as e:
                st.warning(str(e))
    st.caption(
        f"External check • {verify()} salary-only profiles matched both recorded AY 2025–26 totals. This check covers the first financial year only."
    )
with quality:
    st.subheader("Inspect a data-quality incident")
    c, d = st.columns([2, 1])
    with c:
        k = st.selectbox("Issue to inject", labels, index=7)
    with d:
        rate = st.slider("Affected rows (%)", 1, 15, 5, disabled=k in labels[:2])
    i = labels.index(k)
    t, base = dataset()
    dirty, y = inject(base, i, rate / 100)
    mask = hybrid(dirty, t)[names[i]]
    metrics(
        [
            ("Injected", f"{sum(y):,}"),
            ("Detected", f"{mask[y].sum():,}"),
            ("Missed", int((~mask[y]).sum())),
            ("Other rows flagged", int(mask[~y].sum())),
        ]
    )
    st.caption(
        "1,000 held-out records. Structural changes affect the whole batch. Actual injection counts can differ from the target."
    )
    example = next((a for a in explain(dirty, t) if a["problem"] == names[i]), None)
    if example:
        st.warning(
            f"{example['severity'].upper()} · {example['reason']} — {example['action']}"
        )
    st.subheader("Before and after injection")
    fields = [
        "descriptor",
        "latitude",
        "created_date",
        "latitude",
        "unique_key",
        "descriptor",
        "descriptor",
        "closed_date",
        "borough",
        "descriptor",
        "resolution_description",
        "resolution_description",
    ]

    def sample(df, j):
        if i == 0:
            return "descriptor" if "descriptor" in df else "detail"
        if i == 1:
            return str(df.latitude.dtype)
        if i == 11:
            return (
                "Original text hidden" if df is base else "Synthetic contact appended"
            )
        return str(df.at[j, fields[i]])[:100]

    table(
        [
            {
                "Row": int(j),
                "Original": sample(base, j),
                "Modified": sample(dirty, j),
                "Result": "Detected" if mask[j] else "Missed",
            }
            for j in dirty.index[y][:10]
        ]
    )
    st.caption(
        "Up to ten injected rows shown. The results below use the original fixed benchmark, independent of the slider."
    )
with bench:
    f = csv("analysis/tax_scored").query("trial==0")
    a = csv("analysis/followup_a")
    b = csv("analysis/expanded")
    st.subheader("Tax accuracy and repeatability")
    metrics(
        [
            ("Rule pairs correct", f"{csv('evidence/cases').exact.sum()} / {len(f)}"),
            ("Direct Gemini pairs correct", f"{f.both.sum()} / {len(f)}"),
            ("Repeat pairs correct", f"{a.exact.sum()} / {len(a)}"),
        ]
    )
    st.write(
        "All 40 follow-up positions stayed consistent for ten trials. Every pair differed from the reference in at least one regime."
    )
    ex = f[(f.year == 2024) & (f["index"] == 380)].iloc[0]
    with st.expander("Inspect a repeatable mistake • FY 2024–25"):
        table(
            [
                {
                    "Regime": k.title(),
                    "Reference": money(ex["expected_" + k]),
                    "Direct Gemini": money(ex[k]),
                }
                for k in ["old", "new"]
            ]
        )
        st.text(ex.trace)
    st.subheader("Detection on matched batches")
    choice = st.selectbox("Compare a check", ["All checks"] + labels)
    if choice != "All checks":
        b = b[b.problem == names[labels.index(choice)]]
    mean = b.groupby("method").mean(numeric_only=True)
    c, d = st.columns(2)
    for col, title, key in [
        (c, "Detection • higher is better", "recall"),
        (d, "Control alarms • lower is better", "control_alarm"),
    ]:
        with col:
            bars(
                title,
                [
                    (label, mean.at[m, key], f"{mean.at[m,key]:.2%}", color)
                    for m, label, color in [
                        ("rules", "Rules", green),
                        ("stats", "Statistics", blue),
                        ("Gemini", "Gemini", amber),
                    ]
                ],
                1,
            )
    st.caption(
        "Three seeds, 102 matched batches of 20 rows per method. Overall values average the 12 checks equally. Unchanged records may contain real issues."
    )
    st.subheader("Runtime and cost assumptions")
    calls = f.groupby(["year", f["index"] // 20]).seconds.sum()
    c, d = st.columns(2)
    with c:
        price = st.number_input(
            "Assumed USD per million prompt tokens", min_value=0.0, value=0.0, step=0.1
        )
    with d:
        output = st.number_input(
            "Assumed USD per million remaining tokens",
            min_value=0.0,
            value=0.0,
            step=0.1,
        )
    tokens = csv("analysis/token_split")
    for_a = tokens.experiment.isin(["2024", "2025"])

    def estimate(z, n):
        return (
            n
            * (price * z.prompt.sum() + output * z.non_prompt.sum())
            / z.units.sum()
            / 1e6
        )

    metrics(
        [
            ("Gemini tax batch · median", f"{calls.median():.2f} s"),
            ("Per 1,000 tax cases", f"${estimate(tokens[for_a],1000):,.3f}"),
            ("Expanded mix · per million row-checks", f"${estimate(csv('analysis/expanded_usage'),1000000):,.2f}"),
        ]
    )
    st.caption(
        "Zero defaults model free-tier API fees. Prices are scenarios. Excludes compute, quota limits and retries. The local paths use no runtime API calls."
    )
with design:
    st.subheader("Where the model belongs")
    for heading, detail in [
        (
            "01   Confirm salary inputs",
            "Rules extract labelled fields and request clarification. Review the annual amounts before calculating.",
        ),
        (
            "02   Review annual policy changes",
            "Gemini drafts both regimes using a restricted set of instructions. Validate against approved rules and regression cases before activation.",
        ),
        (
            "03   Calculate and explain",
            "Python applies deductions, thresholds and rounding. Compare both final totals and show the calculation by clause.",
        ),
        (
            "04   Check incoming data",
            "Stop on structural failures, measure null rates by agency and flag row-level issues. Keep uncertain cases for human review.",
        ),
    ]:
        st.html(
            f'<div class="panel"><b>{heading}</b><div style="margin-top:6px">{detail}</div></div>'
        )
    with st.expander("Full decision matrix"):
        from pathlib import Path

        st.markdown(Path("DECISION_MATRIX.md").read_text(encoding="utf8"))
