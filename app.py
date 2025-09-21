"""
Job Market Insights — Enhanced Streamlit App
- Designed to work with your Kaggle DataScientist CSV (place it as DataScientist.csv or jobs.csv in the project root)
- Features included:
  * Robust column normalization and detection
  * Extraction of common technical skills from job descriptions (keyword-based)
  * Top skills, top companies, top job titles, top locations
  * Salary parsing and distribution (attempts to extract numeric ranges)
  * Interactive sidebar filters (Company, Location, Rating, Easy Apply, Title search)
  * Filtered-data download button
  * Caching where appropriate for speed
  * Clean, professional layout with Plotly charts

Instructions:
1. Save this file as `app.py` in your project folder.
2. Place your Kaggle CSV in the same folder and name it `DataScientist.csv` or `jobs.csv`.
3. Ensure your virtual environment has the required packages:
   pip install -r requirements.txt
   (requirements below)
4. Run locally: python -m streamlit run app.py

Requirements (recommended):
streamlit
pandas
numpy
plotly
python-dateutil

This app is intended as a strong portfolio piece and is purposely conservative on external dependencies so it deploys easily to App Service or other hosts.
"""

import re
import io
import os
from pathlib import Path
from datetime import datetime

import pandas as pd
import numpy as np
import streamlit as st
import plotly.express as px

# ---------------------------
# Config
# ---------------------------
st.set_page_config(page_title="Job Market Insights — Enhanced", layout="wide")

# Add a clear title and short description
st.title("Job Market Insights — Enhanced MVP")
st.markdown(
    "This interactive dashboard analyzes job postings (Data Scientist) and highlights top skills, companies, titles, locations, and salary patterns."
)

# ---------------------------
# Helpers
# ---------------------------
@st.cache_data(show_spinner=False)
def load_dataset(preferred_names=("DataScientist.csv", "jobs.csv", "jobs.csv")):
    """Try to load a local dataset by name. Return (df, path_used) or (None, None)."""
    for name in preferred_names:
        p = Path(name)
        if p.exists():
            try:
                df = pd.read_csv(p, low_memory=False)
                return df, str(p)
            except Exception:
                # try with utf-8-sig
                try:
                    df = pd.read_csv(p, encoding="utf-8-sig", low_memory=False)
                    return df, str(p)
                except Exception:
                    pass
    return None, None


COMMON_SKILLS = [
    "python", "r", "sql", "pandas", "numpy", "scikit-learn", "sklearn", "tensorflow",
    "keras", "pytorch", "spark", "hadoop", "aws", "azure", "gcp", "docker", "kubernetes",
    "tableau", "power bi", "powerbi", "excel", "nlp", "computer vision", "cv", "deep learning",
    "machine learning", "ml", "statistics", "probability", "matplotlib", "seaborn", "sas",
    "git", "api", "rest", "bash", "linux", "ci/cd", "spark", "hive", "bigquery"
]
# normalize and create regex
SKILL_REGEX = re.compile(r"\b(" + r"|".join([re.escape(s) for s in COMMON_SKILLS]) + r")\b", flags=re.IGNORECASE)


@st.cache_data(show_spinner=False)
def extract_skills_from_text(series: pd.Series, regex=SKILL_REGEX):
    """Given a pandas Series of text, return a Series of found skill tokens (lowercased) exploded."""
    s = series.fillna("").astype(str)
    found = s.str.findall(regex)
    # flatten
    exploded = found.explode().dropna().astype(str).str.lower().str.strip()
    return exploded


def parse_salary_column(series: pd.Series):
    """Attempt to parse salary values or ranges and return numeric monthly/annual estimates where possible.
    The function tries to extract numbers, and if a range appears, use the midpoint.
    Returns a pd.Series of floats or NaN.
    """
    s = series.fillna("").astype(str)
    # common patterns like 60,000 - 90,000 or $60k-$90k or 60k - 90k
    # remove currency symbols but keep spaces
    cleaned = s.str.replace(r"[^0-9kK.-]", " ", regex=True)

    # replace 'k' with 000 when standalone like 60k
    def to_number(txt):
        if not txt or txt.strip() == "":
            return np.nan
        parts = re.split(r"\s+|-", txt)
        nums = []
        for p in parts:
            p = p.strip()
            if not p:
                continue
            # handle k or K
            if re.match(r"^\d+[kK]$", p):
                nums.append(float(p[:-1]) * 1000)
            else:
                try:
                    nums.append(float(p))
                except Exception:
                    pass
        if len(nums) == 0:
            return np.nan
        # if multiple numbers, take midpoint
        return sum(nums) / len(nums)

    return cleaned.apply(to_number)


# ---------------------------
# Load data
# ---------------------------
with st.spinner("Loading dataset..."):
    df, path_used = load_dataset()

if df is None:
    st.warning("No local dataset found. Please place `DataScientist.csv` or `jobs.csv` in the project folder, or upload a file below.")
    uploaded = st.file_uploader("Upload job postings CSV file", type=["csv"])
    if uploaded is not None:
        try:
            df = pd.read_csv(uploaded, low_memory=False)
            path_used = "(uploaded)"
        except Exception as e:
            st.error(f"Could not read uploaded file: {e}")
            st.stop()
    else:
        st.stop()

st.markdown(f"**Dataset loaded** — source: `{path_used}` — rows: {len(df):,} — columns: {list(df.columns)}")

# ---------------------------
# Normalize column names and identify key columns
# ---------------------------
orig_columns = list(df.columns)
# create normalized map
norm_map = {c: c.strip().lower().replace(" ", "_").replace("-", "_") for c in orig_columns}
# rename in the dataframe copy for processing
df = df.rename(columns=norm_map)

# Detection heuristics
col_names = [c for c in df.columns]

title_col = next((c for c in col_names if any(x in c for x in ("title", "job_title", "position", "role"))), None)
company_col = next((c for c in col_names if "company" in c), None)
location_col = next((c for c in col_names if "location" in c or "city" in c or "town" in c), None)
skills_col = next((c for c in col_names if "skill" in c or "tags" in c), None)
salary_col = next((c for c in col_names if "salary" in c or "pay" in c or "ctc" in c), None)
desc_col = next((c for c in col_names if "description" in c or "job_description" in c or "jd" in c), None)
rating_col = next((c for c in col_names if "rating" in c), None)
easy_apply_col = next((c for c in col_names if "easy_apply" in c or "easyapply" in c), None)

# Provide the detection results to the user
st.write("**Detected columns:**")
st.write({
    "title": title_col,
    "company": company_col,
    "location": location_col,
    "skills": skills_col,
    "salary": salary_col,
    "description": desc_col,
    "rating": rating_col,
    "easy_apply": easy_apply_col,
})

# ---------------------------
# If no skills column, extract skills from description (keyword method)
# ---------------------------
if skills_col is None and desc_col is not None:
    st.info("No explicit skills column found — extracting common skills from job descriptions (keyword-based).")
    skills_series = extract_skills_from_text(df[desc_col])
else:
    if skills_col is not None:
        skills_series = extract_skills_from_text(df[skills_col])
    else:
        skills_series = pd.Series(dtype=str)

# ---------------------------
# Add parsed salary column
# ---------------------------
if salary_col is not None:
    with st.spinner("Parsing salary information..."):
        parsed_salary = parse_salary_column(df[salary_col])
        df["_parsed_salary"] = parsed_salary
else:
    df["_parsed_salary"] = np.nan

# ---------------------------
# Sidebar filters
# ---------------------------
st.sidebar.header("Filters")
# Company filter
company_options = ["(All)"]
if company_col is not None:
    company_options += sorted(df[company_col].dropna().unique().tolist())
company_choice = st.sidebar.selectbox("Company", options=company_options)

# Location filter
location_options = ["(All)"]
if location_col is not None:
    location_options += sorted(df[location_col].dropna().unique().tolist())
location_choice = st.sidebar.selectbox("Location", options=location_options)

# Rating filter
min_rating = None
if rating_col is not None:
    try:
        min_rating = st.sidebar.slider("Minimum company rating", int(np.nanmin(df[rating_col].dropna())), int(np.nanmax(df[rating_col].dropna())), int(np.nanmin(df[rating_col].dropna())))
    except Exception:
        min_rating = None

# Easy apply
easy_apply_choice = None
if easy_apply_col is not None:
    easy_apply_choice = st.sidebar.selectbox("Easy Apply", options=["(All)", "Yes", "No"]) 

# Title search
title_search = st.sidebar.text_input("Title contains (search)")

# Salary slider
if df["_parsed_salary"].notna().any():
    min_sal = int(np.nanmin(df["_parsed_salary"].dropna()))
    max_sal = int(np.nanmax(df["_parsed_salary"].dropna()))
    sal_range = st.sidebar.slider("Parsed salary (approx)", min_sal, max_sal, (min_sal, min_sal + (max_sal - min_sal) // 4))
else:
    sal_range = None

# Apply filters to a working copy
filtered = df.copy()
if company_choice != "(All)":
    filtered = filtered[filtered[company_col] == company_choice]
if location_choice != "(All)":
    filtered = filtered[filtered[location_col] == location_choice]
if min_rating is not None and rating_col is not None:
    filtered = filtered[filtered[rating_col] >= min_rating]
if easy_apply_choice is not None and easy_apply_col is not None and easy_apply_choice != "(All)":
    val = True if easy_apply_choice == "Yes" else False
    filtered = filtered[filtered[easy_apply_col].astype(str).str.lower().str.contains(str(val).lower())]
if title_search:
    filtered = filtered[filtered[title_col].fillna("").str.lower().str.contains(title_search.lower())]
if sal_range is not None and df["_parsed_salary"].notna().any():
    filtered = filtered[filtered["_parsed_salary"].between(sal_range[0], sal_range[1])]

# show top KPIs
col_kpi1, col_kpi2, col_kpi3, col_kpi4 = st.columns(4)
col_kpi1.metric("Total postings (filtered)", f"{len(filtered):,}")
col_kpi2.metric("Unique companies", f"{filtered[company_col].nunique() if company_col in filtered else 0}")
col_kpi3.metric("Unique locations", f"{filtered[location_col].nunique() if location_col in filtered else 0}")
median_salary = int(filtered["_parsed_salary"].median()) if filtered["_parsed_salary"].notna().any() else "N/A"
col_kpi4.metric("Median parsed salary", f"{median_salary}")

st.markdown("---")

# ---------------------------
# Visualizations
# ---------------------------
left_col, right_col = st.columns((2, 1))

with left_col:
    st.subheader("Top Skills")
    if not skills_series.empty:
        skill_counts = skills_series.value_counts().head(30)
        fig_sk = px.bar(skill_counts.sort_values(ascending=True), x=skill_counts.sort_values(ascending=True).values, y=skill_counts.sort_values(ascending=True).index, orientation='h', labels={'x':'Count','y':'Skill'}, height=650)
        st.plotly_chart(fig_sk, use_container_width=True)
    else:
        st.info("No skills data available. Consider adding a 'skills' column or provide richer job descriptions.")

    st.subheader("Top Job Titles")
    if title_col is not None:
        top_titles = filtered[title_col].fillna("Unknown").value_counts().head(20)
        fig_title = px.bar(top_titles.sort_values(ascending=True), x=top_titles.sort_values(ascending=True).values, y=top_titles.sort_values(ascending=True).index, orientation='h', labels={'x':'Count','y':'Job Title'}, height=500)
        st.plotly_chart(fig_title, use_container_width=True)

with right_col:
    st.subheader("Top Companies")
    if company_col is not None:
        comp_counts = filtered[company_col].fillna("Unknown").value_counts().head(20)
        fig_comp = px.bar(comp_counts.sort_values(ascending=True), x=comp_counts.sort_values(ascending=True).values, y=comp_counts.sort_values(ascending=True).index, orientation='h', labels={'x':'Count','y':'Company'}, height=350)
        st.plotly_chart(fig_comp, use_container_width=True)
    else:
        st.info("No company column detected.")

    st.subheader("Locations")
    if location_col is not None:
        loc_counts = filtered[location_col].fillna("Unknown").value_counts().head(20)
        fig_loc = px.bar(loc_counts.sort_values(ascending=True), x=loc_counts.sort_values(ascending=True).values, y=loc_counts.sort_values(ascending=True).index, orientation='h', labels={'x':'Count','y':'Location'}, height=350)
        st.plotly_chart(fig_loc, use_container_width=True)
    else:
        st.info("No location column detected.")

st.markdown("---")

# Salary distribution
st.subheader("Salary distribution (parsed values)")
if filtered["_parsed_salary"].notna().any():
    fig_sal = px.histogram(filtered, x="_parsed_salary", nbins=40, labels={"_parsed_salary":"Parsed Salary"}, title="Parsed salary distribution")
    st.plotly_chart(fig_sal, use_container_width=True)
else:
    st.info("No parsable salary values found in the dataset.")

st.markdown("---")

# Table and download
st.subheader("Filtered data sample")
st.dataframe(filtered.head(100))

# CSV download
@st.cache_data
def convert_df_to_csv(df_in: pd.DataFrame) -> bytes:
    return df_in.to_csv(index=False).encode('utf-8')

csv_bytes = convert_df_to_csv(filtered)
st.download_button("Download filtered data (CSV)", csv_bytes, file_name=f"job_insights_filtered_{datetime.now().strftime('%Y%m%d_%H%M')}.csv")

st.markdown("---")

st.caption("This enhanced MVP is intended to be a starting point. For production use, consider: richer NLP-based skill extraction, managed secrets for blob/database access, authentication, and CI/CD deployment.")
