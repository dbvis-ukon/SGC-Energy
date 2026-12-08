# raw_data (dir)

All raw input data of the backend pipeline. Every dataset is openly available; this README lists where to get each
one, how to export it and where to store it.

## Sub-directories

Each folder is read by its parser in `app/processing/data_parsing/`. The parsers pick up files by extension, so the
exact name only matters where noted in the folder's README.

| Directory                                         | Content                                      | Source |
|---------------------------------------------------|----------------------------------------------|--------|
| [`plot_data/`](./plot_data)                       | ALKIS plots, buildings and land use          | 1      |
| [`boundary_data/`](./boundary_data)               | Administrative boundaries and city districts | 1, 3   |
| [`building_model_data/`](./building_model_data)   | LoD2 3D building models                      | 1      |
| [`heat_demand_data/`](./heat_demand_data)         | Heat demand per building                     | 2      |
| [`solar_potential_data/`](./solar_potential_data) | Solar potential of the roofs                 | 2      |
| [`osm_data/`](./osm_data)                         | OpenStreetMap export of the streets          | 4      |
| [`tabula_data/`](./tabula_data)                   | TABULA building typology                     | 5      |
| [`power_grid_data/`](./power_grid_data)           | **Leftover:** scheduled for removal          | –      |

***

## Source 1: [Landesamt für Geoinformation und Landentwicklung BW - Open Data](https://www.lgl-bw.de/Produkte/Open-Data/index.html)

### ALKIS (Grundstücke mit Gebäuden und Nutzungsplan)

| | |
|---|---|
| Links | [ALKIS](https://www.lgl-bw.de/Produkte/Liegenschaftskataster/ALKIS/) (Product Site), [Download](https://opengeodata.lgl-bw.de/#/(sidenav:product/alkis)) |
| Export parameters | Konstanz (Shape) |
| Stored as | [`plot_data/ALKIS-oE_086660_Konstanz_shp.zip`](./plot_data/ALKIS-oE_086660_Konstanz_shp.zip) |
| Created / last access | 16 October 2026 |

### ALKIS (Verwaltungsgrenzen)

| | |
|---|---|
| Links | [ALKIS](https://www.lgl-bw.de/Produkte/Liegenschaftskataster/ALKIS/) (Product Site), [Download](https://opengeodata.lgl-bw.de/#/(sidenav:product/alkisvg)) |
| Export parameters | – |
| Stored as | [`boundary_data/Verw-Grenzen_ALKIS.zip`](./boundary_data/Verw-Grenzen_ALKIS.zip) |
| Created / last access | 16 October 2026 |

### 3D-Gebäudemodelle

| | |
|---|---|
| Links | [ALKIS](https://www.lgl-bw.de/Produkte/Liegenschaftskataster/ALKIS/) (Product Site), [Download](https://opengeodata.lgl-bw.de/#/(sidenav:product/lod2)) |
| Export parameters | 3D-Gebäudemodell (LoD2), quarters `511-5276`, `511-5278`, `513-5276`, `513-5278` |
| Stored as | [`building_model_data/LoD2_32_511_5276_2_bw.zip`](./building_model_data/LoD2_32_511_5276_2_bw.zip)<br>[`building_model_data/LoD2_32_511_5278_2_bw.zip`](./building_model_data/LoD2_32_511_5278_2_bw.zip)<br>[`building_model_data/LoD2_32_513_5276_2_bw.zip`](./building_model_data/LoD2_32_513_5276_2_bw.zip)<br>[`building_model_data/LoD2_32_513_5278_2_bw.zip`](./building_model_data/LoD2_32_513_5278_2_bw.zip) |
| Created / last access | 16 October 2026 |

***

## Source 2: [Energieatlas BW](https://www.energieatlas-bw.de/)

### Wärmebedarf Gebietsebene

| | |
|---|---|
| Links | [Wärmebedarf](https://www.energieatlas-bw.de/waerme/waermebedarf/karten?activeLayer=waermebedarf-gebiet) (Product Site), [Erweitertes Daten- und Kartenangebot](https://udo.lubw.baden-wuerttemberg.de/projekte/) (Product Site), [Download (Wärme)](https://udo.lubw.baden-wuerttemberg.de/projekte/processingChain?conditionValuesSetHash=8FA4855&selector=energie_waermebedarf_gebaeude&sourceOrderAsc=false&columns=d9551879-f355-48b7-a63b-e26dd4acc497&offset=0&limit=2147483647&executionConfirmed=false) |
| Export parameters | Gemeinde: Konstanz, 8335043, then "In CSV Datei exportieren" |
| Stored as | [`heat_demand_data/Waermebedarf Gebaeude 2026-10-16.csv`](./heat_demand_data/Waermebedarf%20Gebaeude%202026-10-16.csv) |
| Created / last access | 16 October 2026 |

### Solarpotenziale

| | |
|---|---|
| Links | [Solarkataster](https://www.energieatlas-bw.de/sonne/gebaeude/karten?activeLayer=solarkataster) (Product Site), [Erweitertes Daten- und Kartenangebot](https://udo.lubw.baden-wuerttemberg.de/projekte/) (Product Site), [Download (Solar)](https://udo.lubw.baden-wuerttemberg.de/projekte-hilfe/download/energie/PV_Dachflaechenpotenzial.html) |
| Export parameters | Konstanz (Geo-Thema) herunterladen |
| Stored as | [`solar_potential_data/8335_Solarpotenzial_Dachseiten_Konstanz.zip`](./solar_potential_data/8335_Solarpotenzial_Dachseiten_Konstanz.zip) |
| Created / last access | 16 October 2026 |

***

## Source 3: [Offene Geodaten der Stadt Konstanz](https://offenedaten-konstanz.de/search/taxonomy/term/44/field_tags/Geo-44)

### Stadtviertel

| | |
|---|---|
| Links | [Kleinräumige Gliederung](https://offenedaten-konstanz.de/dataset/kleinr-umige-gliederung) (Product Site), [Stadtviertel](https://open-geodaten-konstanz-gis.opendata.arcgis.com/maps/konstanz-gis::kleinr%C3%A4umige-gliederung-1/about) (Product Site), [Download](https://open-geodaten-konstanz-gis.opendata.arcgis.com/datasets/konstanz-gis::kleinr%C3%A4umige-gliederung-1/explore?layer=3&location=47.708355%2C9.152022%2C12) |
| Export parameters | Stadtviertel, GeoJSON |
| Stored as | [`boundary_data/Stadviertel.geojson`](./boundary_data/Stadviertel.geojson) (yes, there is a typo, that's just how the file arrived) |
| Created / last access | 16 October 2026 |

***

## Source 4: [OpenStreetMap](https://www.openstreetmap.org)

### OpenStreetMap Export

| | |
|---|---|
| Links | [Local Streets](https://www.openstreetmap.org/#map=17/47.658320/9.172651) (Product Site), [Download](https://www.openstreetmap.org/export#map=17/47.658320/9.174528) |
| Export parameters | North `47.661000`, East `9.179000`, South `47.653000`, West `9.163000` (zoom in first, otherwise it will reset your numbers) |
| Stored as | [`osm_data/map.osm`](./osm_data/map.osm) |
| Created / last access | 16 October 2026 |

***

## Source 5: [TabulaEpiscope](https://www.iwu.de/forschung/gebaeudebestand/tabula)

### Tabula Calculator

| | |
|---|---|
| Links | [Episcope](https://www.episcope.eu/) (Product Site), [Download](https://www.episcope.eu/fileadmin/tabula/public/calc/tabula-calculator.xlsx) |
| Stored as | [`tabula_data/tabula-calculator.xlsx`](./tabula_data/tabula-calculator.xlsx) |
| Created / last access | 06 November 2026 |
