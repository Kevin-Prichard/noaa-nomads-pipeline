#!/usr/bin/env python3

import urllib.parse
from typing import List, Optional

def generate_gfs_download_url(
    date: str,
    cycle: str,
    file: str,
    all_vars: bool = True,
    vars_list: Optional[List[str]] = None,
    all_levs: bool = True,
    levels_list: Optional[List[str]] = None,
    subregion: bool = False,
    toplat: float = 90.0,
    bottomlat: float = -90.0,
    leftlon: float = 0.0,
    rightlon: float = 360.0,
) -> str:
    """
    Generates a download URL for NOAA NCEP GFS Forecasts (0.25 degree grid)
    based on the form provided at https://nomads.ncep.noaa.gov/cgi-bin/filter_gfs_0p25.pl.
    """
    base_url = "https://nomads.ncep.noaa.gov/cgi-bin/filter_gfs_0p25.pl"
    params = {}

    # 1. Subdirectory (dir) and File
    # E.g., dir=/gfs.20260427/18/atmos
    params["dir"] = f"/gfs.{date}/{cycle}/atmos"
    params["file"] = file

    # 2. Parameters (Variables)
    if all_vars:
        params["all_var"] = "on"
    elif vars_list:
        for var in vars_list:
            params[f"var_{var}"] = "on"

    # 3. Levels
    if all_levs:
        params["all_lev"] = "on"
    elif levels_list:
        for lev in levels_list:
            params[f"lev_{lev}"] = "on"

    # 4. Subregion
    if subregion:
        params["subregion"] = "on"
        params["toplat"] = str(toplat)
        params["bottomlat"] = str(bottomlat)
        params["leftlon"] = str(leftlon)
        params["rightlon"] = str(rightlon)

    query_string = urllib.parse.urlencode(params)
    return f"{base_url}?{query_string}"

if __name__ == "__main__":
    # Example test based on the default HTML selection:
    # Date: 20260427, Cycle: 18, File: gfs.t18z.pgrb2.0p25.anl
    url = generate_gfs_download_url(
        date="20260427",
        cycle="18",
        file="gfs.t18z.pgrb2.0p25.anl",
        all_vars=True,
        all_levs=True,
        subregion=False
    )
    print("Example Download URL generated:")
    print(url)

    # Example test with custom subset
    url_subset = generate_gfs_download_url(
        date="20260427",
        cycle="18",
        file="gfs.t18z.pgrb2.0p25.anl",
        all_vars=False,
        vars_list=["TMP", "RH", "UGRD", "VGRD"],
        all_levs=False,
        levels_list=["surface", "1000_mb"],
        subregion=True,
        toplat=45.0,
        bottomlat=20.0,
        leftlon=250.0,
        rightlon=300.0
    )
    print("\nExample Subregion Download URL generated:")
    print(url_subset)
