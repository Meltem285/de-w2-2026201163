import unicodedata
import time
from pathlib import Path

import pandas as pd
import polars as pl


SID = "2026201163"
ROOT = Path(__file__).resolve().parent
ORDERS_FILE = ROOT / f"orders_{SID}.csv"
CUSTOMERS_FILE = ROOT / f"customers_{SID}.jsonl"


def normalize_city(value):
    if pd.isna(value):
        return pd.NA
    text = unicodedata.normalize("NFC", str(value).strip()).casefold()
    mapping = {
        "baki": "Bakı",
        "bakü": "Bakı",
        "ganja": "Gəncə",
        "gence": "Gəncə",
        "gəncə": "Gəncə",
        "sumqayıt": "Sumqayıt",
        "sumgait": "Sumqayıt",
        "lənkəran": "Lənkəran",
        "lankaran": "Lənkəran",
    }
    return mapping.get(text, unicodedata.normalize("NFC", str(value).strip()))


def add_cleaning_log(rows, step, before, after, reason):
    affected = before - after
    rows.append({
        "addım": step,
        "əvvəl_sətir": before,
        "sonra_sətir": after,
        "təsir_edən_sətir": affected,
        "səbəb": reason,
    })


orders_raw = pd.read_csv(ORDERS_FILE)
customers_raw = pd.read_json(CUSTOMERS_FILE, lines=True)

initial_order_rows = len(orders_raw)
initial_customer_rows = len(customers_raw)

print("ORDERS SHAPE:", orders_raw.shape)
print("ORDERS INFO:")
print(orders_raw.info())
print("ORDERS ISNA:")
print(orders_raw.isna().sum())
print("ORDERS VALUE_COUNTS:")
for column in orders_raw.columns:
    print(column)
    print(orders_raw[column].value_counts(dropna=False).head(20))

print("\nCUSTOMERS SHAPE:", customers_raw.shape)
print("CUSTOMERS INFO:")
print(customers_raw.info())
print("CUSTOMERS ISNA:")
print(customers_raw.isna().sum())
print("CUSTOMERS VALUE_COUNTS:")
for column in customers_raw.columns:
    print(column)
    print(customers_raw[column].value_counts(dropna=False).head(20))

print("\nRANDOM ORDER SAMPLE:")
print(orders_raw.sample(15, random_state=1).to_string(index=False))

log_rows = []

# Customer completeness, uniqueness and normalization
before = len(customers_raw)
customers = customers_raw.drop_duplicates(subset=["customer_id"], keep="first").copy()
add_cleaning_log(
    log_rows, "Müştəri dublikatlarının silinməsi",
    before, len(customers), "Unikallıq: customer_id üzrə təkrarlanan sətirlər",
)

before = len(customers)
customers["city"] = customers["city"].map(normalize_city)
add_cleaning_log(
    log_rows, "Şəhər adlarının NFC və variant normalizasiyası",
    before, len(customers), "Ardıcıllıq və düzgünlük: Bakı/BAKU/baki və digər variantlar",
)

before = len(customers)
customers["email"] = customers["email"].where(customers["email"].notna() & customers["email"].str.strip().ne(""), pd.NA)
add_cleaning_log(
    log_rows, "Müştəri boş e-poçtlarının yoxlanması",
    before, len(customers), "Tamlıq: customers.email sütununda boş dəyərlər",
)

# Order completeness, uniqueness and validity
before = len(orders_raw)
orders = orders_raw.drop_duplicates().copy()
add_cleaning_log(
    log_rows, "Sifariş dublikatlarının silinməsi",
    before, len(orders), "Unikallıq: tamamən təkrarlanan sifariş sətrləri",
)

before = len(orders)
orders["amount"] = pd.to_numeric(orders["amount"], errors="coerce")
invalid_amount = orders["amount"].isna() | (orders["amount"] <= 0)
affected_amount = int(invalid_amount.sum())
orders = orders.loc[~invalid_amount].copy()
add_cleaning_log(
    log_rows, "Mənfi, sıfır və N/A məbləğlərin silinməsi",
    before, len(orders), f"Dəqiqlik və tamlıq: {affected_amount} etibarsız/boş məbləğ",
)

before = len(orders)
orders["order_date"] = pd.to_datetime(orders["order_date"], format="%d.%m.%Y", errors="coerce")
valid_date = orders["order_date"].notna() & orders["order_date"].between(
    pd.Timestamp("2026-01-01"), pd.Timestamp("2026-12-31")
)
affected_dates = int((~valid_date).sum())
orders = orders.loc[valid_date].copy()
add_cleaning_log(
    log_rows, "Tarix formatı və 2026 aralığının yoxlanması",
    before, len(orders), f"Vaxtında olma və düzgünlük: {affected_dates} etibarsız/təlimat xarici tarix",
)

before = len(orders)
orders["status"] = orders["status"].astype(str).str.strip().str.casefold()
status_allowed = orders["status"].isin(["completed", "cancelled", "new"])
affected_status = int((~status_allowed).sum())
orders = orders.loc[status_allowed].copy()
add_cleaning_log(
    log_rows, "Status dəyərlərinin normalizasiyası",
    before, len(orders), f"Düzgünlük və ardıcıllıq: status sənədinin yoxlanması; {affected_status} etibarsız status",
)

before = len(orders)
q1 = orders["amount"].quantile(0.25)
q3 = orders["amount"].quantile(0.75)
iqr = q3 - q1
upper = q3 + 3 * iqr
outlier_mask = orders["amount"] > upper
affected_outliers = int(outlier_mask.sum())
orders = orders.loc[~outlier_mask].copy()
add_cleaning_log(
    log_rows, "Ekstrem məbləğ outlier-lərinin silinməsi",
    before, len(orders), f"Dəqiqlik: Q3+3 IQR həddi ({upper:.2f}) üzrə {affected_outliers} outlier",
)

pd.DataFrame(log_rows).to_csv(ROOT / "cleaning_log.csv", index=False)

merge_before = len(orders)
merged = orders.merge(
    customers,
    on="customer_id",
    how="left",
    validate="many_to_one",
    indicator=True,
)
unmatched = int((merged["_merge"] == "left_only").sum())
matched = int((merged["_merge"] == "both").sum())
print("\nMERGE RESULT:", {"matched": matched, "unmatched": unmatched})

pivot = (
    merged.loc[merged["status"].eq("completed")]
    .assign(month=merged.loc[merged["status"].eq("completed"), "order_date"].dt.to_period("M").astype(str))
    .pivot_table(index="city", columns="month", values="amount", aggfunc="sum", fill_value=0)
)
pivot.to_csv(ROOT / "city_month_revenue.csv")

completed = merged.loc[merged["status"].eq("completed")].copy()
first_two = (
    completed.sort_values(["customer_id", "order_date"])
    .groupby("customer_id", sort=True)
    .head(2)
    .groupby("customer_id")["order_date"]
    .apply(lambda dates: (dates.iloc[1] - dates.iloc[0]).days if len(dates) == 2 else pd.NA)
)
valid_gaps = pd.to_numeric(first_two, errors="coerce").dropna()
median_gap = float(valid_gaps.median()) if len(valid_gaps) else float("nan")

month_city = (
    completed.assign(month=completed["order_date"].dt.to_period("M").astype(str))
    .groupby(["month", "city"], dropna=True)["amount"]
    .sum()
)
month_city.to_csv(ROOT / "month_city_revenue.csv")
if not month_city.empty:
    highest_pair = month_city.idxmax()
    highest_revenue = float(month_city.max())
else:
    highest_pair = (None, None)
    highest_revenue = 0.0

# Polars lazy implementation for cleaning and city x month completed-order revenue
polars_orders = pl.read_csv(
    ORDERS_FILE,
    infer_schema_length=10000,
).lazy()

polars_customers = pl.read_ndjson(CUSTOMERS_FILE).select(
    ["customer_id", "city", "email", "phone"]
).unique(subset=["customer_id"], maintain_order=True).lazy()
polars_customers = polars_customers.with_columns(
    pl.col("city").str.strip_chars().str.to_lowercase().replace(
        {
            "baki": "Bakı",
            "baku": "Bakı",
            "ganja": "Gəncə",
            "gence": "Gəncə",
            "gəncə": "Gəncə",
            "sumqayıt": "Sumqayıt",
            "sumgait": "Sumqayıt",
            "lənkəran": "Lənkəran",
            "lankaran": "Lənkəran",
        }
    )
)

polars_clean = (
    polars_orders
    .unique()
    .with_columns(
        pl.col("amount").cast(pl.Float64, strict=False),
        pl.col("status").str.to_lowercase().str.strip_chars(),
        pl.col("order_date").str.to_date(format="%d.%m.%Y", strict=False),
    )
    .filter(
        pl.col("amount").is_not_null()
        & (pl.col("amount") > 0)
        & pl.col("order_date").is_not_null()
        & pl.col("order_date").dt.year().eq(2026)
        & pl.col("status").is_in(["completed", "cancelled", "new"])
    )
    .join(polars_customers, on="customer_id", how="left")
)

polars_materialized = polars_clean.collect()
amount_values = polars_materialized.select("amount").drop_nulls().to_series()
q1_polars = amount_values.quantile(0.25)
q3_polars = amount_values.quantile(0.75)
iqr_polars = q3_polars - q1_polars
upper_polars = q3_polars + 3 * iqr_polars

polars_pivot = (
    polars_clean
    .filter(pl.col("status").eq("completed"))
    .filter(pl.col("amount") <= upper_polars)
    .with_columns(pl.col("order_date").dt.strftime("%Y-%m").alias("month"))
    .group_by(["city", "month"])
    .agg(pl.col("amount").sum().alias("revenue"))
    .sort(["city", "month"])
)

polars_revenue = polars_pivot.collect()
polars_revenue.write_csv(ROOT / "polars_city_month_revenue.csv")
polars_plan = polars_pivot.explain(optimized=True)

pandas_revenue = pivot.sum(axis=1).sum()
polars_revenue_total = float(polars_revenue["revenue"].sum()) if polars_revenue.height else 0.0

durations = []
for _ in range(3):
    start = time.perf_counter()
    pandas_pivot = (
        merged.loc[merged["status"].eq("completed")]
        .assign(month=merged.loc[merged["status"].eq("completed"), "order_date"].dt.to_period("M").astype(str))
        .pivot_table(index="city", columns="month", values="amount", aggfunc="sum", fill_value=0)
    )
    durations.append(time.perf_counter() - start)
pandas_time = sum(durations) / 3

polars_durations = []
for _ in range(3):
    start = time.perf_counter()
    polars_pivot.collect()
    polars_durations.append(time.perf_counter() - start)
polars_time = sum(polars_durations) / 3

print("\nMEDIAN FIRST-SECOND ORDER GAP (days):", median_gap)
print("HIGHEST MONTH/CITY:", highest_pair, "REVENUE:", highest_revenue)
print("PANDAS TIME (avg 3):", pandas_time)
print("POLARS TIME (avg 3):", polars_time)
print("\nPOLARS EXPLAIN:")
print(polars_plan)

report_lines = [
    "# Hesabat",
    "",
    f"## Tələbə məlumatı",
    f"- Tələbə ID: {SID}",
    f"- Kodla yaradılan başlanğıc sifariş sətirləri: {initial_order_rows}",
    f"- Kodla yaradılan başlanğıc müştəri sətirləri: {initial_customer_rows}",
    f"- Son təmizlənmiş sifariş sətirləri: {len(orders)}",
    f"- Son təmizlənmiş müştəri sətirləri: {len(customers)}",
    f"- Birləşdirmədə uyğun gələn sifarişlər: {matched}",
    f"- Müştərisi tapılmayan sifarişlər: {unmatched}",
    "",
    "## Atılan sətir qrupları",
]
for row in log_rows:
    report_lines.append(
        f"- {row['addım']}: {row['təsir_edən_sətir']} sətir "
        f"(səhərdən {row['əvvəl_sətir']}, sonra {row['sonra_sətir']}); səbəb: {row['səbəb']}."
    )

report_lines += [
    "",
    "## Analitik nəticələr",
    f"- 1-ci və 2-ci tamamlanmış sifariş arasındakı günlərin medianası: {median_gap:.2f}",
    f"- Gəlirin ən çox olduğu ay və şəhər: {highest_pair[0]} / {highest_pair[1]} ({highest_revenue:.2f})",
    "- Müştərisi tapılmayan sifarişlər left join ilə saxlanıldı və city məlumatı boş oldu; onlar fərqli müştəri rekordu kimi "
    "hesablanmadı, buna görə yalnız şəhər pivotuna daxil edilmədilər.",
    "",
    "## Outlier qərarı",
    f"- Mənfi/sıfır/N/A məbləğlər silindi; > Q3+3IQR ({upper:.2f}) olan {affected_outliers} ekstrem məbləğ sətiri silindi.",
    "- Qərar: bu dəyərlər normal sifariş gəlirinin hesablanmasına xəsarət yetirirdi və generator tərəfindən yaradılmış ekstrem seçiminə məxsusluq göstərirdi.",
    "",
    "## Pandas və Polars",
    f"- pandas 3 ölçmə orta icra müddəti: {pandas_time:.6f} saniyə",
    f"- Polars lazy 3 ölçmə orta icra müddəti: {polars_time:.6f} saniyə",
    f"- Panda gəlir cəmi: {pandas_revenue:.2f}",
    f"- Polars gəlir cəmi: {polars_revenue_total:.2f}",
    f"- Eyni nəticə: {'bəli' if abs(pandas_revenue - polars_revenue_total) < 0.01 else 'xeyr'}",
    "",
    "## Polars planı",
    "```text",
    polars_plan,
    "```",
    "",
    "## Maraqlı alətlərdən öyrəndiklərimiz",
    "- Təsadüfi 15 sətrin nümunəsi generator datasının problemini yalnız ştatistik bütünlükdə deyil, sətr səviyyəsində aşkar etməyə kömək etdi.",
    "- Polars optimized explain planının öncədən təhlili join və filter ardıcıllığının icra yolunu dəqiq göstərdi.",
]

(ROOT / "REPORT.md").write_text("\n".join(report_lines), encoding="utf-8")
