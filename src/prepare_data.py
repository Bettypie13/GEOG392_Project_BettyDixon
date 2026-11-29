import pandas as pd
import os

#check working directory
print(os.getcwd())

#read each worksheet into a dataframe
remains = pd.read_excel('data/processed/Goat_Evidence.xlsx', sheet_name='Goat_Remains')
symbolism = pd.read_excel('data/processed/Goat_Evidence.xlsx', sheet_name='Symbolism')
sites = pd.read_excel('data/processed/Goat_Evidence.xlsx', sheet_name='Sites')
sources = pd.read_excel('data/processed/Goat_Evidence.xlsx', sheet_name='Sources')

# check how many records were loaded
print(len(remains))
print(len(symbolism))
print(len(sites))
print(len(sources))


# merge remains and symbolism with sites to get coordinates
remains_geo = remains.merge(
    sites[['Site_ID', 'Latitude', 'Longitude']],
    on='Site_ID',
    how='left'
)

symbolism_geo = symbolism.merge(
    sites[['Site_ID', 'Latitude', 'Longitude']],
    on='Site_ID',
    how='left'
)

#check the results
print(remains_geo)
print(symbolism_geo)

print(len(remains_geo))
print(len(symbolism_geo))


# export the joined dataframes as GIS-ready CSV files
remains_geo.to_csv('data/processed/goat_remains_geo.csv', index=False)
symbolism_geo.to_csv('data/processed/symbolism_geo.csv', index=False)