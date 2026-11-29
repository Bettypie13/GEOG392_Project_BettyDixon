import pandas as pd

#read the two csv files
import pandas as pd

# Read the two CSV files
remains_df = pd.read_csv("data/processed/goat_remains_geo.csv")
symbolism_df = pd.read_csv("data/processed/symbolism_geo.csv")

# Group goat remains by site to summarize NISP and date range
remains_summary = remains_df.groupby("Site_ID", as_index=False).agg({
    "Capra_NISP": "sum",
    "Start_Year": "min",
    "End_Year": "max"
})

# Group symbolism records by site to count records and get date range
symbolism_summary = symbolism_df.groupby("Site_ID", as_index=False).agg({
    "Symbol_ID": "count",
    "Start_Year": "min",
    "End_Year": "max"
})

# Left merge with clear suffixes instead of _x and _y
site_summary = pd.merge(
    remains_summary,
    symbolism_summary,
    on="Site_ID",
    how="left",
    suffixes=("_remains", "_symbolism")
)

# Rename Symbol_ID to Symbol_Count and convert missing counts to integer 0
site_summary = site_summary.rename(columns={"Symbol_ID": "Symbol_Count"})
site_summary["Symbol_Count"] = site_summary["Symbol_Count"].fillna(0).astype(int)

# Get one geographic record per site and merge back onto site_summary
site_geo = remains_df[["Site_ID", "Site", "Latitude", "Longitude"]].drop_duplicates()
site_summary = pd.merge(site_summary, site_geo, on="Site_ID", how="left")

# Export site summary to CSV without row index numbers
site_summary.to_csv("data/processed/site_summary.csv", index=False, encoding="utf-8-sig")

# Print merged table to verify (8 rows, 7 columns)
print(site_summary.to_string())

# Inner merge original phase and symbolism records by Site_ID for temporal comparison
temporal_pairs = pd.merge(
    remains_df,
    symbolism_df,
    on="Site_ID",
    how="inner",
    suffixes=("_remains", "_symbolism")
)

# then print number of pair comparisons (expected: 29)
print("Number of temporal pairs:", len(temporal_pairs))

# Classify chronological relationships between remains phases and symbolism records
date_relationships = []

for index, row in temporal_pairs.iterrows():
    if row["End_Year_remains"] < row["Start_Year_symbolism"]:
        date_relationships.append("Before")
    elif row["Start_Year_remains"] > row["End_Year_symbolism"]:
        date_relationships.append("After")
    else:
        date_relationships.append("Overlap")

temporal_pairs["Date_Relationship"] = date_relationships

# Print counts of each chronological relationship (should sum to 29)
print(temporal_pairs["Date_Relationship"].value_counts())

# Export temporal comparisons to CSV with UTF-8 BOM and no row index
temporal_pairs.to_csv("data/processed/temporal_comparison.csv", index=False, encoding="utf-8-sig")