"""Streamlit interface for balanced fixed-effects ANOVA."""
from io import BytesIO
from itertools import combinations
import math
import pandas as pd
import streamlit as st
from anova_engine import balanced_anova

st.set_page_config(page_title="Balanced Fixed-effects ANOVA", page_icon="📊", layout="wide")


def example_data():
    return pd.DataFrame({"Diet": ["P", "P", "P", "P", "C", "C", "C", "C"],
                         "Sex": ["M", "M", "F", "F", "M", "M", "F", "F"],
                         "Lifespan": [42, 46, 51, 49, 55, 57, 61, 65]})


def excel_bytes(data, sheet_name):
    buffer = BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        data.to_excel(writer, sheet_name=sheet_name, index=False)
    return buffer.getvalue()


def generate_report(anova, factors, Y):
    """Generate conservative hierarchical reporting from the full-precision ANOVA."""
    alpha = 0.05
    # Reconstruct exact factor tuples in the same order as anova_engine.py.
    # Do not split Source labels: a column name may itself contain a colon.
    terms = [term for k in range(1, len(factors) + 1)
             for term in combinations(factors, k)]
    expected = [":".join(map(str, term)) for term in terms] + ["Error", "Total"]
    if anova["Source"].tolist() != expected:
        raise ValueError("Unexpected ANOVA table structure; cannot generate report.")
    df_error = int(anova.iloc[-2]["df"])
    rows = dict(zip(terms, anova.iloc[:-2].to_dict("records")))
    if df_error <= 0 or any(not (math.isfinite(r["p"]) and 0 <= r["p"] <= 1
                                 and math.isfinite(r["F"]) and r["F"] >= 0
                                 and r["df"] > 0) for r in rows.values()):
        raise ValueError("Invalid test statistics; cannot generate report.")

    significant_interactions = [term for term in terms
                                if len(term) > 1 and rows[term]["p"] < alpha]

    # A significant higher-order interaction blocks any overlapping lower term.
    # Even an interaction itself withheld can block a still lower-order term.
    def suppressed(term):
        return any(len(other) > len(term) and set(term).intersection(other)
                   for other in significant_interactions)

    def readable(name):
        return str(name).replace("_", " ").strip()

    def statistics(row):
        p = float(row["p"])
        if p == 0:
            p_text = "p < 0.001"  # numerical underflow, never report p = 0
        else:
            p_value = f"{p:.4g}"
            # Avoid rounding across the significance threshold (e.g. 0.049999).
            if (float(p_value) < alpha) != (p < alpha) or (float(p_value) == alpha and p != alpha):
                p_value = repr(p)
            p_text = f"p = {p_value}"
        F_value = float(row["F"])
        F_text = f"{F_value:.2f}" if 0.005 <= F_value < 1e6 else f"{F_value:.4g}"
        return f"F({int(row['df'])}, {df_error}) = {F_text}, {p_text}"

    statements = []
    # Highest-order interactions first; report tied orders and disjoint effects.
    for term in sorted(significant_interactions, key=len, reverse=True):
        if not suppressed(term):
            names = [readable(A) for A in term]
            label = " and ".join(names) if len(names) == 2 else ", ".join(names[:-1]) + ", and " + names[-1]
            statements.append(f"The interaction between {label} had a statistically significant effect on {readable(Y)} ({statistics(rows[term])}).")

    if len(factors) > 1 and not significant_interactions:
        statements.append(f"No statistically significant interactions among the factors were detected for {readable(Y)}.")

    # Interpret only main effects that are free from significant interactions.
    for term in terms:
        if len(term) != 1 or suppressed(term):
            continue
        row = rows[term]
        name = readable(term[0])
        if row["p"] < alpha:
            statements.append(f"The main effect of {name} on {readable(Y)} was statistically significant ({statistics(row)}).")
        else:
            statements.append(f"No statistically significant main effect of {name} on {readable(Y)} was detected ({statistics(row)}).")

    withheld = [term for term in terms if suppressed(term)]
    return "\n\n".join(statements), withheld


st.title("Balanced fixed-effects factorial ANOVA")
st.write("One-way and N-way ANOVA with all factorial interactions, using classical sums-of-squares decomposition.")
st.caption("Fixed factors only • Equal replication • Fully crossed design")
with st.expander("Scope, assumptions and privacy"):
    st.markdown("""- One row per independent observation; one column per factor and one numeric response column.
- Every combination of factor levels must occur equally often, at least twice.
- All selected factors are treated as categorical and fixed. All main effects and interactions are fitted.
- Classical F-tests assume independent, normally distributed errors with common variance. Balance checks do not establish these assumptions.
- Not suitable for random effects, nesting, repeated measures, ANCOVA or unbalanced data.
- Uploaded data are processed on the Streamlit server. This app does not deliberately write datasets to disk or cache them across sessions; do not upload confidential data.
- Initial resource limits: 8 factors, 50,000 rows and 10 MB per uploaded file.""")

st.header("1. Load data")
source = st.radio("Data source", ["Use example data", "Upload Excel or CSV"], horizontal=True)
if source == "Use example data":
    df = example_data()
    st.download_button("Download example Excel file", excel_bytes(df, "lifespan"), "example_anova.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
else:
    uploaded = st.file_uploader("Choose a data file", type=["xlsx", "csv"])
    if uploaded is None:
        st.info("Upload a file to proceed.")
        st.stop()
    if uploaded.size > 10 * 1024 * 1024:
        st.error("File exceeds the 10 MB limit.")
        st.stop()
    try:
        if uploaded.name.lower().endswith(".xlsx"):
            with pd.ExcelFile(uploaded, engine="openpyxl") as workbook:
                sheet = st.selectbox("Worksheet", workbook.sheet_names)
                df = pd.read_excel(workbook, sheet_name=sheet, nrows=50_001)
        else:
            df = pd.read_csv(uploaded, nrows=50_001)
    except Exception as exc:
        st.error(f"Cannot read file: {exc}")
        st.stop()

if df.empty or len(df.columns) < 2 or len(df) > 50_000:
    st.error("Provide 1–50,000 rows and at least two columns.")
    st.stop()
# Excel headings may be numeric; normalize labels for UI and export.
df.columns = df.columns.map(str)
if not df.columns.is_unique:
    st.error("Column names must be unique.")
    st.stop()
st.caption(f"{len(df):,} rows × {len(df.columns)} columns; showing up to 20 rows")
st.dataframe(df.head(20), hide_index=True, use_container_width=True)

st.header("2. Specify the model")
columns = df.columns.tolist()
Y = st.selectbox("Response variable (numeric)", columns, index=len(columns)-1)
options = [A for A in columns if A != Y]
factors = st.multiselect("Fixed categorical factors", options, default=options[:8], max_selections=8)
st.caption("Exclude row IDs and any columns not intended as fixed factors.")
if not factors:
    st.info("Select at least one factor.")
    st.stop()
st.write("Model: " + Y + " ~ " + " * ".join(factors))
st.caption(f"{2**len(factors)-1} main effects and interaction terms.")

# A toggle keeps results visible through download-button reruns.
if not st.checkbox("Run ANOVA", help="Uncheck to pause calculations while changing inputs."):
    st.stop()
try:
    anova, summary = balanced_anova(df, factors, Y)
except (ValueError, TypeError, ArithmeticError) as exc:
    st.error(str(exc))
    st.stop()

st.header("3. Results")
c1, c2, c3, c4 = st.columns(4)
c1.metric("Observations", summary["N"])
c2.metric("Factors", summary["K"])
c3.metric("Factorial cells", summary["n_cells"])
c4.metric("Replicates per cell", summary["n"])
st.write("Grand mean:", summary["GM"])
st.write("Factor levels:", summary["levels"])
st.success("Balanced design and SS / df decomposition checks passed.")
# Format only the displayed copy; download retains full numeric precision.
display = anova.copy()
for col in ["SS", "MS", "F"]:
    display[col] = display[col].map(lambda v: "" if pd.isna(v) else f"{v:.6g}")
display["p"] = display["p"].map(lambda p: "" if pd.isna(p) else ("< 0.001 (underflow)" if p == 0 else f"{p:.4e}"))
st.dataframe(display, hide_index=True, use_container_width=True)
if (anova["p"] == 0).any():
    st.warning("Some p-values underflowed to zero. Report these below a conventional threshold rather than as p = 0. The raw numerical output is retained in the Excel file.")
st.download_button("Download ANOVA results (.xlsx)", excel_bytes(anova, "ANOVA"), "ANOVA_results.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

# Generate reporting statements from raw (not rounded) ANOVA results.
st.subheader("Reporting statements")
st.caption("Significance threshold: p < 0.05 (unadjusted). Significant higher-order interactions take priority over overlapping lower-order effects.")
try:
    report, withheld = generate_report(anova, factors, Y)
except ValueError as exc:
    st.warning(f"Reporting unavailable: {exc}")
else:
    st.code(report, language=None, wrap_lines=True)
    if withheld:
        st.caption(f"{len(withheld)} overlapping lower-order effect(s) withheld from interpretation. All remain in the ANOVA table. Consider simple-effects analysis or planned contrasts for significant interactions.")
    st.download_button("Download reporting statements (.txt)", report,
                       "ANOVA_reporting.txt", "text/plain; charset=utf-8")

with st.expander("Calculation method"):
    st.write("For each factor subset, compute the marginal means, weight by the number of observations per marginal cell, and subtract the sums of squares of all constituent lower-order effects. All F-tests use the within-cell mean square.")
    st.latex(r"SS_{\mathrm{cells},S}=\frac{N}{m_S}\sum_{j=1}^{m_S}(\bar Y_{S,j}-\bar Y)^2")
    st.latex(r"SS_S=SS_{\mathrm{cells},S}-\sum_{\emptyset\ne T\subsetneq S}SS_T")
    st.latex(r"F_S=MS_S/MS_{\mathrm{within}}")
