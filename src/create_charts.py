import os
import pandas as pd
import matplotlib.pyplot as plt

# Load processed datasets
sites = pd.read_csv("data/processed/site_summary.csv")
remains = pd.read_csv("data/processed/goat_remains_geo.csv")
symbolism = pd.read_csv("data/processed/symbolism_geo.csv")

# Order sites from earliest to latest goat remains
site_order = sites.sort_values("Start_Year_remains", ascending=False)["Site"].tolist()
y_positions = {site: idx for idx, site in enumerate(site_order)}

# Create the figure and axis
fig, ax = plt.subplots(figsize=(10, 6))

# Plot horizontal date-range lines for remains (green) and symbolism (gold)
ax.hlines(
    y=remains["Site"].map(y_positions) + 0.12,
    xmin=remains["Start_Year"],
    xmax=remains["End_Year"],
    colors="#2E8B57",
    linewidths=4,
    label="Goat Remains",
)

ax.hlines(
    y=symbolism["Site"].map(y_positions) - 0.12,
    xmin=symbolism["Start_Year"],
    xmax=symbolism["End_Year"],
    colors="#B8860B",
    linewidths=4,
    label="Goat Symbolism",
)

# Format y-axis with site names and x-axis with explicit BCE labels
ax.set_yticks(range(len(site_order)))
ax.set_yticklabels(site_order)

ticks = [-8500, -7500, -6500, -5500, -4500]
ax.set_xticks(ticks)
ax.set_xticklabels([f"{abs(t)} BCE" for t in ticks])

ax.set_xlabel("Date Range (BCE)")
ax.set_title("Chronological Comparison of Goat Remains and Symbolism by Site")
ax.grid(axis="x", linestyle="--", alpha=0.4)
ax.legend()

# Save the chart
os.makedirs("outputs", exist_ok=True)
plt.tight_layout()
plt.savefig("outputs/chronological_timeline.png", dpi=300)
plt.close()




# ---------------------------------------------------------
# Chart 2: Relative Abundance by Site and Phase
# ---------------------------------------------------------
abundance = pd.read_csv("data/processed/relative_abundance.csv")

# Exclude Suberde (missing denominator) and sort so highest percentages appear at the top
abundance = abundance.dropna(subset=["Capra_Percent"]).sort_values("Capra_Percent")

# Combine Site and Phase for unique bar labels
labels = abundance["Site"] + " — " + abundance["Phase"]

# Create the horizontal bar chart
plt.figure(figsize=(10, 6))
plt.barh(labels, abundance["Capra_Percent"], color="#2E8B57")

plt.xlabel("Capra Relative Abundance (% of Four-Taxa NISP)")
plt.title("Relative Abundance of Capra by Site and Phase")
plt.grid(axis="x", linestyle="--", alpha=0.4)

# Export and close
plt.tight_layout()
plt.savefig("outputs/relative_abundance.png", dpi=300)
plt.close()

print("Saved outputs/relative_abundance.png")