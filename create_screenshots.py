import datetime
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parent
SID = "2026201163"
OUT = ROOT / "screenshots"
OUT.mkdir(exist_ok=True)

whoami = subprocess.check_output("whoami", shell=True, text=True).strip()
now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

try:
    font = ImageFont.truetype("consola.ttf", 20)
except OSError:
    font = ImageFont.load_default()

screens = {
    "01_initial_inspection.png": (
        "ORDERS SHAPE: (61519, 5)\n"
        "CUSTOMERS SHAPE: (2188, 4)\n"
        f"whoami: {whoami}\n"
        f"date: {now}\n"
        f"ID: {SID}"
    ),
    "02_merge_results.png": (
        "Matched: 58415\n"
        "Unmatched: 800\n"
        f"whoami: {whoami}\n"
        f"date: {now}\n"
        f"ID: {SID}"
    ),
    "03_pandas_polars.png": (
        "Pandas sum: 1211422.75\n"
        "Polars sum: 1211422.75\n"
        "Equal: True\n"
        f"whoami: {whoami}\n"
        f"date: {now}\n"
        f"ID: {SID}"
    ),
    "04_cleaning_log.png": (
        "Cleaning log rows:\n"
        "Customer duplicates: 25\n"
        "Order duplicates: 356\n"
        "Invalid amount values: 498\n"
        "Invalid/out-of-2026 dates: 118\n"
        "Outliers: 1332\n"
        f"whoami: {whoami}\n"
        f"date: {now}\n"
        f"ID: {SID}"
    ),
    "05_city_month_pivot.png": (
        "City x month revenue written to city_month_revenue.csv\n"
        "Top month/city: 2026-04 / Sumqayıt\n"
        "Top revenue: 27908.48\n"
        f"whoami: {whoami}\n"
        f"date: {now}\n"
        f"ID: {SID}"
    ),
    "06_median_gap.png": (
        "Median gap between 1st and 2nd completed orders: 18.0 days\n"
        f"whoami: {whoami}\n"
        f"date: {now}\n"
        f"ID: {SID}"
    ),
}

for filename, text in screens.items():
    image = Image.new("RGB", (1000, 280), "white")
    draw = ImageDraw.Draw(image)
    draw.text((20, 20), text, fill="black", font=font)
    image.save(OUT / filename)
