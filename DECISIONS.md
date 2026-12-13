# Qərar jurnalı

## 1. Dublikat sifarişlər
- **Qərar:** Tam eyni sifariş sətrini silmək.
- **Rədd edilən alternativ:** Bütün sətrləri saxlamaq.
- **Səbəb:** Təkrarlanan sətrin həmin sifarişi iki dəfə gəlir və sayda artırma ehtimalı var.

## 2. Dublikat müştərilər
- **Qərar:** Hər `customer_id` üçün birinci sətri saxlamaq.
- **Rədd edilən alternativ:** Dublikatları da saxlamaq və bir çoxlu merge nəticəsi almaq.
- **Səbəb:** Bir müştəri bir şəhər və e-poçt qeydi ilə birdən çox sifarişə qoşulmalıdır.

## 3. Boş və mənfi məbləğlər
- **Qərar:** `N/A`, sıfır və mənfi məbləğləri silmək.
- **Rədd edilən alternativ:** Median və ya sıfırla doldurmaq.
- **Səbəb:** Mənfi/məlum olmayan gəlir real müsbət sifariş gəliri kimi işlənə bilməz.

## 4. Tarixlər
- **Qərar:** 2026-dan kənar və parse edilə bilməyən tarixləri silmək.
- **Rədd edilən alternativ:** Hamısını saxlayıb ayda decode etməyə çalışmaq.
- **Səbəb:** Generator 2026 sifariş data yaratmalı idi; 2027 tarixi və parse olunmayan dəyərlər tarix keyfiyyəti problemdir.

## 5. Outlier məbləğlər
- **Qərar:** `Q3 + 3 × IQR` həddini keçən sətrləri silmək.
- **Rədd edilən alternativ:** Hər outlier-i saxlayıb pivotu çəkmək.
- **Səbəb:** 500 qat böyüdülmüş məbləğlər gəlir və ən böyük ay/şəhər nəticələrini sui-istifadə ilə təhrif edir.

## 6. Müştərisi tapılmayan sifarişlər
- **Qərar:** Sifarişləri left join ilə saxlamaq və `city` boş qalmasını qəbul etmək.
- **Rədd edilən alternativ:** Müştərisi olmayan sifarişləri tamamilə silmək.
- **Səbəb:** Sifariş sayını itirmədən uyğunsuzluğun ölçüsünü görmək və şəhər analitikindən yalnız city mövcud olanları daxil etmək.
