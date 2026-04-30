import argparse
import glob
# from functools import partial
from pathlib import Path
import sys
import tempfile

from osgeo import gdal, gdalconst

# from src.ncep_gfs_levels import NCEP_GFS_LEVELS
# from src.ncep_gfs_params import NCEP_GFS_PARAMS

import pudb

# Enable GDAL exceptions
gdal.UseExceptions()


def validate_key(choices_dict, value):
    if value == "all":
        return value
    if value not in choices_dict:
        raise argparse.ArgumentTypeError(f"Invalid choice: '{value}'")
    return value


def get_opts(args):
    parser = argparse.ArgumentParser(description="Convert GRIB2 to VRT/COG")
    parser.add_argument("-i", "--input-pattern", required=True, help="Glob pattern for input GRIB files")
    parser.add_argument("-o", "--output-path", required=True, type=Path, help="Output path for COG")
    parser.add_argument("-v", "--output-vrt", required=True, type=Path, help="Output path for VRT")
    parser.add_argument("-p", "--params", nargs="+", required=True, type=str, help="Parameters: 'all' or list of keys")  # partial(validate_key, NCEP_GFS_PARAMS)
    parser.add_argument("-l", "--levels", nargs="+", required=True, type=str, help="Levels: 'all' or list of keys")  # partial(validate_key, NCEP_GFS_LEVELS)
    return parser.parse_args(args)


def grib2vrt(input_pattern: str, output_path: Path, output_vrt: Path,
             params: list[str], levels: list[str]):
    # 1. Grab all sorted GRIB files
    grib_files = sorted(glob.glob(input_pattern))

    intermediate_tiffs = []

    with tempfile.TemporaryDirectory() as tmpdirname:
        tmpdir = Path(tmpdirname)

        for idx, filepath in enumerate(grib_files):
            ds = gdal.Open(filepath)
            target_band_indices = []

            # 2. Find the correct bands dynamically
            for i in range(1, ds.RasterCount + 1):
                band = ds.GetRasterBand(i)
                desc = band.GetDescription()
                meta = band.GetMetadata()
                meta_el = meta['GRIB_ELEMENT']
                meta_sn = meta['GRIB_SHORT_NAME']

                match_param = any(p in desc or p in meta_el for p in params) \
                    if "all" not in params else True
                match_level = any(l in desc or l in meta_sn for l in levels) \
                    if "all" not in levels else True

                if match_param and match_level:
                    target_band_indices.append(i)

            if not target_band_indices:
                raise Exception(
                    f"Warning: Target band for params '{params}' and "
                    f"levels '{levels}' not found in {filepath}")

            # 3. Extract just those bands to a physical temporary GeoTIFF
            out_tif = tmpdir / f"temp_step_{idx:03d}.tif"
            print(
                f"Extracting params {params} levels {levels} from {filepath} "
                f"(Bands {target_band_indices}) -> {out_tif}")

            # On-the-fly conversion to Float32 to slash byte sizes.
            # You can also test gdalconst.GDT_Float16 for even more aggressive size reduction
            gdal.Translate(
                str(out_tif), ds, bandList=target_band_indices,
                outputType=gdalconst.GDT_Float32
            )
            intermediate_tiffs.append(str(out_tif))
            ds = None  # Close dataset

        # 4. Stack the extracted tiffs into a Virtual Dataset
        print(f"Building virtual stack (VRT)... {output_vrt}")
        vrt_ds = gdal.BuildVRT(str(output_vrt), intermediate_tiffs, separate=True)

        # 5. Translate VRT to a Cloud-Optimized GeoTIFF
        # PREDICTOR=3 is highly optimized for floating-point DEFLATE compression
        print(f"Generating final COG...{output_path}")
        gdal.Translate(str(output_path), vrt_ds, format="COG",
                       creationOptions=["COMPRESS=DEFLATE", "PREDICTOR=3"])

        vrt_ds = None  # Close and flush to disk
        print(f"Done! Output to {output_path}")


if __name__ == "__main__":
    opts = get_opts(sys.argv[1:])
    grib2vrt(
        input_pattern=opts.input_pattern,
        output_path=opts.output_path,
        output_vrt=opts.output_vrt,
        params=opts.params,
        levels=opts.levels
    )
