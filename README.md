# NCEP GFS Data Downloader

A command-line tool to programmatically slice and download Global Forecast System (GFS) 0.25-degree weather data from NOAA's NOMADS server.

## Background
The data is provided by the [National Centers for Environmental Prediction (NCEP)](https://www.ncep.noaa.gov/), which runs the Global Forecast System (GFS), a global numerical weather prediction system. NOAA distributes this data freely via the NOAA Operational Model Archive and Distribution System (NOMADS). 

This tool acts as a custom programmatic interface to the GFS 0.25 Degree filter service originally found on this web form:  
[https://nomads.ncep.noaa.gov/gribfilter.php?ds=gfs_0p25](https://nomads.ncep.noaa.gov/gribfilter.php?ds=gfs_0p25)

### File Format (GRIB2)
The downloaded files are served in **GRIB2** (GRIdded Binary, edition 2) format. GRIB2 is a World Meteorological Organization (WMO) standard format for archiving and communicating historically heavy gridded meteorological data. Because it is a highly compressed binary format, you cannot read it with a standard text editor. You will need specialized meteorological libraries or software (such as `wgrib2`, Python's `xarray` with the `cfgrib` engine, or `pygrib`) to parse the downloaded data.

## Installation
This project leverages `uv` for dependency management and execution. To sync dependencies and establish the executables:
```bash
uv sync --active
```

## Usage
The `pyproject.toml` binds the `download000` CLI tool, which you execute via `uv`:

```bash
uv run download000 -d today -c 00 -f 0-12,6 -p APCP TMP -l surface 2_m_above_ground -o ./data
```

### Checking Options
Because checking parameters against GRIB variables can be tedious, you can inspect the available parameters and levels in your terminal:
```bash
uv run download000 --show-params
uv run download000 --show-levels
```

### Key Arguments
* `-d, --date` : Target date (`today`, `today-1`, etc. or `YYYYMMDD`).
* `-c, --cycle`: Model run cycle (e.g., `00`, `06`, `12`, `18`).
* `-f, --file` : Forecast interval. Supports single numbers (e.g. `0`), step bounds (e.g. `0-384`), or bounds with custom steps (e.g. `0-384,6`). Internal interval jumps must be evenly divisible by 3.
* `-p, --params`: Weather variable short-codes to include (e.g., `TMP`, `APCP`, or `all`).
* `-l, --levels`: Atmospheric elevation levels to extract (e.g., `surface`, `2_m_above_ground`, or `all`).
* `-b, --bbox`  : Bounding box coordinate filters to extract a specific subregion (`TOP LEFT RIGHT BOTTOM`). 
* `-o, --output`: Custom target output directory for your `*.grib` files.
* `-u, --url-only`: Print the generated curl target URLs and bypass the actual downloads.

## Q&A

### Moving to a finer-grained future

Q: Is finer-grained gridded weather data available globally than 0.25 degrees (as provided by the service in the link)?

A: Yes, it is.

While the historic open NOMADS download portal cleanly hosts the .25 (quarter degree) uniform distribution for legacy compatibility and size reduction, actual models are finer:

1. NOAA's GFS Native Resolution: The underlying NCEP GFS model actually runs on a ~13 km global grid (roughly 0.125 degrees). NOAA makes this raw 0.125-degree GRIB data available via cloud data-sharing platforms like AWS S3 and Azure Open Datasets rather than directly exposing the subset filter logic (like with 0.25) because the sheer data volume of hitting filter subsets on .125 models historically crashes their older NOMADS operational web servers.

2. ECMWF (European Centre for Medium-Range Weather Forecasts): Historically hailed as the most accurate global model, ECMWF's IFS (Integrated Forecasting System) runs at a global native resolution of ~9 km. They've recently shifted to an open data policy and you can obtain their 0.4° or 0.25° subsets easily, but their highest fidelity core global operational data is 0.1°.

3. DWD ICON (German Weather Service): ICON runs an open non-hydrostatic global model at roughly ~13 km.

*(Note: Data for localized continents gets much finer. For instance, NOAA's HRRR (High-Resolution Rapid Refresh) operates at a 3 km grid over the contiguous United States, but it does not cover the globe.)*

I will be experimenting with these sources in the near future.

### Are you affiliated with NOAA or NASA?
No.  I am a researcher, developing drone navigation infrastructure, have found these datasets useful in the past, and am experimenting with them presently for newer purposes.  I am grateful to NOAA and NASA for continuing to maintain these invaluable environmental prediction systems.  I'm just paying it forward with this repo a tiny bit.
