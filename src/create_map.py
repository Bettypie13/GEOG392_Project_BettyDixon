import os
import pandas as pd
import folium

# Read the processed CSV datasets
sites = pd.read_csv("data/processed/site_summary.csv")
remains = pd.read_csv("data/processed/goat_remains_geo.csv")
symbolism = pd.read_csv("data/processed/symbolism_geo.csv")

# Create the map without default tiles so it does not request blocked external tiles
goat_map = folium.Map(location=[38, 33], zoom_start=7, tiles=None)

# Add local Natural Earth vector boundaries
folium.GeoJson("data/raw/ne_50m_admin_0_countries.geojson", name="Countries").add_to(goat_map)

# Add physical geography layers (lakes and rivers)
folium.GeoJson("data/raw/ne_50m_lakes.geojson", name="Lakes").add_to(goat_map)
folium.GeoJson("data/raw/ne_50m_rivers_lake_centerlines.geojson", name="Rivers").add_to(goat_map)

# Toggleable feature group for all-date archaeological goat remains sites
remains_layer = folium.FeatureGroup(name="Goat Remains").add_to(goat_map)

# plot each site from site_summary.csv as a green circle marker
for _, row in sites.iterrows():
    nisp_formatted = f"{int(row['Capra_NISP']):,}"
    start_bce = abs(int(row["Start_Year_remains"]))
    end_bce = abs(int(row["End_Year_remains"]))

    remains_popup = (
        f"<b>{row['Site']}</b><br>"
        f"Capra specimens (NISP): {nisp_formatted}<br>"
        f"Evidence date range: {start_bce}–{end_bce} BCE"
    )

    folium.CircleMarker(
        location=[row["Latitude"], row["Longitude"]],
        radius=6,
        color="#2E8B57",
        fill=True,
        fill_color="#2E8B57",
        fill_opacity=0.8,
        popup=folium.Popup(remains_popup, max_width=260),
        tooltip=row["Site"],
    ).add_to(remains_layer)

# Toggleable feature group for all-date sites with goat symbolism
symbolism_layer = folium.FeatureGroup(name="Goat Symbolism").add_to(goat_map)

# Plot gold rings only for sites where Symbol_Count > 0
for _, row in sites.iterrows():
    if row["Symbol_Count"] > 0:
        sym_count = int(row["Symbol_Count"])
        sym_start_bce = abs(int(row["Start_Year_symbolism"]))
        sym_end_bce = abs(int(row["End_Year_symbolism"]))

        symbolism_popup = (
            f"<b>{row['Site']}</b><br>"
            f"Documented symbolic records: {sym_count}<br>"
            f"Evidence date range: {sym_start_bce}–{sym_end_bce} BCE"
        )

        folium.CircleMarker(
            location=[row["Latitude"], row["Longitude"]],
            radius=10,
            color="#B8860B",
            fill=False,
            weight=3,
            popup=folium.Popup(symbolism_popup, max_width=260),
            tooltip=row["Site"],
        ).add_to(symbolism_layer)

# Chronological windows (1,000-year analytical intervals)
time_windows = [
    ("8500–7500 BCE", -8500, -7500),
    ("7500–6500 BCE", -7500, -6500),
    ("6500–5500 BCE", -6500, -5500),
    ("5500–4500 BCE", -5500, -4500),
]

for label, win_start, win_end in time_windows:
    # Filter goat remains overlapping this window, then group by site
    rem_fg = folium.FeatureGroup(name=f"Remains ({label})", show=False).add_to(goat_map)
    matching_remains = remains[
        (remains["Start_Year"] <= win_end) & (remains["End_Year"] >= win_start)
    ]

    for site_id, group in matching_remains.groupby("Site_ID"):
        first = group.iloc[0]

        lines = []
        for _, row in group.iterrows():
            start_bce = abs(int(row["Start_Year"]))
            end_bce = abs(int(row["End_Year"]))
            nisp_val = f"{int(row['Capra_NISP']):,}"
            phase_label = row["Phase"] if "Phase" in group.columns and pd.notna(row["Phase"]) else "Record"
            lines.append(f"- {phase_label}: {start_bce}–{end_bce} BCE | NISP: {nisp_val}")

        records_html = "<br>".join(lines)
        popup_html = (
            f"<b>{first['Site']}</b><br>"
            f"Relevant archaeological records:<br>"
            f"{records_html}<br>"
            f"<i>Records overlap the selected time window.</i>"
        )

        folium.CircleMarker(
            location=[first["Latitude"], first["Longitude"]],
            radius=5,
            color="#2E8B57",
            fill=True,
            fill_color="#2E8B57",
            fill_opacity=0.75,
            popup=folium.Popup(popup_html, max_width=320),
            tooltip=first["Site"],
        ).add_to(rem_fg)

    # Filter goat symbolism overlapping this window, then group by site
    sym_fg = folium.FeatureGroup(name=f"Symbolism ({label})", show=False).add_to(goat_map)
    matching_symbolism = symbolism[
        (symbolism["Start_Year"] <= win_end) & (symbolism["End_Year"] >= win_start)
    ]

    for site_id, group in matching_symbolism.groupby("Site_ID"):
        first = group.iloc[0]

        lines = []
        for _, row in group.iterrows():
            start_bce = abs(int(row["Start_Year"]))
            end_bce = abs(int(row["End_Year"]))
            lines.append(
                f"- {row['Symbol_ID']} ({row['Evidence_Type']}): "
                f"{start_bce}–{end_bce} BCE | Source: {row['Source_ID']}"
            )

        records_html = "<br>".join(lines)
        popup_html = (
            f"<b>{first['Site']}</b><br>"
            f"Relevant symbolic records:<br>"
            f"{records_html}<br>"
            f"<i>Records overlap the selected time window.</i>"
        )

        folium.CircleMarker(
            location=[first["Latitude"], first["Longitude"]],
            radius=9,
            color="#DAA520",
            fill=False,
            weight=2.5,
            popup=folium.Popup(popup_html, max_width=340),
            tooltip=first["Site"],
        ).add_to(sym_fg)

# Add layer toggle control
folium.LayerControl().add_to(goat_map)

# Ensure outputs directory exists and save the map as the very last step
os.makedirs("outputs", exist_ok=True)
goat_map.save("outputs/goat_map.html")