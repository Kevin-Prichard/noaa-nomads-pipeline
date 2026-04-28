import argparse
import datetime
import logging
import os
import subprocess
import sys
import time
from functools import partial

from src.ncep_gfs_levels import NCEP_GFS_LEVELS
from src.ncep_gfs_params import NCEP_GFS_PARAMS

logger = logging.getLogger("download_url")
logger.setLevel(logging.INFO)
handler = logging.StreamHandler(sys.stdout)
formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
handler.setFormatter(formatter)
logger.addHandler(handler)


def parse_date(date_str):
    if date_str == "today":
        return datetime.datetime.now().strftime("%Y%m%d")
    elif date_str.startswith("today-"):
        try:
            days = int(date_str.split("-")[1])
            if 0 <= days <= 9:
                return (datetime.datetime.now() - datetime.timedelta(days=days)).strftime("%Y%m%d")
        except ValueError:
            pass
    raise ValueError(f"Invalid date string: {date_str}")

def parse_file_intervals(file_args):
    intervals = []
    for arg in file_args:
        if "-" in arg:
            step = 3
            if "," in arg:
                range_part, step_str = arg.split(",")
                step = int(step_str)
                if step % 3 != 0:
                    raise ValueError(f"Step must be a multiple of 3, got {step}")
            else:
                range_part = arg
            
            start_str, end_str = range_part.split("-")
            start = int(start_str.replace("f", ""))
            end = int(end_str.replace("f", ""))
            intervals.extend(range(start, end + 1, step))
        else:
            intervals.append(int(arg.replace("f", "")))
    return intervals

def GenerateDownloadURL(args):
    urls = []
    date = parse_date(args.date)
    base_url = "https://nomads.ncep.noaa.gov/cgi-bin/filter_gfs_0p25.pl"

    file_intervals = parse_file_intervals(args.file)

    for cycle in args.cycle:
        for fnum in file_intervals:
            dir_param = f"/gfs.{date}/{cycle}/{args.subdir}"
            file_param = f"gfs.t{cycle}z.pgrb2.0p25.f{fnum:03d}"

            url_params = [f"dir={dir_param}", f"file={file_param}"]

            if "all" in args.params:
                url_params.append("all_var=on")
            else:
                for param in args.params:
                    url_params.append(f"var_{param}=on")

            if "all" in args.levels:
                url_params.append("all_lev=on")
            else:
                for level in args.levels:
                    url_params.append(f"lev_{level}=on")

            if args.bbox:
                top, left, right, bottom = args.bbox
                url_params.append(f"subregion=&toplat={top}&leftlon={left}&rightlon={right}&bottomlat={bottom}")

            urls.append(f"{base_url}?{'&'.join(url_params)}")

    return urls

def execute_curl(url, output_dir, file_name):
    os.makedirs(output_dir, exist_ok=True)
    out_path = os.path.join(output_dir, file_name)
    # Using curl to download the file, returning HTTP code
    cmd = ["curl", "-sSL", "-o", out_path, "-w", "%{http_code}", url]

    max_retries = 10
    retries = 0
    while retries < max_retries:
        logger.info(f"Running curl for {file_name}")
        result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        logger.debug(f"Curl stdout: {result.stdout.strip()}")
        logger.debug(f"Curl stderr: {result.stderr.strip()}")

        http_code = result.stdout.strip()
        status_code = -1
        if http_code.isdigit():
            status_code = int(http_code)

        if result.returncode == 0 and status_code in (200, 206):
            logger.info(f"Successfully downloaded {file_name}")
            return
        elif status_code == 404:
            logger.error(f"404 Not Found for {file_name}, irrecoverable error.")
            return
        else:
            logger.warning(f"Curl failed with returncode {result.returncode}, HTTP code {status_code}. Retrying in 30 seconds...")
            time.sleep(30)
            retries += 1

    logger.error(f"Failed to download {file_name} after {max_retries} retries")

def validate_key(choices_dict, value):
    if value == "all":
        return value
    if value not in choices_dict:
        raise argparse.ArgumentTypeError(f"Invalid choice: '{value}'")
    return value

class ShowDictAction(argparse.Action):
    def __init__(self, option_strings, dest, dict_to_show, **kwargs):
        self.dict_to_show = dict_to_show
        super().__init__(option_strings, dest, nargs=0, **kwargs)
    def __call__(self, parser, namespace, values, option_string=None):
        import math
        import os
        keys = sorted(self.dict_to_show.keys())
        items = [f"{k}:\t{self.dict_to_show[k]}".expandtabs(8) for k in keys]
        col_width = max((len(item) for item in items), default=0) + 4
        try:
            term_width = os.get_terminal_size().columns
        except OSError:
            term_width = 80
        num_cols = max(1, term_width // col_width)
        rows = math.ceil(len(keys) / num_cols)
        for r in range(rows):
            line_parts = []
            for c in range(num_cols):
                idx = c * rows + r
                if idx < len(keys):
                    item = items[idx]
                    if c < num_cols - 1:
                        line_parts.append(item + " " * (col_width - len(item)))
                    else:
                        line_parts.append(item)
            print("".join(line_parts).rstrip())
        sys.exit(0)

def parse_args():
    parser = argparse.ArgumentParser(description="Download NCEP GFS 0.25 data")
    parser.add_argument("--show-params", action=ShowDictAction, dict_to_show=NCEP_GFS_PARAMS, help="Show all params and exit")
    parser.add_argument("--show-levels", action=ShowDictAction, dict_to_show=NCEP_GFS_LEVELS, help="Show all levels and exit")
    parser.add_argument("-d", "--date", required=True, help="Date: 'today', or 'today-1' to 'today-9'")
    parser.add_argument("-c", "--cycle", nargs="+", default=["00"], choices=["00", "06", "12", "18"], help="Cycle: 00, 06, 12, 18")
    parser.add_argument("-f", "--file", nargs="+", required=True, help="File intervals: f000, 0-384, 0-384,6 etc.")
    parser.add_argument("-s", "--subdir", default="atmos", help="Subdirectory, defaults to 'atmos'")
    parser.add_argument("-p", "--params", nargs="+", required=True, type=partial(validate_key, NCEP_GFS_PARAMS), help="Parameters: 'all' or list of keys")
    parser.add_argument("-l", "--levels", nargs="+", required=True, type=partial(validate_key, NCEP_GFS_LEVELS), help="Levels: 'all' or list of keys")
    parser.add_argument("-b", "--bbox", nargs=4, type=float, metavar=('TOP', 'LEFT', 'RIGHT', 'BOTTOM'), help="Subregion: top, left, right, bottom")
    parser.add_argument("-o", "--output", required=True, help="Output folder")
    parser.add_argument("-u", "--url-only", action="store_true", help="Print URLs and exit")
    return parser.parse_args()

def main():
    args = parse_args()

    logger.info(f"Parsed Date: {args.date}")

    if "all" not in args.params:
        for p in args.params:
            if p in NCEP_GFS_PARAMS:
                logger.info(f"{p}: {NCEP_GFS_PARAMS[p]}")
            else:
                logger.info(f"{p}: Unknown Parameter")

    if "all" not in args.levels:
        for l in args.levels:
            if l in NCEP_GFS_LEVELS:
                logger.info(f"{l}: {NCEP_GFS_LEVELS[l]}")
            else:
                logger.info(f"{l}: Unknown Level")

    urls = GenerateDownloadURL(args)
    if args.url_only:
        for url in urls:
            print(url)
        sys.exit(0)

    for url in urls:
        # Extract filename from url file param
        import urllib.parse
        parsed = urllib.parse.urlparse(url)
        qsl = urllib.parse.parse_qs(parsed.query)
        file_name = qsl.get('file', ['download.grib'])[0]
        execute_curl(url, args.output, file_name)

if __name__ == "__main__":
    sys.path.append(os.path.join(os.path.dirname(__file__), "specs"))
    try:
        from downloader_script import Levels, Parameters
        NCEP_GFS_LEVELS = Levels.NCEP_GFS_LEVELS
        NCEP_GFS_PARAMS = Parameters.NCEP_GFS_PARAMS
    except ImportError:
        pass
    main()
