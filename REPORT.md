# Hesabat

## Tələbə məlumatı
- Tələbə ID: 2026201163
- Kodla yaradılan başlanğıc sifariş sətirləri: 61519
- Kodla yaradılan başlanğıc müştəri sətirləri: 2188
- Son təmizlənmiş sifariş sətirləri: 59215
- Son təmizlənmiş müştəri sətirləri: 2163
- Birləşdirmədə uyğun gələn sifarişlər: 58415
- Müştərisi tapılmayan sifarişlər: 800

## Atılan sətir qrupları
- Müştəri dublikatlarının silinməsi: 25 sətir (səhərdən 2188, sonra 2163); səbəb: Unikallıq: customer_id üzrə təkrarlanan sətirlər.
- Şəhər adlarının NFC və variant normalizasiyası: 0 sətir (səhərdən 2163, sonra 2163); səbəb: Ardıcıllıq və düzgünlük: Bakı/BAKU/baki və digər variantlar.
- Müştəri boş e-poçtlarının yoxlanması: 0 sətir (səhərdən 2163, sonra 2163); səbəb: Tamlıq: customers.email sütununda boş dəyərlər.
- Sifariş dublikatlarının silinməsi: 356 sətir (səhərdən 61519, sonra 61163); səbəb: Unikallıq: tamamən təkrarlanan sifariş sətrləri.
- Mənfi, sıfır və N/A məbləğlərin silinməsi: 498 sətir (səhərdən 61163, sonra 60665); səbəb: Dəqiqlik və tamlıq: 498 etibarsız/boş məbləğ.
- Tarix formatı və 2026 aralığının yoxlanması: 118 sətir (səhərdən 60665, sonra 60547); səbəb: Vaxtında olma və düzgünlük: 118 etibarsız/təlimat xarici tarix.
- Status dəyərlərinin normalizasiyası: 0 sətir (səhərdən 60547, sonra 60547); səbəb: Düzgünlük və ardıcıllıq: status sənədinin yoxlanması; 0 etibarsız status.
- Ekstrem məbləğ outlier-lərinin silinməsi: 1332 sətir (səhərdən 60547, sonra 59215); səbəb: Dəqiqlik: Q3+3 IQR həddi (170.15) üzrə 1332 outlier.

## Analitik nəticələr
- 1-ci və 2-ci tamamlanmış sifariş arasındakı günlərin medianası: 18.00
- Gəlirin ən çox olduğu ay və şəhər: 2026-04 / Sumqayıt (27908.48)
- Müştərisi tapılmayan sifarişlər left join ilə saxlanıldı və city məlumatı boş oldu; onlar fərqli müştəri rekordu kimi hesablanmadı, buna görə yalnız şəhər pivotuna daxil edilmədilər.

## Outlier qərarı
- Mənfi/sıfır/N/A məbləğlər silindi; > Q3+3IQR (170.15) olan 1332 ekstrem məbləğ sətiri silindi.
- Qərar: bu dəyərlər normal sifariş gəlirinin hesablanmasına xəsarət yetirirdi və generator tərəfindən yaradılmış ekstrem seçiminə məxsusluq göstərirdi.

## Pandas və Polars
- pandas 3 ölçmə orta icra müddəti: 0.044913 saniyə
- Polars lazy 3 ölçmə orta icra müddəti: 0.028917 saniyə
- Panda gəlir cəmi: 1211422.75
- Polars gəlir cəmi: 1211422.75
- Eyni nəticə: bəli

## Polars planı
```text
SORT BY [col("city"), col("month")]
  AGGREGATE[maintain_order: false]
    [col("amount").sum().alias("revenue")] BY [col("city"), col("month")]
    FROM
    simple π 3/3 ["city", "month", "amount"]
       WITH_COLUMNS:
       [col("order_date").dt.to_string().alias("month")] 
        simple π 3/3 ["order_date", "amount", "city"]
          INNER JOIN:
          BUILD SIDE: PreferRight
          LEFT PLAN ON: [col("customer_id")]
            simple π 3/3 ["order_date", "amount", ... 1 other column]
              FILTER (((((col("status").is_in([["completed", "cancelled", "new"]]) & (col("amount") > 0.0)) & (col("amount") <= 170.145)) & (col("order_date") >= 2026-01-01)) & (col("order_date") < 2027-01-01)) & (col("status") == "completed")).alias("amount")
              FROM
                simple π 4/4 ["order_date", "amount", ... 2 other columns]
                   WITH_COLUMNS:
                   [col("amount").cast(Float64), col("status").str.to_lowercase().str.strip_chars([null]), col("order_date").str.strptime(["raise"])] 
                    simple π 4/4 ["customer_id", "order_date", ... 2 other columns]
                      UNIQUE[maintain_order: false, keep_strategy: Any] BY None
                        DF ["order_id", "customer_id", "order_date", "status", ...]; PROJECT */5 COLUMNS
          RIGHT PLAN ON: [col("customer_id")]
            FILTER col("city").is_not_null()
            FROM
              simple π 2/2 ["city", "customer_id"]
                 WITH_COLUMNS:
                 [col("city").str.strip_chars([null]).str.to_lowercase().replace([["baki", "baku", … "lankaran"], ["Bakı", "Bakı", … "Lənkəran"]])] 
                  DF ["customer_id", "city", "email", "phone"]; PROJECT["customer_id", "city"] 2/4 COLUMNS
          END INNER JOIN
```

## Maraqlı alətlərdən öyrəndiklərimiz
- Təsadüfi 15 sətrin nümunəsi generator datasının problemini yalnız ştatistik bütünlükdə deyil, sətr səviyyəsində aşkar etməyə kömək etdi.
- Polars optimized explain planının öncədən təhlili join və filter ardıcıllığının icra yolunu dəqiq göstərdi.