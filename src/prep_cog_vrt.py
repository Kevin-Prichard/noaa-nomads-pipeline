import glob
from pathlib import Path
import tempfile

from osgeo import gdal

# Enable GDAL exceptions
gdal.UseExceptions()


def grib2vrt(input_pattern: str, output_path: Path, output_vrt: Path,
             params: list[str], levels: list[str]):
    # 1. Grab all sorted GRIB files
    grib_files = sorted(glob.glob(input_pattern))

    # The variable we want to extract
    # var = "TMP"
    # lev = "2 m above ground"

    intermediate_tiffs = []

    with tempfile.TemporaryDirectory() as tmpdirname:
        tmpdir = Path(tmpdirname)

        for idx, filepath in enumerate(grib_files):
            ds = gdal.Open(filepath)
            target_band_idx = None

            # 2. Find the correct band dynamically
            for i in range(1, ds.RasterCount + 1):
                band = ds.GetRasterBand(i)
                desc = band.GetDescription()

                if var in desc and lev in desc:
                    target_band_idx = i
                    break

            if target_band_idx is None:
                raise Exception(
                    f"Warning: Target band for var '{var}' and "
                    f"lev '{lev}' not found in {filepath}")

            # 3. Extract just that band to a physical temporary GeoTIFF
            out_tif = tmpdir / "temp_step_{idx:03d}.tif"
            print(
                f"Extracting {var} from {filepath} "
                f"(Band {target_band_idx}) -> {out_tif}")

            gdal.Translate(out_tif, ds, bandList=[target_band_idx])
            intermediate_tiffs.append(out_tif)
            ds = None  # Close dataset

        # 4. Stack the extracted tiffs into a Virtual Dataset
        print(f"Building virtual stack (VRT)... {output_vrt}")
        vrt_ds = gdal.BuildVRT(output_vrt, intermediate_tiffs, separate=True)

        # 5. Translate VRT to a Cloud-Optimized GeoTIFF
        print(f"Generating final COG...{output_path}")
        gdal.Translate(output_path, vrt_ds, format="COG",
                       creationOptions=["COMPRESS=DEFLATE"])

        vrt_ds = None  # Close and flush to disk
        print(f"Done! Output to {output_path}")


if __name__ == "__main__":
    grib2vrt(...)
