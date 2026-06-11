import os
import json
import pandas as pd
import streamlit as st
import plotly.express as px

# ----------------------------------------------------
# Page setup
# ----------------------------------------------------

st.set_page_config(
    page_title="Illinois Hazard Risk Dashboard",
    layout="wide"
)

st.title("Illinois Natural Hazard Risk Dashboard")
st.caption("GIS-enabled prototype with direct data upload and automatic visualization")

# ----------------------------------------------------
# Helper functions
# ----------------------------------------------------

def clean_county_name(name):
    """Clean county names so 'Cook County' becomes 'Cook'."""
    if pd.isna(name):
        return None

    name = str(name)
    name = name.replace(" County", "")
    name = name.replace(" county", "")
    name = name.strip()

    return name


def load_county_geojson(path="data/illinois_counties.geojson"):
    """Load Illinois county GeoJSON safely."""
    if not os.path.exists(path):
        return None

    try:
        with open(path, "r", encoding="utf-8") as file:
            content = file.read().strip()

        if not content:
            st.warning("GeoJSON file is empty. Replace it with a valid Illinois county GeoJSON.")
            return None

        geojson_data = json.loads(content)

    except json.JSONDecodeError:
        st.error(
            "The GeoJSON file is not valid JSON. You may have downloaded an HTML page, ZIP file, "
            "or blank file instead of a real GeoJSON."
        )
        return None

    for feature in geojson_data.get("features", []):
        props = feature.get("properties", {})

        possible_fields = [
            "NAME",
            "Name",
            "name",
            "COUNTY",
            "COUNTY_NAME",
            "COUNTY_NAM",
            "NAMELSAD",
            "CountyName"
        ]

        county_name = None

        for field in possible_fields:
            if field in props:
                county_name = props[field]
                break

        props["county_clean"] = clean_county_name(county_name)

    return geojson_data


def add_coordinates(df):
    """Fallback point-map coordinates for selected Illinois counties."""
    county_coordinates = {
        "Cook": {"latitude": 41.7377, "longitude": -87.6976},
        "DuPage": {"latitude": 41.8244, "longitude": -88.0901},
        "Will": {"latitude": 41.5055, "longitude": -88.0901},
        "Sangamon": {"latitude": 39.7817, "longitude": -89.6501},
        "Jackson": {"latitude": 37.7861, "longitude": -89.3812},
        "Alexander": {"latitude": 37.1917, "longitude": -89.3376},
    }

    df = df.copy()

    if "latitude" not in df.columns:
        df["latitude"] = df["county"].map(
            lambda x: county_coordinates.get(str(x), {}).get("latitude")
        )

    if "longitude" not in df.columns:
        df["longitude"] = df["county"].map(
            lambda x: county_coordinates.get(str(x), {}).get("longitude")
        )

    return df


# ----------------------------------------------------
# Built-in sample data
# ----------------------------------------------------

sample_risk_df = pd.DataFrame({
    "county": [
        "Cook", "DuPage", "Will", "Sangamon", "Jackson", "Alexander",
        "Cook", "DuPage", "Will", "Sangamon", "Jackson", "Alexander"
    ],
    "region": [
        "Northeast", "Northeast", "Northeast", "Central", "Southern", "Southern",
        "Northeast", "Northeast", "Northeast", "Central", "Southern", "Southern"
    ],
    "hazard": [
        "Flooding", "Flooding", "Flooding", "Flooding", "Flooding", "Flooding",
        "Heat Wave", "Heat Wave", "Heat Wave", "Heat Wave", "Heat Wave", "Heat Wave"
    ],
    "risk_score": [
        4.8, 3.9, 4.1, 3.4, 4.3, 4.6,
        4.7, 3.8, 4.0, 3.9, 4.1, 4.4
    ],
    "risk_level": [
        "Very High", "High", "High", "Medium", "High", "Very High",
        "Very High", "High", "High", "High", "High", "Very High"
    ],
    "svi_score": [
        0.82, 0.45, 0.51, 0.48, 0.71, 0.88,
        0.82, 0.45, 0.51, 0.48, 0.71, 0.88
    ]
})

sample_actions_df = pd.DataFrame({
    "hazard": [
        "Flooding", "Flooding", "Flooding",
        "Heat Wave", "Heat Wave"
    ],
    "action": [
        "Stormwater upgrades",
        "Buyouts and elevation",
        "Nature-based floodplain restoration",
        "Cooling center coordination",
        "Heat preparedness outreach"
    ],
    "lead_agency": [
        "IDNR / Local",
        "IEMA-OHS / Local",
        "IDNR",
        "IEMA-OHS / Local",
        "IDPH"
    ],
    "priority": [
        "High", "High", "Medium", "High", "High"
    ],
    "status": [
        "Planning", "In Progress", "Planning", "Planning", "Not Started"
    ],
    "funding": [
        "BRIC / HMGP",
        "HMGP / FMA",
        "BRIC / State",
        "State / Local",
        "Public Health Funding"
    ]
})

# ----------------------------------------------------
# Load CSV files
# ----------------------------------------------------

risk_path = "data/county_risk.csv"
actions_path = "data/mitigation_actions.csv"

if os.path.exists(risk_path):
    risk_df = pd.read_csv(risk_path)
else:
    risk_df = sample_risk_df

if os.path.exists(actions_path):
    actions_df = pd.read_csv(actions_path)
else:
    actions_df = sample_actions_df

risk_df = add_coordinates(risk_df)

# ----------------------------------------------------
# Sidebar: data upload
# ----------------------------------------------------

st.sidebar.header("1. Add / Update Data")

uploaded_risk_file = st.sidebar.file_uploader(
    "Upload county risk CSV",
    type=["csv"]
)

uploaded_actions_file = st.sidebar.file_uploader(
    "Upload mitigation actions CSV",
    type=["csv"]
)

uploaded_geojson_file = st.sidebar.file_uploader(
    "Upload Illinois counties GeoJSON",
    type=["geojson", "json"]
)

if uploaded_risk_file is not None:
    risk_df = pd.read_csv(uploaded_risk_file)
    risk_df = add_coordinates(risk_df)
    st.sidebar.success("County risk data uploaded.")

if uploaded_actions_file is not None:
    actions_df = pd.read_csv(uploaded_actions_file)
    st.sidebar.success("Mitigation actions data uploaded.")

with st.sidebar.expander("Required county risk columns"):
    st.write("county, region, hazard, risk_score, risk_level, svi_score")

with st.sidebar.expander("Required mitigation action columns"):
    st.write("hazard, action, lead_agency, priority, status, funding")

# ----------------------------------------------------
# Sidebar: filters
# ----------------------------------------------------

st.sidebar.header("2. Dashboard Filters")

selected_hazard = st.sidebar.selectbox(
    "Select Hazard",
    sorted(risk_df["hazard"].dropna().unique())
)

selected_regions = st.sidebar.multiselect(
    "Select Region",
    sorted(risk_df["region"].dropna().unique()),
    default=sorted(risk_df["region"].dropna().unique())
)

# ----------------------------------------------------
# Create filtered data
# ----------------------------------------------------

filtered_risk = risk_df[
    (risk_df["hazard"] == selected_hazard) &
    (risk_df["region"].isin(selected_regions))
].copy()

filtered_actions = actions_df[
    actions_df["hazard"] == selected_hazard
].copy()

# ----------------------------------------------------
# KPI cards
# ----------------------------------------------------

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric("Counties Shown", len(filtered_risk))

with col2:
    high_counties = filtered_risk[
        filtered_risk["risk_level"].isin(["High", "Very High"])
    ]
    st.metric("High / Very High Risk", len(high_counties))

with col3:
    avg_risk = filtered_risk["risk_score"].mean()
    st.metric("Average Risk Score", round(avg_risk, 2) if not pd.isna(avg_risk) else "N/A")

with col4:
    avg_svi = filtered_risk["svi_score"].mean()
    st.metric("Average SVI Score", round(avg_svi, 2) if not pd.isna(avg_svi) else "N/A")

# ----------------------------------------------------
# Load GeoJSON
# ----------------------------------------------------

if uploaded_geojson_file is not None:
    try:
        county_geojson = json.load(uploaded_geojson_file)

        for feature in county_geojson.get("features", []):
            props = feature.get("properties", {})

            possible_fields = [
                "NAME",
                "Name",
                "name",
                "COUNTY",
                "COUNTY_NAME",
                "COUNTY_NAM",
                "NAMELSAD",
                "CountyName"
            ]

            county_name = None

            for field in possible_fields:
                if field in props:
                    county_name = props[field]
                    break

            props["county_clean"] = clean_county_name(county_name)

        st.sidebar.success("County GeoJSON uploaded.")

    except Exception:
        st.sidebar.error("Uploaded GeoJSON could not be read.")
        county_geojson = None
else:
    county_geojson = load_county_geojson()

# ----------------------------------------------------
# GIS county polygon map
# ----------------------------------------------------

st.subheader("GIS County Risk Map")

filtered_risk["county_clean"] = filtered_risk["county"].apply(clean_county_name)

if county_geojson is not None:
    gis_fig = px.choropleth_mapbox(
        filtered_risk,
        geojson=county_geojson,
        locations="county_clean",
        featureidkey="properties.county_clean",
        color="risk_score",
        hover_name="county",
        hover_data={
            "region": True,
            "hazard": True,
            "risk_level": True,
            "risk_score": True,
            "svi_score": True,
            "county_clean": False
        },
        color_continuous_scale="YlOrRd",
        mapbox_style="open-street-map",
        zoom=5,
        center={"lat": 40.0, "lon": -89.2},
        opacity=0.75,
        height=550,
        title=f"Illinois County-Level {selected_hazard} Risk"
    )

    gis_fig.update_layout(
        margin={"r": 0, "t": 40, "l": 0, "b": 0}
    )

    st.plotly_chart(gis_fig, width="stretch")

else:
    st.warning(
        "No valid Illinois county GeoJSON found. Showing fallback point map instead."
    )

    map_df = filtered_risk.dropna(subset=["latitude", "longitude"])

    if not map_df.empty:
        point_fig = px.scatter_mapbox(
            map_df,
            lat="latitude",
            lon="longitude",
            size="risk_score",
            color="risk_level",
            hover_name="county",
            hover_data={
                "region": True,
                "hazard": True,
                "risk_score": True,
                "svi_score": True,
                "latitude": False,
                "longitude": False,
            },
            zoom=5,
            height=500,
            title=f"Fallback GIS Point Map: {selected_hazard} Risk by County"
        )

        point_fig.update_layout(
            mapbox_style="open-street-map",
            margin={"r": 0, "t": 40, "l": 0, "b": 0}
        )

        st.plotly_chart(point_fig, width="stretch")

# ----------------------------------------------------
# Risk chart
# ----------------------------------------------------

st.subheader(f"{selected_hazard} Risk by County")

bar_fig = px.bar(
    filtered_risk,
    x="county",
    y="risk_score",
    color="risk_level",
    hover_data=["region", "svi_score"],
    title=f"County-Level {selected_hazard} Risk Scores"
)

st.plotly_chart(bar_fig, width="stretch")

# ----------------------------------------------------
# Tables
# ----------------------------------------------------

left, right = st.columns(2)

with left:
    st.subheader("County Risk Table")
    st.dataframe(filtered_risk, width="stretch")

with right:
    st.subheader("Priority Mitigation Actions")
    st.dataframe(filtered_actions, width="stretch")

# ----------------------------------------------------
# Download filtered data
# ----------------------------------------------------

st.subheader("Download Filtered Data")

csv_download = filtered_risk.to_csv(index=False).encode("utf-8")

st.download_button(
    label="Download filtered county risk data",
    data=csv_download,
    file_name=f"{selected_hazard.lower().replace(' ', '_')}_county_risk.csv",
    mime="text/csv"
)

# ----------------------------------------------------
# Dashboard interpretation
# ----------------------------------------------------

st.subheader("Dashboard Interpretation")

if selected_hazard == "Flooding":
    st.info(
        "Flooding risk should be prioritized where high hazard exposure overlaps with high social vulnerability. "
        "Recommended mitigation actions include stormwater upgrades, buyouts/elevation, nature-based solutions, "
        "and improved public warning systems."
    )
elif selected_hazard == "Heat Wave":
    st.info(
        "Heat wave risk should be prioritized where high temperatures overlap with vulnerable populations, "
        "including older adults, low-income households, renters, and communities with limited access to cooling resources."
    )
else:
    st.info(
        "This dashboard helps identify where hazard risk, social vulnerability, and mitigation needs overlap."
    )
