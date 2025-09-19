import streamlit as st
import pandas as pd
import plotly.express as px
import requests
import numpy as np
from datetime import datetime

st.set_page_config(
	page_title="COVID-19 Dashboard",
	page_icon="🦠",
	layout="wide",
	initial_sidebar_state="expanded",
)

st.title("🦠 COVID-19 Data Dashboard")
st.caption("Data via disease.sh (Worldometers/JHU/NYTimes). Built with Streamlit and Pandas.")

@st.cache_data(ttl=3600)
def fetch_global_data() -> dict:
	url = "https://disease.sh/v3/covid-19/all"
	resp = requests.get(url)
	resp.raise_for_status()
	return resp.json()

@st.cache_data(ttl=3600)
def fetch_country_data() -> pd.DataFrame:
	url = "https://disease.sh/v3/covid-19/countries"
	resp = requests.get(url)
	resp.raise_for_status()
	return pd.DataFrame(resp.json())

@st.cache_data(ttl=3600)
def fetch_historical_data(country: str = "all", days: int = 30) -> dict:
	url = f"https://disease.sh/v3/covid-19/historical/{country}?lastdays={days}"
	resp = requests.get(url)
	resp.raise_for_status()
	return resp.json()

with st.sidebar:
	st.title("🔍 Filters")
	view_type = st.selectbox("Select View", ["Global Overview", "Country Analysis", "Historical Trends"], index=0)
	selected_country = None
	days = 30
	if view_type in ("Country Analysis", "Historical Trends"):
		countries_df_sidebar = fetch_country_data()
		country_list = countries_df_sidebar["country"].dropna().sort_values().tolist()
		selected_country = st.selectbox("Select Country", country_list, index=country_list.index("India") if "India" in country_list else 0)
		if view_type == "Historical Trends":
			days = st.slider("Days of history", min_value=7, max_value=180, value=30, step=1)

# Key metrics
try:
	global_data = fetch_global_data()
	col1, col2, col3, col4 = st.columns(4)
	col1.metric("Total Cases", f"{global_data['cases']:,}")
	col2.metric("Deaths", f"{global_data['deaths']:,}")
	col3.metric("Recovered", f"{global_data['recovered']:,}")
	col4.metric("Active Cases", f"{global_data['active']:,}")
except Exception as e:
	st.error(f"Failed to load global metrics: {e}")

st.markdown("---")

if view_type in ("Global Overview", "Country Analysis"):
	try:
		countries_df = fetch_country_data()
		# Basic bar: Top 10 by cases
		top_cases = countries_df.sort_values("cases", ascending=False).head(10)
		fig_cases_bar = px.bar(top_cases, x="country", y="cases", title="Top 10 Countries by Cases")
		st.plotly_chart(fig_cases_bar, use_container_width=True)

		# Additional bars: deaths and active
		col_bar1, col_bar2 = st.columns(2)
		with col_bar1:
			top_deaths = countries_df.sort_values("deaths", ascending=False).head(10)
			fig_deaths_bar = px.bar(top_deaths, x="country", y="deaths", title="Top 10 by Deaths")
			st.plotly_chart(fig_deaths_bar, use_container_width=True)
		with col_bar2:
			top_active = countries_df.sort_values("active", ascending=False).head(10)
			fig_active_bar = px.bar(top_active, x="country", y="active", title="Top 10 by Active Cases")
			st.plotly_chart(fig_active_bar, use_container_width=True)

		# Scatter bubble: cases vs deaths sized by population
		if {"cases", "deaths", "population"}.issubset(countries_df.columns):
			fig_bubble = px.scatter(
				countries_df,
				x="cases",
				y="deaths",
				size="population",
				hover_name="country",
				title="Cases vs Deaths (Bubble size = Population)",
				size_max=40,
			)
			st.plotly_chart(fig_bubble, use_container_width=True)

		# Choropleth by ISO3 and cases per million if available
		if "countryInfo" in countries_df.columns:
			iso3 = countries_df["countryInfo"].apply(lambda x: x.get("iso3") if isinstance(x, dict) else None)
			countries_df = countries_df.assign(iso3=iso3)
			color_col = "casesPerOneMillion" if "casesPerOneMillion" in countries_df.columns else "cases"
			fig_map = px.choropleth(
				countries_df.dropna(subset=["iso3"]),
				locations="iso3",
				color=color_col,
				hover_name="country",
				title=f"Choropleth: {color_col}",
				color_continuous_scale="Reds",
			)
			st.plotly_chart(fig_map, use_container_width=True)
	except Exception as e:
		st.error(f"Failed to load country data: {e}")

if view_type == "Country Analysis" and selected_country:
	st.subheader(f"Country: {selected_country}")
	row = countries_df[countries_df["country"] == selected_country]
	if not row.empty:
		c1, c2, c3 = st.columns(3)
		c1.metric("Cases", f"{int(row.iloc[0]['cases']):,}")
		c2.metric("Deaths", f"{int(row.iloc[0]['deaths']):,}")
		c3.metric("Recovered", f"{int(row.iloc[0]['recovered']):,}")

		# Breakdown pie: active/recovered/deaths
		vals = [int(row.iloc[0]["active"]), int(row.iloc[0]["recovered"]), int(row.iloc[0]["deaths"])]
		labels = ["Active", "Recovered", "Deaths"]
		fig_pie = px.pie(values=vals, names=labels, title=f"{selected_country} Breakdown")
		st.plotly_chart(fig_pie, use_container_width=True)

		st.dataframe(
			row[["country", "cases", "todayCases", "deaths", "todayDeaths", "recovered", "active", "critical"]],
			use_container_width=True,
		)

if view_type == "Historical Trends" and selected_country:
	st.subheader(f"Historical Trends: {selected_country}")
	try:
		data = fetch_historical_data(selected_country, days)
		# disease.sh returns {timeline: {cases: {date: value}, deaths: {...}, recovered: {...}}}
		timeline = data.get("timeline", {})
		cases = timeline.get("cases", {})
		deaths = timeline.get("deaths", {})
		recovered = timeline.get("recovered", {})
		if cases:
			df_t = pd.DataFrame({
				"date": pd.to_datetime(list(cases.keys()), format="%m/%d/%y"),
				"cases": list(cases.values()),
				"deaths": list(deaths.values()) if deaths else None,
				"recovered": list(recovered.values()) if recovered else None,
			})
			df_t = df_t.sort_values("date").reset_index(drop=True)

			# Cumulative trends
			fig_cum = px.line(df_t, x="date", y=["cases", "deaths", "recovered"], title=f"{selected_country} - {days} Day Cumulative Trends")
			st.plotly_chart(fig_cum, use_container_width=True)

			# Daily new cases and 7-day rolling average
			df_t["new_cases"] = df_t["cases"].diff().clip(lower=0)
			df_t["new_cases_ma7"] = df_t["new_cases"].rolling(window=7, min_periods=1).mean()
			fig_daily = px.line(df_t, x="date", y=["new_cases", "new_cases_ma7"], title=f"{selected_country} - Daily New Cases (7-day avg)")
			st.plotly_chart(fig_daily, use_container_width=True)
		else:
			st.info("No historical timeline available for this country.")
	except Exception as e:
		st.error(f"Failed to load historical data: {e}")

st.markdown("---")

try:
	countries_df_all = fetch_country_data()
	st.subheader("Country Data Table")
	st.dataframe(
		countries_df_all[["country", "cases", "deaths", "recovered", "active", "todayCases", "todayDeaths", "critical"]].sort_values("cases", ascending=False),
		use_container_width=True,
	)
except Exception as e:
	st.error(f"Failed to load full table: {e}")
