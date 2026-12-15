"""EnergyQuant. Launch from repository root."""

import datetime as dt

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from sklearn.calibration import calibration_curve
from sklearn.metrics import precision_recall_curve, roc_curve

from energy_ml.agents.research import Query, ask
from energy_ml.api import service as s

st.set_page_config(page_title="EnergyQuant • DE-LU", page_icon="⚡", layout="wide")
st.markdown(
    """<style>
[data-testid=stSidebar]{background:#0d2334;border-right:1px solid #244455}
[data-testid=stSidebar] *{color:#e2eef5}
[data-testid=stSidebar] input{color:#9bdccc}
.block-container{padding-top:2.8rem;max-width:1590px}
[data-testid=stMetric]{border:1px solid #284054;background:#112536;padding:15px;border-radius:12px}
[data-testid=stMetricValue]{font-weight:650;font-size:1.65rem}
h1,h2,h3{letter-spacing:-.04em}
.eyebrow{color:#61d8bb;font-weight:600;font-size:12px;letter-spacing:2px}
</style>""",
    unsafe_allow_html=True,
)
pages = [
    "Market overview",
    "Fundamentals",
    "Price forecasts",
    "Probability",
    "Event risk",
    "Flexible load",
    "Research lab",
    "Research assistant",
]
with st.sidebar:
    st.markdown("## ⚡ EnergyQuant")
    st.caption(
        "European Electricity Market Forecasting and Quantitative Research System"
    )
    page = st.radio("Workspace", pages, label_visibility="collapsed")
    st.divider()
    try:
        meta = s.metadata()
    except (s.Unavailable, FileNotFoundError) as e:
        st.error(str(e))
        st.stop()
    first, last = [dt.date.fromisoformat(meta[k]) for k in ("start", "end")]
    day = st.date_input(
        "Berlin delivery date",
        dt.date(2025, 5, 11) if s.MODE == "replay" else first,
        min_value=first,
        max_value=last,
        key="delivery",
    )
    st.caption(f"{first} — {last} · {meta['hours']:,} hours")
    st.caption("Shadow forecasts unavailable • publication times unverified")
if not day:
    st.stop()
f = s.window(day)
f.index = f.index.tz_convert("Europe/Berlin").strftime("%H:%M %Z")
st.markdown(
    f'<div class="eyebrow">DE–LU　 /　 {day:%d %b %Y}　 /　 {"HISTORICAL REPLAY" if s.MODE == "replay" else "SYNTHETIC DEMO"}</div>',
    unsafe_allow_html=True,
)
st.title(page)
if s.MODE == "demo":
    st.warning(
        "Synthetic hourly examples. Separate research tables show measured historical results only."
    )
else:
    st.caption(
        "Verified archive  •  German fundamentals and DE-LU prices  •  Historical simulation at 11:00 Berlin D−1  •  No live signals"
    )
colors = [
    "#55dfbd",
    "#ffbc68",
    "#80afff",
    "#df90ed",
    "#ff7781",
    "#80d7f4",
    "#b1d485",
    "#d6ced9",
]


def cards(kvs):
    for col, (name, value) in zip(st.columns(len(kvs)), kvs):
        col.metric(name, value)


def show(df):
    st.dataframe(df, width="stretch", hide_index=True)


def plot(data, title, unit, kind="line", x="Berlin delivery hour", key=None):
    fig = go.Figure()
    for i, k in enumerate(data):
        if kind == "bar":
            fig.add_bar(
                x=data.index, y=data[k], name=str(k), marker_color=colors[i % 8]
            )
        else:
            fig.add_scatter(
                x=data.index,
                y=data[k],
                name=str(k),
                line={"width": 2.4, "color": colors[i % 8]},
            )
    draw(fig, title, unit, x, key)


def draw(fig, title, unit, x="Berlin delivery hour", key=None):
    fig.update_layout(
        title=title,
        height=355,
        hovermode="x unified",
        margin={"l": 64, "r": 24, "t": 52, "b": 28},
        legend={"orientation": "h", "y": -0.32},
        yaxis_title=unit,
        xaxis_title=x,
        plot_bgcolor="#0e2030",
        paper_bgcolor="#0e2030",
        font_color="#dbe9f5",
    )
    fig.update_yaxes(gridcolor="#233b4d", automargin=True)
    fig.update_xaxes(automargin=True)
    st.plotly_chart(fig, width="stretch", theme=None, key=key)


def research():
    st.divider()
    st.subheader("Measured research · 2025")


metrics = s.table("metrics")
reg = s.table("regimes")
if page == pages[0]:
    cards(
        [
            ("Mean price · €/MWh", f"{f.price.mean():.2f}"),
            ("Peak load · GW", f"{f.load.max() / 1000:.1f}"),
            ("Wind + solar share", f"{f.penetration.mean():.1%}"),
            ("Negative hours", f"{(f.price < 0).mean():.1%}"),
        ]
    )
    plot(
        f[["price", "P03_36m"]].rename(
            columns={"price": "Day-ahead price", "P03_36m": "Frozen P03"}
        ),
        "Day-ahead auction",
        "€/MWh",
    )
    a, b = st.columns(2)
    with a:
        plot(f[["load", "residual"]] / 1000, "Demand and residual load", "GW")
    with b:
        plot(f[["wind", "solar"]] / 1000, "Renewable supply", "GW", "bar")
elif page == pages[1]:
    st.info(
        "A uses historical inputs. B uses oracle ERA5. C uses a GFS proxy. Operator publication times remain unverified."
    )
    k = st.selectbox("German target", ["load", "wind", "solar"])
    cols = [t + "_" + k for t in "ABC"] + [k + "_da"]
    plot(f[[k] + cols], "Observed and predicted output", "MW")
    e = f[cols].sub(f[k], axis=0)
    e.index = f.horizon
    plot(e, "Signed errors", "MW", x="Elapsed horizon · h")
    research()
    show(metrics[metrics.target == k])
    show(reg[(reg.target == k) & (reg.dimension == "season")])
elif page == pages[2]:
    st.info(
        "P03_36m is the frozen champion. Secondary P09 scored better on this holdout. Its comparison also changes the training window."
    )
    plot(
        f[["price", "P03_36m", "price_day1", "price_day7", "P03_lgb", "P09_lgb"]],
        "Price and benchmarks",
        "€/MWh",
    )
    plot(
        (f.P03_36m - f.price).to_frame("P03 error"),
        "Forecast minus price",
        "€/MWh",
        "bar",
    )
    research()
    show(metrics[metrics.target == "price"])
    subset = reg[reg.model == "P03_36m"]
    dim = st.selectbox(
        "Breakdown",
        [
            "month",
            "actual_residual",
            "actual_penetration",
            "price_std24",
            "negative",
            "horizon",
        ],
    )
    show(subset[subset.dimension == dim])
    st.subheader("Development · P03 attribution and ablations")
    show(s.table("importance").rename(columns={"Unnamed: 0": "feature"}).head(15))
    show(s.table("ablations"))
elif page == pages[3]:
    st.warning("Intervals are marginal. Negative and extreme hours have poor coverage.")
    fig = go.Figure()
    for n in [90, 80, 50]:
        for side in ["lo", "hi"]:
            fig.add_scatter(
                x=f.index,
                y=f[side + str(n)],
                name=str(n) + "%",
                line={"width": 0},
                showlegend=side == "hi",
                fill="tonexty" if side == "hi" else None,
                fillcolor="rgba(74,176,235,.23)",
            )
    for k, c in zip(["q50", "price"], colors):
        fig.add_scatter(x=f.index, y=f[k], name=k, line_color=c)
    draw(fig, "Calibrated price fan", "€/MWh")
    plot(
        f[["q" + str(n) for n in [5, 10, 25, 50, 75, 90, 95]]],
        "Rearranged quantiles",
        "€/MWh",
    )
    research()
    show(s.table("quantiles"))
    cal = s.table("calibration")
    dim = st.selectbox("Coverage and width", list(cal.dimension.unique()))
    show(cal[cal.dimension == dim])
elif page == pages[4]:
    st.warning("Rare extreme events are unreliable. High AUROC alone is insufficient.")
    threshold = s.C["event_rules"][0]["threshold"]
    plot(
        f[["negative"]].assign(threshold=threshold),
        "Negative price alert",
        "Probability",
    )
    research()
    events = s.table("events")
    show(events)
    r = events.iloc[0]
    st.write("Negative-price confusion matrix · rows actual, columns predicted")
    st.table(
        pd.DataFrame(
            [[r.tn, r.fp], [r.fn, r.tp]],
            index=["Nonnegative", "Negative"],
            columns=["Nonnegative", "Negative"],
        )
    )
    if s.MODE == "replay":
        full = s.frame()
        y, p = full.price < 0, full.negative
        a, b, _ = roc_curve(y, p)
        pr, rec, _ = precision_recall_curve(y, p)
        obs, pred = calibration_curve(y, p, n_bins=12)
        for col, (title, x, z, xl, yl) in zip(
            st.columns(3),
            [
                ("ROC", a, b, "FPR", "TPR"),
                ("Precision–recall", rec, pr, "Recall", "Precision"),
                ("Reliability", pred, obs, "Predicted", "Observed"),
            ],
        ):
            with col:
                plot(pd.DataFrame({yl: z}, index=x), title, yl, x=xl)
    else:
        st.caption(
            "Observed ROC, precision-recall and reliability curves are available in local replay. This table contains the frozen historical summary."
        )
elif page == pages[5]:
    st.info(
        "Exploratory hypothetical costs only. Oracle uses hindsight. Fixed research results remain unchanged."
    )
    args = {}
    for c, (k, l, v, maximum) in zip(
        st.columns(4),
        [
            ("energy", "MWh / day", 6.0, 25000.0),
            ("power", "Max MW", 1.0, 1000.0),
            ("risk", "Width penalty", 0.25, 10.0),
            ("fee", "Fee €/MWh", 0.0, 1000.0),
        ],
    ):
        args[k] = c.number_input(l, 0.0 if k in ("risk", "fee") else 0.01, maximum, v)
    try:
        o, costs = s.schedule(s.Scenario(day=day, **args))
    except ValueError as e:
        st.error(str(e))
        st.stop()
    o.index = f.index
    plot(o[list(costs.policy)], "Hourly consumption", "MW", "bar")
    plot(o[["forecast", "actual_price"]], "Settlement reference", "€/MWh")
    st.success(
        f"All six schedules meet {args['energy']:g} MWh within the {args['power']:g} MW cap. Difference is cost minus fixed in EUR."
    )
    show(costs[["policy", "mwh", "total", "per_mwh", "difference"]])
elif page == pages[6]:
    st.info(
        "The consistent cascade improvement hypothesis remains unsupported. Blocks preserve serial dependence. Annual scores hide rare-event failures."
    )
    choice = st.selectbox(
        "Evidence",
        [
            "metrics",
            "ablations",
            "bootstrap",
            "propagation",
            "windows",
            "resolution",
            "utility",
        ],
    )
    show(reg[reg.dimension == "period"] if choice == "resolution" else s.table(choice))
    name = st.selectbox(
        "Research library",
        sorted(s.REPORTS),
        index=sorted(s.REPORTS).index("final_research_report"),
    )
    body = s.report(name)
    st.download_button("Download report", body, name + ".md")
    st.markdown(body)
    st.caption(
        "SMARD • Energy-Charts • Open-Meteo • Protocol SHA-256 " + meta["protocol"]
    )
else:
    st.caption(
        "Try “Did predicted fundamentals reliably improve price forecasting?” or “Chart forecasts”. Daily tools use the selected date."
    )
    history = st.session_state.setdefault("history", [])
    q = st.chat_input("Ask about the frozen study", max_chars=500)
    if q:
        q = q.strip()
        if len(q) < 2:
            st.warning("Enter a research question with at least two characters.")
        else:
            history.append((q, ask(Query(question=q, day=day))))
            del history[:-6]
    for question, out in history:
        st.chat_message("user").write(question)
        with st.chat_message("assistant"):
            st.text(out["answer"])
            st.caption(
                out["tool"] + " · " + out["status"] + " · " + " → ".join(out["trace"])
            )
            if out["facts"]:
                show(pd.DataFrame(out["facts"]))
            if out["chart"]:
                plot(
                    pd.DataFrame(out["chart"]).set_index("berlin")[
                        ["price", "P03_36m"]
                    ],
                    "Daily comparison",
                    "€/MWh",
                    key=str(id(out)),
                )
