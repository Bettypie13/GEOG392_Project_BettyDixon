import os
import pandas as pd
import folium

# Read Sources worksheet and map Source_ID -> URL
sources = pd.read_excel("data/processed/Goat_Evidence.xlsx", sheet_name="Sources")
source_urls = sources.set_index("Source_ID")["URL"].to_dict()


def make_link(src_id):
    if pd.isna(src_id) or str(src_id).strip() == "":
        return "N/A"
    key = str(src_id).strip()
    url = source_urls.get(key)
    if pd.notna(url) and str(url).strip() != "":
        return f'<a href="{str(url).strip()}" target="_blank">{key}</a>'
    return key


# Read the processed CSV datasets
sites = pd.read_csv("data/processed/site_summary.csv")
remains = pd.read_csv("data/processed/goat_remains_geo.csv")
symbolism = pd.read_csv("data/processed/symbolism_geo.csv")

# Calculate pooled relative goat abundance for each site
valid_remains = remains.dropna(subset=["Four_Taxa_NISP"])

site_abundance = valid_remains.groupby("Site_ID", as_index=False).agg({
    "Capra_NISP": "sum",
    "Four_Taxa_NISP": "sum"
})

site_abundance["Capra_Percent"] = (
    site_abundance["Capra_NISP"] / site_abundance["Four_Taxa_NISP"] * 100
)

sites = sites.merge(
    site_abundance[["Site_ID", "Capra_Percent"]],
    on="Site_ID",
    how="left"
)

# Assign marker sizes based on relative abundance
def marker_radius(percent):
    if pd.isna(percent) or percent < 2:
        return 6
    elif percent < 5:
        return 9
    else:
        return 12
    
# Create the map without default tiles and with an automatic scale bar
goat_map = folium.Map(location=[38, 33], zoom_start=7, tiles=None, control_scale=True)

# Add local Natural Earth vector boundaries
folium.GeoJson(
    "data/raw/ne_50m_admin_0_countries.geojson",
    name="Countries",
    style_function=lambda x: {
        "fillColor": "#E8DFC8",
        "color": "#9C917D",
        "weight": 0.8,
        "fillOpacity": 1,
    },
).add_to(goat_map)

# Add physical geography layers (lakes and rivers)
folium.GeoJson(
    "data/raw/ne_50m_lakes.geojson",
    name="Lakes",
    style_function=lambda x: {
        "fillColor": "#7199AE",
        "color": "#7199AE",
        "weight": 1,
        "fillOpacity": 1,
    },
).add_to(goat_map)

folium.GeoJson(
    "data/raw/ne_50m_rivers_lake_centerlines.geojson",
    name="Rivers",
    style_function=lambda x: {
        "color": "#7199AE",
        "weight": 1.2,
    },
).add_to(goat_map)

# Toggleable feature group for all-date archaeological goat remains sites
remains_layer = folium.FeatureGroup(name="Goat Remains").add_to(goat_map)

# Plot each site from site_summary.csv as a green circle marker
for _, row in sites.iterrows():
    nisp_formatted = f"{int(row['Capra_NISP']):,}"
    start_bce = abs(int(row["Start_Year_remains"]))
    end_bce = abs(int(row["End_Year_remains"]))
    
    percent = row["Capra_Percent"]
    radius = marker_radius(percent)

    if pd.isna(percent):
        marker_color = "#808080"
        abundance_text = "Unavailable"
    else:
        marker_color = "#2E8B57"
        abundance_text = f"{percent:.2f}%"
    remains_popup = (
        f"<b>{row['Site']}</b><br>"
        f"Capra specimens (NISP): {nisp_formatted}<br>"
        f"Pooled relative abundance: {abundance_text}<br>"
        f"Evidence date range: {start_bce}–{end_bce} BCE"
    )

    folium.CircleMarker(
        location=[row["Latitude"], row["Longitude"]],
        radius=radius,
        color=marker_color,
        fill=True,
        fill_color=marker_color,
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
            radius=marker_radius(row["Capra_Percent"]) + 3,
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
            count_link = make_link(row.get("Count_Source"))
            date_link = make_link(row.get("Date_Source"))
            lines.append(
                f"- {phase_label}: {start_bce}–{end_bce} BCE | NISP: {nisp_val} "
                f"(Count: {count_link} | Date: {date_link})"
            )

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
            desc = row["Description"] if "Description" in group.columns and pd.notna(row["Description"]) else "No description"
            sym_link = make_link(row.get("Source_ID"))
            date_link = make_link(row.get("Date_Source_ID"))
            lines.append(
                f"- <b>{row['Symbol_ID']}</b> | {row['Evidence_Type']} | "
                f"{start_bce}–{end_bce} BCE | Source: {sym_link} "
                f"(Date: {date_link})<br>"
                f"&nbsp;&nbsp;<i>{desc}</i>"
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
            color="#B8860B",
            fill=False,
            weight=2.5,
            popup=folium.Popup(popup_html, max_width=380),
            tooltip=first["Site"],
        ).add_to(sym_fg)

# Add layer toggle control
folium.LayerControl().add_to(goat_map)

# Add HTML title, legend, instructions, and attribution panel
scale_style_html = """
<style>
.leaflet-bottom.leaflet-left .leaflet-control-scale {
    position: fixed !important;
    bottom: 72px !important;
    left: 334px !important;
    margin: 0 !important;
    z-index: 9999 !important;
    background-color: rgba(252, 249, 242, 0.95);
    border: 1px solid #9C917D;
    border-radius: 6px;
    padding: 6px 8px;
    box-shadow: 0 2px 6px rgba(0, 0, 0, 0.15);
}
</style>
"""
goat_map.get_root().html.add_child(folium.Element(scale_style_html))
legend_html = """
<div style="
    position: fixed;
    bottom: 72px;
    left: 12px;
    width: 310px;
    z-index: 9999;
    background-color: rgba(252, 249, 242, 0.95);
    border: 1px solid #9C917D;
    border-radius: 6px;
    padding: 12px 14px;
    font-family: Georgia, serif;
    font-size: 12px;
    color: #2B2620;
    box-shadow: 0 2px 6px rgba(0, 0, 0, 0.15);
    line-height: 1.4;
">
    <div style="font-size: 14px; font-weight: bold; margin-bottom: 2px;">
        Did the Religious Goat Follow the Earthly Goat?
    </div>
    <div style="font-size: 11.5px; font-style: italic; color: #5A5144; margin-bottom: 8px;">
        Central Anatolia and the Lakes Region, 8300–4700 BCE
    </div>

    <table style="width: 100%; font-size: 11.5px; margin-bottom: 8px;">
    <tr>
        <th>Symbol</th>
        <th>Meaning</th>
    </tr>
    <tr>
        <td><span style="display:inline-block; width:12px; height:12px; border-radius:50%; background:#2E8B57;"></span></td>
        <td>Below 2%</td>
    </tr>
    <tr>
        <td><span style="display:inline-block; width:18px; height:18px; border-radius:50%; background:#2E8B57;"></span></td>
        <td>2% to below 5%</td>
    </tr>
    <tr>
        <td><span style="display:inline-block; width:24px; height:24px; border-radius:50%; background:#2E8B57;"></span></td>
        <td>5% or above</td>
    </tr>
    <tr>
        <td><span style="display:inline-block; width:12px; height:12px; border-radius:50%; background:#808080;"></span></td>
        <td>Relative abundance unavailable</td>
    </tr>
    <tr>
        <td><span style="display:inline-block; width:18px; height:18px; border-radius:50%; border:2.5px solid #B8860B;"></span></td>
        <td>Documented goat symbolism</td>
    </tr>
</table>
<div style="font-size:11px; margin-bottom:8px;">
    All-date circle sizes represent pooled Capra relative abundance.
    Chronological layers use fixed-size markers.
</div>

    <div style="font-size: 11px; color: #3D362D; margin-bottom: 6px;">
        <b>How to use:</b> Open the layer menu in the top-right corner to toggle all-date layers or compare 1,000-year chronological windows. Click any site marker for detailed records and source links.
    </div>

    <div style="font-size: 10.5px; color: #6B6153; border-top: 1px solid #D8CFC0; padding-top: 5px;">
        Basemap data: Natural Earth (1:50m). Note: Boundaries, lakes, and rivers represent modern geographic context.
    </div>
</div>
"""
goat_map.get_root().html.add_child(folium.Element(legend_html))

# Ensure outputs directory exists and save the map as the very last step
os.makedirs("outputs", exist_ok=True)
goat_map.save("outputs/goat_map.html")