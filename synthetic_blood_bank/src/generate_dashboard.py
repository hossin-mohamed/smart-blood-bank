"""Generate output/dashboard.html: a summary tab + per component: a 7-day table, a step-by-step
weekly forecast (button) and per-blood-type charts (button).

Every number comes from the pipeline output (nothing is hard-coded):
    output/ai_report.csv
    output/ai_report_components.csv
    output/ai_forecast_weeks.csv
    output/demand_dataset.csv

Run: python forecast_weeks.py then python run_all.py
"""
import html
import json
import math
import os

import pandas as pd

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "output")
METRICS_FILE = os.path.join(OUT, "model_evaluation_metrics.json")

COMPONENTS = [
    ("RedCells", "كريات الدم الحمراء"),
    ("Platelets", "الصفائح الدموية"),
    ("Plasma", "البلازما"),
    ("WB", "الدم الكامل")
]

AR = dict(COMPONENTS)
ORDER = {"High": 0, "Medium": 1, "Low": 2}

CSS = """
body{font-family:'Segoe UI',Tahoma,Geneva,Verdana,sans-serif;background:#f4f7f6;margin:0;padding:20px;color:#333}
.container{max-width:1200px;margin:auto;background:#fff;padding:30px;border-radius:12px;box-shadow:0 4px 15px rgba(0,0,0,.1)}
h1{color:#c0392b;text-align:center;margin-bottom:10px}
.subtitle{text-align:center;color:#7f8c8d;margin-bottom:6px;font-size:1.1em}
.stamp{text-align:center;color:#95a5a6;margin-bottom:24px;font-size:.9em}
.cards{display:flex;justify-content:space-around;margin-bottom:30px;gap:15px;flex-wrap:wrap}
.card{background:#fff;border-top:5px solid #e74c3c;border-radius:8px;padding:20px;flex:1;min-width:200px;box-shadow:0 2px 8px rgba(0,0,0,.05);text-align:center}
.card h3{margin:0;color:#2c3e50;font-size:1.05em}
.card p{font-size:1.8em;font-weight:bold;color:#e74c3c;margin:10px 0 0}
.tabs{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:12px}
.tab{border:2px solid #e74c3c;background:#fff;color:#c0392b;padding:10px 18px;border-radius:8px;cursor:pointer;font-weight:bold;font-family:inherit;font-size:1em}
.tab.active{background:#e74c3c;color:#fff}
.tab:disabled{opacity:.4;cursor:not-allowed}
.btns{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin:10px 0}
.filters{display:flex;gap:10px;flex-wrap:wrap;margin:14px 0}
.filters select,.filters button{padding:8px 12px;border-radius:6px;border:1px solid #ccc;font-family:inherit;font-size:.95em}
.table-wrap{overflow-x:auto}
table{width:100%;border-collapse:collapse;margin-top:10px;background:#fff}
th,td{padding:11px 12px;text-align:center;border-bottom:1px solid #ddd}
th{background:#e74c3c;color:#fff;font-weight:bold}
tr:hover{background:#f1f1f1}
tr.dayend td{border-bottom:3px solid #e74c3c}
tr.weekrow td{background:#fdecea;color:#c0392b;font-weight:bold;font-size:1.05em}
.badge{padding:6px 12px;border-radius:20px;font-weight:bold;color:#fff;display:inline-block}
.High{background:#e74c3c}.Medium{background:#f39c12}.Low{background:#27ae60}
.note{background:#fdf6e3;border-right:4px solid #f39c12;padding:12px 16px;margin-top:16px;font-size:.95em;line-height:1.8}
.trend{margin-top:32px}
.trend h3{color:#2c3e50;margin-bottom:8px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(360px,100%),1fr));gap:14px;margin-top:14px}
.mini{border:1px solid #eee;border-radius:8px;padding:6px;background:#fff}
.cap{font-size:.85em;color:#555;line-height:1.9;padding:8px 6px 4px;margin-top:4px;border-top:1px dashed #ddd}
.footer{text-align:center;margin-top:40px;color:#95a5a6;font-size:.9em}
.panel{display:none}.panel.active{display:block}
.ai-section{margin:24px 0 10px;padding:14px;border:1px solid #e2e2e2;border-radius:8px;background:#fafbfa}
.ai-section h3{margin:0 0 10px;color:#2c3e50;font-size:1.1em}
.ai-section table{width:100%;font-size:0.95em}
.ai-section td{padding:6px 8px;border-bottom:1px solid #eee;vertical-align:top}
.ai-section td:first-child{color:#555;font-weight:600;width:44%}
.ai-section .note{font-size:0.85em;color:#666;margin-top:8px}
.more-rows-btn{
  display:block;
  margin:12px auto;
  padding:9px 22px;
  border:1px solid #e74c3c;
  border-radius:7px;
  background:#fff;
  color:#c0392b;
  cursor:pointer;
  font-family:inherit;
  font-weight:bold
}
.more-rows-btn:disabled{opacity:.5;cursor:default}
@media(max-width:600px){body{padding:8px}.container{padding:14px}.card{min-width:140px}.tab{padding:8px 12px}}
"""

JS = """
const DATA = __DATA__;
const NSTEP = DATA.steps.length;
const ST = {};
const SHOWN = {};

const ROW_LIMIT = 10;
const ROW_SHOWN = {};

DATA.comps.forEach(c => {
  ST[c] = 0;
  ROW_SHOWN[c] = ROW_LIMIT;
});

function showTab(id){
  document.querySelectorAll('.panel').forEach(
    p => p.classList.toggle('active', p.id === id)
  );

  document.querySelectorAll('.tab[data-tab]').forEach(
    t => t.classList.toggle('active', t.dataset.tab === id)
  );
}

function addv(a,b){
  if(Array.isArray(a)) return a.map((x,i) => addv(x,b[i]));
  return (a === null || b === null) ? null : a + b;
}

function series(tree,comp,blood,h){
  const t = tree[comp];
  if(!t) return null;

  if(h){
    return (t[h] && t[h][blood] !== undefined) ? t[h][blood] : null;
  }

  let acc = null;

  for(const k in t){
    const v = t[k][blood];
    if(v === undefined) continue;

    acc = acc === null
      ? JSON.parse(JSON.stringify(v))
      : addv(acc,v);
  }

  return acc;
}

function renderDaily(comp){
  const h = document.getElementById('fh').value;
  const t = document.getElementById('ft').value;
  const bloods = t ? [t] : DATA.bloods;

  const P = {};
  const A = {};

  bloods.forEach(b => {
    P[b] = series(DATA.pred,comp,b,h);
    A[b] = series(DATA.act,comp,b,h);
  });

  let rows = '';

  const s = ST[comp];
  const st = DATA.steps[s];

  const label = st.future
    ? 'الأسبوع القادم الحقيقي (لسه ما حصلش)'
    : 'أسبوع تجريبي ' + (s+1) + ' (الفعلي موجود للمقارنة)';

  rows += '<tr class="weekrow"><td colspan="4">'
    + label + ' — من ' + st.dates[0]
    + ' إلى ' + st.dates[6] + '</td></tr>';

  for(let d = 0; d < 7; d++){
    const date = st.dates[d];

    const wd = new Date(date + 'T00:00:00Z').toLocaleDateString(
      'ar-EG',
      {weekday:'long',timeZone:'UTC'}
    );

    bloods.forEach((b,j) => {
      const p = P[b] ? Math.round(P[b][s][d]) : '-';

      const a = (
        A[b] && A[b][s][d] !== null
      ) ? Math.round(A[b][s][d]) : '-';

      const last = (j === bloods.length - 1) ? 'dayend' : '';

      rows += '<tr class="' + last + '">'
        + '<td>' + date + ' — ' + wd + '</td>'
        + '<td><bdi dir="ltr"><b>' + b + '</b></bdi></td>'
        + '<td>' + p + '</td>'
        + '<td>' + a + '</td>'
        + '</tr>';
    });
  }

  document.getElementById('daily_' + comp).innerHTML = rows;

  document.getElementById('more_' + comp).disabled =
    ST[comp] >= NSTEP - 1;

  document.getElementById('cnt_' + comp).textContent =
    'الأسبوع المعروض: ' + (ST[comp] + 1) + ' من ' + NSTEP;
}

function nextStep(comp){
  if(ST[comp] < NSTEP - 1){
    ST[comp]++;
    renderDaily(comp);

    if(SHOWN[comp]) renderCharts(comp);
  }
}

function resetStep(comp){
  ST[comp] = 0;
  renderDaily(comp);

  if(SHOWN[comp]) renderCharts(comp);
}

function chartSvg(actw,forecastValues,forecastIndex,title){
  const start = Math.max(0,forecastIndex - 8);
  const end = forecastIndex;

  const n = end - start + 1;

  const W = 420;
  const H = 200;
  const L = 36;
  const R = 10;
  const T = 24;
  const B = 26;

  const aPts = [];

  for(let i = start; i <= Math.min(end,DATA.W - 1); i++){
    if(actw[i] !== null && actw[i] !== undefined){
      aPts.push([i - start,actw[i]]);
    }
  }

  const fPts = forecastValues.map((v,s) => [
    forecastIndex - forecastValues.length + 1 + s - start,
    v
  ]);

  const values = aPts.map(p => p[1]);
  fPts.forEach(p => values.push(p[1]));

  const mx = (Math.max(...values) * 1.15) || 1;

  const X = i => L + i * (W-L-R) / Math.max(n-1,1);
  const Y = v => H-B-v/mx*(H-T-B);

  const line = pts => pts.map(
    p => X(p[0]).toFixed(1) + ',' + Y(p[1]).toFixed(1)
  ).join(' ');

  let g = '';

  for(let k = 0; k < 3; k++){
    const v = mx * k / 2;

    g += '<line x1="' + L
      + '" x2="' + (W-R)
      + '" y1="' + Y(v).toFixed(1)
      + '" y2="' + Y(v).toFixed(1)
      + '" stroke="#eee"/>'
      + '<text x="' + (L-4)
      + '" y="' + (Y(v)+4).toFixed(1)
      + '" text-anchor="end" font-size="10" fill="#999">'
      + Math.round(v)
      + '</text>';
  }

  const last = fPts[fPts.length - 1];
  const x = X(last[0]).toFixed(1);
  const y = Y(last[1]).toFixed(1);

  return '<svg viewBox="0 0 ' + W + ' ' + H
    + '" style="direction:ltr;width:100%">'
    + '<text x="' + (W/2)
    + '" y="14" text-anchor="middle" font-weight="bold" font-size="13">'
    + title + '</text>'
    + g
    + '<polyline points="' + line(aPts)
    + '" fill="none" stroke="#e74c3c" stroke-width="2"/>'
    + '<polyline points="' + line(fPts)
    + '" fill="none" stroke="#2980b9" stroke-width="2.5" stroke-dasharray="6 4"/>'
    + fPts.map(p =>
        '<circle cx="' + X(p[0]).toFixed(1)
        + '" cy="' + Y(p[1]).toFixed(1)
        + '" r="3" fill="#2980b9"/>'
      ).join('')
    + '<text x="' + x
    + '" y="' + (Y(last[1])-8).toFixed(1)
    + '" text-anchor="middle" font-size="10" fill="#2980b9">'
    + Math.round(last[1])
    + '</text></svg>';
}

function caption(b,forecastValues,aw,forecastStart){
  if(!forecastValues.length) return '';

  const cur = forecastValues.length - 1;
  const idx = forecastStart + cur;
  const f = Math.round(forecastValues[cur]);

  const key =
    '<span style="color:#e74c3c"><b>الخط الأحمر</b>: الطلب الفعلي</span>'
    + ' &nbsp;|&nbsp; '
    + '<span style="color:#2980b9"><b>الخط الأزرق</b>: التوقع التراكمي</span>';

  const tag = '<bdi dir="ltr"><b>' + b + '</b></bdi>';

  let msg;

  if(idx < aw.length){
    const a = aw[idx];
    const diff = a > 0 ? Math.round((f-a)/a*100) : null;

    msg = 'التوقع التراكمي حتى الأسبوع ' + (cur+1)
      + ' لفصيلة ' + tag
      + ': <b>' + f + '</b> وحدة، والفعلي كان <b>'
      + a + '</b> وحدة'
      + (
        diff === null
          ? '.'
          : ' (فرق ' + Math.abs(diff) + '% '
            + (diff >= 0 ? 'زيادة' : 'نقص') + ').'
      );
  }else{
    const a = aw.length ? aw[aw.length-1] : null;

    if(a === null){
      msg = 'التوقع التراكمي حتى الأسبوع ' + (cur+1)
        + ' لفصيلة ' + tag + ': <b>' + f + '</b> وحدة.';
    }else{
      const dir = f > a
        ? 'أعلى من'
        : (f < a ? 'أقل من' : 'مساوي لـ');

      msg = 'التوقع التراكمي حتى الأسبوع ' + (cur+1)
        + ' لفصيلة ' + tag
        + ': <b>' + f + '</b> وحدة، وده '
        + dir + ' آخر أسبوع فعلي (' + a + ' وحدة).';
    }
  }

  return '<div class="cap">' + key + '<br>' + msg + '</div>';
}

function renderCharts(comp){
  const h = document.getElementById('fh').value;
  const t = document.getElementById('ft').value;

  const bloods = t ? [t] : DATA.bloods;

  const cur = ST[comp];
  const forecastStart = DATA.W - (NSTEP - 1);

  let out = '';

  bloods.forEach(b => {
    const aw = series(DATA.actw,comp,b,h);
    const p = series(DATA.pred,comp,b,h);

    if(aw && p){
      const forecastValues = p
        .slice(0,cur+1)
        .map(r => r.reduce((x,y) => x+y,0));

      out += '<div class="mini">'
        + chartSvg(
            aw,
            forecastValues,
            forecastStart + cur,
            b
          )
        + caption(
            b,
            forecastValues,
            aw,
            forecastStart
          )
        + '</div>';
    }
  });

  document.getElementById('charts_' + comp).innerHTML =
    out || '<div class="note">مفيش بيانات للفلتر المختار.</div>';

  SHOWN[comp] = true;
}

function renderComponentRows(comp){
  const panel = document.getElementById('p_' + comp);

  const tbody = panel.querySelector('.component-table tbody');
  const rows = [...tbody.querySelectorAll('tr')];

  const h = document.getElementById('fh').value;
  const r = document.getElementById('fr').value;
  const t = document.getElementById('ft').value;

  const matching = rows.filter(tr =>
    (!h || tr.dataset.h === h) &&
    (!r || tr.dataset.r === r) &&
    (!t || tr.dataset.t === t)
  );

  const limit = ROW_SHOWN[comp];

  rows.forEach(tr => {
    tr.style.display = 'none';
  });

  matching.forEach((tr,i) => {
    tr.style.display = i < limit ? '' : 'none';
  });

  const btn = document.getElementById('rows_more_' + comp);

  btn.disabled = matching.length <= limit;

  btn.textContent = matching.length <= limit
    ? 'تم عرض كل الصفوف'
    : 'عرض المزيد (' + (matching.length-limit) + ' متبقية)';
}

function showMoreRows(comp){
  ROW_SHOWN[comp] += ROW_LIMIT;
  renderComponentRows(comp);
}

function applyFilters(){
  const h = document.getElementById('fh').value;
  const r = document.getElementById('fr').value;
  const t = document.getElementById('ft').value;

  document.querySelectorAll('#p_sum tbody tr[data-h]').forEach(tr => {
    const ok =
      (!h || tr.dataset.h === h) &&
      (!r || tr.dataset.r === r) &&
      (!t || tr.dataset.t === t);

    tr.style.display = ok ? '' : 'none';
  });

  DATA.comps.forEach(c => {
    ROW_SHOWN[c] = ROW_LIMIT;

    renderComponentRows(c);
    renderDaily(c);

    if(SHOWN[c]) renderCharts(c);
  });
}

function resetFilters(){
  ['fh','fr','ft'].forEach(i => {
    document.getElementById(i).value = '';
  });

  applyFilters();
}

applyFilters();
"""


def _na(val, digits=2):
    """Return a rounded number or 'Not Available' for None/NaN/missing values."""
    if val is None:
        return "Not Available"

    try:
        f = float(val)
    except (TypeError, ValueError):
        return "Not Available"

    if f != f:
        return "Not Available"

    return round(f, digits)


def _get(d, *keys, default=None):
    """Safely walk nested dicts; return default if any key is missing."""
    cur = d

    for k in keys:
        if not isinstance(cur, dict) or k not in cur:
            return default

        cur = cur[k]

    return cur


def load_metrics():
    """Load evaluation metrics safely."""

    default = {
        "available": False,
        "selected_model": None,
        "evaluation_date": None,
        "status": None,
        "daily": {},
        "weekly": {},
        "platelets": {"available": False},
        "risk": {"available": False},
        "test_samples": None,
    }

    try:
        with open(METRICS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return default

    if not isinstance(data, dict):
        return default

    overall = data.get("overall", {})
    if not isinstance(overall, dict):
        overall = {}

    daily_all = overall.get("daily", {})
    if not isinstance(daily_all, dict):
        daily_all = {}

    weekly_all = overall.get("weekly", {})
    if not isinstance(weekly_all, dict):
        weekly_all = {}

    selected = data.get("selected_model")

    m = daily_all.get(selected, {}) if (
        selected and selected in daily_all
    ) else {}

    if not m and daily_all:
        m = next(iter(daily_all.values()))

    w = weekly_all.get(selected, {}) if (
        selected and selected in weekly_all
    ) else {}

    if not w and weekly_all:
        w = next(iter(weekly_all.values()))

    platelets = data.get("platelets_summary", {})
    if not isinstance(platelets, dict):
        platelets = {}

    risk = data.get("risk_summary", {})
    if not isinstance(risk, dict):
        risk = {}

    return {
        "available": True,
        "selected_model": selected,
        "evaluation_date": data.get("evaluation_date"),
        "status": data.get("status"),
        "daily": m,
        "weekly": w,
        "platelets": platelets,
        "risk": risk,
        "test_samples": data.get("test_samples_overall"),
    }


def esc(x):
    return html.escape(str(x))


def badge(risk):
    return f"<span class='badge {esc(risk)}'>{esc(risk)}</span>"


def num(x, d=0):
    return "-" if pd.isna(x) else f"{x:,.{d}f}"


def tr(hosp, btype, risk, cells):
    return (
        f"<tr data-h='{esc(hosp)}' data-t='{esc(btype)}' data-r='{esc(risk)}'>"
        f"<td>{esc(hosp)}</td>"
        f"<td><bdi dir='ltr'><b>{esc(btype)}</b></bdi></td>"
        + "".join(f"<td>{c}</td>" for c in cells)
        + "</tr>"
    )


def table(head, rows, css_class=""):
    th = "".join(f"<th>{h}</th>" for h in head)

    class_attr = f" class='{esc(css_class)}'" if css_class else ""

    return (
        f"<div class='table-wrap'><table{class_attr}>"
        f"<thead><tr>{th}</tr></thead>"
        f"<tbody>{chr(10).join(rows)}</tbody></table></div>"
    )


def sort_df(df, cov_col):
    return (
        df.assign(
            _o=df["shortage_risk"].map(ORDER),
            _c=df[cov_col].fillna(1e9)
        )
        .sort_values(
            ["_o", "_c", "hospital_id", "blood_type"]
        )
    )


def weekly_full(demand):
    """All actual weeks per component + hospital + blood type."""

    out = {}

    grouped = demand.sort_values("usage_date").groupby(
        ["component", "hospital_id", "blood_type"]
    )

    for (comp, h, b), g in grouped:
        v = g["units_used"].to_numpy()
        k = len(v) // 7

        out.setdefault(comp, {}).setdefault(h, {})[b] = [
            int(x)
            for x in v[len(v)-k*7:].reshape(k, 7).sum(axis=1)
        ]

    return out


def forecast_data(fw):
    pred, act = {}, {}

    for (comp, h, b), g in fw.sort_values(
        ["step", "date"]
    ).groupby(["component", "hospital_id", "blood_type"]):

        steps = sorted(g["step"].unique())

        P = [
            [
                round(float(x), 2)
                for x in g[g["step"] == s]["predicted_demand"]
            ]
            for s in steps
        ]

        A = [
            [
                None if pd.isna(x) else int(x)
                for x in g[g["step"] == s]["actual_demand"]
            ]
            for s in steps
        ]

        pred.setdefault(comp, {}).setdefault(h, {})[b] = P
        act.setdefault(comp, {}).setdefault(h, {})[b] = A

    return pred, act


def ai_performance_section(metrics):
    """Display daily/weekly evaluation metrics and available component summaries."""

    if not metrics or not metrics.get("available"):
        return (
            "<div class='ai-section'>"
            "<h3>الأداء الذكي للنموذج (AI Model Performance)</h3>"
            "<div class='note'>لا توجد مقاييس تقييم متاحة. شغّل "
            "<code>src/evaluate_models.py</code> لتوليد "
            "<code>output/model_evaluation_metrics.json</code>."
            "</div></div>"
        )

    sel = metrics.get("selected_model") or "Not Available"
    daily = metrics.get("daily") or {}
    weekly = metrics.get("weekly") or {}
    plt = metrics.get("platelets") or {}
    risk = metrics.get("risk") or {}

    def metric_value(data, key, suffix=""):
        if not isinstance(data, dict):
            return "Not Available"

        value = _na(data.get(key))

        if value == "Not Available":
            return value

        return f"{value}{suffix}"

    def section_row(data, period):
        rows = [
            (
                f"MAE — Mean Absolute Error ({period})",
                metric_value(data, "MAE")
            ),
            (
                f"RMSE — Root Mean Squared Error ({period})",
                metric_value(data, "RMSE")
            ),
            (
                f"MAPE — Mean Absolute Percentage Error ({period})",
                metric_value(data, "MAPE", "%")
            ),
            (
                f"WAPE — Weighted Absolute Percentage Error ({period})",
                metric_value(data, "WAPE")
            ),
            (
                f"R² — Coefficient of Determination ({period})",
                metric_value(data, "R2")
            ),
        ]

        return rows

    rows = [
        (
            "النموذج المحدد (Selected Model)",
            esc(str(sel))
        ),
        (
            "تاريخ التقييم (Evaluation Date)",
            esc(str(metrics.get("evaluation_date") or "Not Available"))
        ),
    ]

    rows.extend(section_row(daily, "يومي"))
    rows.extend(section_row(weekly, "أسبوعي"))

    rows.extend([
        (
            "حالة التقييم (Evaluation Status)",
            esc(str(metrics.get("status") or "Not Available"))
        ),
        (
            "عينة الاختبار (Test Samples)",
            esc(str(metrics.get("test_samples") or "Not Available"))
        ),
    ])

    # Platelets summary
    if plt.get("available"):
        rows.extend([
            (
                "الصفائح - عدد الصفوف",
                esc(str(plt.get("rows", "Not Available")))
            ),
            (
                "الصفائح - عدد المنشآت",
                esc(str(plt.get("facilities", "Not Available")))
            ),
            (
                "الصفائح - أقل تغطية",
                metric_value(plt, "coverage_min")
            ),
            (
                "الصفائح - متوسط التغطية",
                metric_value(plt, "coverage_mean")
            ),
            (
                "الصفائح - حالات High",
                esc(str(plt.get("high_risk_rows", "Not Available")))
            ),
            (
                "الصفائح - حالات تغطية صفرية",
                esc(str(plt.get("zero_coverage_rows", "Not Available")))
            ),
        ])
    else:
        rows.append(
            ("الصفائح - ملخص المخاطر والتغطية", "Not Available")
        )

    # Latest test: use the actual evaluation status and date.
    evaluation_status = metrics.get("status")
    evaluation_date = metrics.get("evaluation_date")

    if evaluation_status:
        latest_test = str(evaluation_status)

        if evaluation_date:
            latest_test += f" — {evaluation_date}"
    else:
        latest_test = "Not Available"

    rows.append(
        ("أحدث تقييم (Latest Evaluation)", esc(latest_test))
    )

    inner = "".join(
        f"<tr><td>{key}</td><td>{value}</td></tr>"
        for key, value in rows
    )

    return (
        "<div class='ai-section'>"
        "<h3>الأداء الذكي للنموذج (AI Model Performance)</h3>"
        "<div class='table-wrap'><table>"
        "<thead><tr><th>المؤشر</th><th>القيمة</th></tr></thead>"
        f"<tbody>{inner}</tbody>"
        "</table></div>"
        "<div class='note'>"
        "المقاييس اليومية والأسبوعية مأخوذة من "
        "<code>output/model_evaluation_metrics.json</code>. "
        "الصفائح تعرض ملخص التغطية والمخاطر عند توفره. "
        "أحدث تقييم يعرض حالة وتاريخ التقييم المسجلين في الملف."
        "</div></div>"
    )


def build(summary, comps, demand, fw):
    metrics = load_metrics()
    ai_section = ai_performance_section(metrics)

    # Summary tab: one row per hospital + blood type.
    s_rows = [
        tr(
            r.hospital_id,
            r.blood_type,
            r.shortage_risk,
            [
                esc(AR.get(
                    r.weakest_component,
                    r.weakest_component
                )),
                f"{r.weakest_coverage:.2f}",
                badge(r.shortage_risk)
            ]
        )
        for r in sort_df(
            summary,
            "weakest_coverage"
        ).itertuples()
    ]

    summary_html = table(
        [
            "Hospital ID",
            "Blood Type",
            "المكوّن الأضعف",
            "نسبة تغطيته",
            "مستوى الخطر العام"
        ],
        s_rows
    )

    tabs = [
        "<button class='tab active' data-tab='p_sum' "
        "onclick=\"showTab('p_sum')\">الملخص العام</button>"
    ]

    panels = []

    for key, ar in COMPONENTS:
        c = comps[comps["component"] == key]

        n_high = int(
            (c["shortage_risk"] == "High").sum()
        )

        tabs.append(
            f"<button class='tab' data-tab='p_{key}' "
            f"onclick=\"showTab('p_{key}')\">"
            f"{esc(ar)} (High: {n_high})</button>"
        )

        rows = [
            tr(
                r.hospital_id,
                r.blood_type,
                r.shortage_risk,
                [
                    num(r.current_stock),
                    num(r.expected_stock),
                    num(r.predicted_demand),
                    num(r.coverage, 2),
                    badge(r.shortage_risk)
                ]
            )
            for r in sort_df(c, "coverage").itertuples()
        ]

        component_table = table(
            [
                "Hospital ID",
                "Blood Type",
                "الموجود الآن (وحدة)",
                "المخزون المتاح لـ 7 أيام",
                "الطلب المتوقع لـ 7 أيام",
                "نسبة التغطية",
                "الخطر"
            ],
            rows,
            css_class="component-table"
        )

        panels.append(
            f"<div class='panel' id='p_{key}'>"
            f"<h2>{esc(ar)} ({esc(key)})</h2>"

            + component_table

            + f"<button class='more-rows-btn' "
              f"id='rows_more_{key}' "
              f"onclick=\"showMoreRows('{key}')\">"
              f"عرض المزيد</button>"

            + "<div class='note'>"
              "المخزون المتاح = الموجود الآن + التوريد المتوقع "
              "- ما سيتلف بانتهاء الصلاحية (قبل خصم الطلب). "
              "نسبة التغطية = المخزون المتاح ÷ الطلب المتوقع "
              "لهذا المكوّن وحده."
              "</div>"

            + f"<div class='trend'>"
              f"<h3>التوقع الأسبوعي: {esc(ar)}</h3>"

              + "<div class='note'>"
                "كل توقع لأسبوع بيتحسب من الأسابيع الفعلية اللي قبله بس "
                "(مش من توقع قبله). كل ضغطة على "
                "«توقّع الأسبوع التالي» تعرض الأسبوع التالي فقط. "
                "الأسابيع اللي حصلت بالفعل بتظهر جنبها الأرقام الفعلية "
                "للمقارنة. الأرقام للمنشأة المختارة في الفلتر، "
                "أو مجموع كل المنشآت."
                "</div>"

              + "<div class='btns'>"

              + f"<button class='tab' id='more_{key}' "
                f"onclick=\"nextStep('{key}')\">"
                "توقّع الأسبوع التالي</button>"

              + f"<button class='tab' "
                f"onclick=\"resetStep('{key}')\">"
                "رجوع للبداية</button>"

              + f"<span id='cnt_{key}'></span>"
                "</div>"

              + "<div class='table-wrap'>"
                "<table>"
                "<thead><tr>"
                "<th>اليوم</th>"
                "<th>الفصيلة</th>"
                "<th>الطلب المتوقع (وحدة)</th>"
                "<th>الطلب الفعلي (وحدة)</th>"
                "</tr></thead>"

              + f"<tbody id='daily_{key}'></tbody>"
                "</table></div></div>"

            + f"<div class='trend'>"
              f"<h3>جراف الاتجاه الأسبوعي لكل فصيلة: {esc(ar)}</h3>"

              + "<div class='btns'>"
                f"<button class='tab' "
                f"onclick=\"renderCharts('{key}')\">"
                "اعرض التوقعات التراكمية</button>"
                "</div>"

              + f"<div class='grid' id='charts_{key}'></div>"
              "</div>"

            + "</div>"
        )

    steps = []

    for _, g in fw.groupby("step"):
        steps.append({
            "dates": sorted(g["date"].unique()),
            "future": bool(g["actual_demand"].isna().all())
        })

    pred, act = forecast_data(fw)

    data = {
        "comps": [k for k, _ in COMPONENTS],
        "bloods": sorted(summary["blood_type"].unique()),
        "W": int(demand["usage_date"].nunique() // 7),
        "steps": steps,
        "pred": pred,
        "act": act,
        "actw": weekly_full(demand)
    }

    js = JS.replace(
        "__DATA__",
        json.dumps(data, ensure_ascii=False)
    )

    opt = lambda vals: "".join(
        f"<option value='{esc(v)}'>{esc(v)}</option>"
        for v in vals
    )

    stamp = (
        esc(summary["generated_at"].iloc[0])
        if "generated_at" in summary and len(summary)
        else "-"
    )

    cards = [
        (
            "إجمالي المنشآت الطبية",
            summary["hospital_id"].nunique(),
            "#e74c3c"
        ),
        (
            "فصائل الدم المُدارة",
            summary["blood_type"].nunique(),
            "#e74c3c"
        ),
        (
            "إجمالي الطلب المتوقع (7 أيام)",
            f"{summary['predicted_demand'].sum():,.0f} وحدة",
            "#e74c3c"
        ),
        (
            "حالات الخطر العام (High)",
            int((summary["shortage_risk"] == "High").sum()),
            "#e67e22"
        )
    ]

    weak = summary.dropna(
        subset=["weakest_coverage"]
    ).nsmallest(1, "weakest_coverage")

    if len(weak):
        w = weak.iloc[0]

        cards.append((
            "أقل نسبة تغطية",
            f"{w['weakest_coverage']:.2f} "
            f"(<bdi dir='ltr'>{esc(w['blood_type'])}</bdi>)",
            "#c0392b"
        ))

    cards_html = "".join(
        f"<div class='card' style='border-top-color:{c}'>"
        f"<h3>{t}</h3>"
        f"<p style='color:{c}'>{v}</p></div>"
        for t, v, c in cards
    )

    return f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>تقرير نظام بنك الدم الذكي</title>
<style>{CSS}</style>
</head>
<body>
<div class="container">

<h1>🩸 لوحة تحكم نظام بنك الدم الذكي</h1>

<div class="subtitle">
تقييم المخاطر وتنبؤ الطلب لـ 7 أيام القادمة — لكل مكوّن دم على حدة
</div>

<div class="stamp">آخر تشغيل للنموذج: {stamp}</div>

<div class="cards">{cards_html}</div>

{ai_section}

<div class="tabs">{''.join(tabs)}</div>

<div class="filters">

<select id="fh" onchange="applyFilters()">
<option value="">كل المنشآت</option>
{opt(sorted(summary['hospital_id'].unique()))}
</select>

<select id="ft" onchange="applyFilters()">
<option value="">كل الفصائل</option>
{opt(sorted(summary['blood_type'].unique()))}
</select>

<select id="fr" onchange="applyFilters()">
<option value="">كل مستويات الخطر</option>
{opt(['High', 'Medium', 'Low'])}
</select>

<button onclick="resetFilters()">إعادة ضبط</button>

</div>

<div class="panel active" id="p_sum">

<h2>الملخص العام</h2>

{summary_html}

<div class="note">
الخطر العام لكل فصيلة = خطر <b>أضعف مكوّن</b> فيها.
العتبات على نسبة التغطية:
أقل من 1.0 = <b>High</b>،
من 1.0 إلى أقل من 1.5 = <b>Medium</b>،
و1.5 فأكثر = <b>Low</b>.
تفاصيل الموجود والطلب لكل مكوّن في التبويبات الأخرى.
</div>

</div>

{''.join(panels)}

<div class="footer">
تم توليد هذا التقرير تلقائياً من مخرجات نموذج التنبؤ،
ولا توجد به أرقام ثابتة
</div>

</div>

<script>{js}</script>

</body>
</html>"""


def main():
    summary = pd.read_csv(
        os.path.join(OUT, "ai_report.csv")
    )

    cpath = os.path.join(
        OUT,
        "ai_report_components.csv"
    )

    fpath = os.path.join(
        OUT,
        "ai_forecast_weeks.csv"
    )

    if not os.path.exists(cpath):
        raise SystemExit(
            "ai_report_components.csv not found. "
            "Run classify_risk.py first."
        )

    if not os.path.exists(fpath):
        raise SystemExit(
            "ai_forecast_weeks.csv not found. "
            "Run: python forecast_weeks.py"
        )

    comps = pd.read_csv(cpath)
    fw = pd.read_csv(fpath)

    demand = pd.read_csv(
        os.path.join(OUT, "demand_dataset.csv"),
        usecols=[
            "hospital_id",
            "blood_type",
            "component",
            "usage_date",
            "units_used"
        ],
        parse_dates=["usage_date"]
    )

    if summary.empty or comps.empty or fw.empty or demand.empty:
        raise SystemExit(
            "One of the input files is empty. "
            "Run: python forecast_weeks.py then python run_all.py"
        )

    # Consistency: summary risk must equal the worst component risk.
    worst = comps.assign(
        _o=comps["shortage_risk"].map(ORDER)
    ).groupby(
        ["hospital_id", "blood_type"]
    )["_o"].min()

    m = summary.set_index(
        ["hospital_id", "blood_type"]
    )["shortage_risk"].map(ORDER)

    bad = int(
        (worst.reindex(m.index) != m).sum()
    )

    print(
        "Consistency (summary risk == worst component risk):",
        "OK" if bad == 0 else f"WARNING {bad} rows differ"
    )

    path = os.path.join(
        OUT,
        "dashboard.html"
    )

    with open(path, "w", encoding="utf-8") as f:
        f.write(
            build(summary, comps, demand, fw)
        )

    print(
        "Dashboard written:",
        os.path.abspath(path),
        "| summary rows:", len(summary),
        "| component rows:", len(comps),
        "| forecast rows:", len(fw)
    )


if __name__ == "__main__":
    main()