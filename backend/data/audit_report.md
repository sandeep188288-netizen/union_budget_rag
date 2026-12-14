# Union Budget 2026–27 Dataset Audit Report

- **Total Documents:** 4
- **Total Pages:** 206
- **Total Size:** 7.79 MB
- **Total Detected Tables:** 156
- **Scanned / OCR-Required Pages:** 0

## 1. Document Metrics

| Document | Pages | Size (MB) | Avg Chars/Pg | Low-Text | Scanned | Multi-Col | Table Pgs | Tables | Max Cols |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| budget_speech.pdf | 65 | 0.65 | 1575 | 2 | 0 | 4 | 14 | 16 | 4 |
| memo.pdf | 100 | 2.98 | 2135 | 4 | 0 | 43 | 46 | 63 | 5 |
| budget_at_a_glance.pdf | 25 | 2.62 | 2190 | 2 | 0 | 19 | 9 | 75 | 3 |
| frbm1.pdf | 16 | 1.55 | 2564 | 3 | 0 | 10 | 2 | 2 | 6 |

## 2. Representative Page Parser Benchmark

| Document | Sample Pg | PyMuPDF4LLM (s / fin) | PDFPlumber (s / fin) | PyPDF (s / fin) | MD Pipes | Recommendation |
| :--- | ---: | :---: | :---: | :---: | :---: | :--- |
| budget_speech.pdf | 60 | 0.639s / 13 | 0.065s / 19 | 0.022s / 13 | Yes | Hybrid: PyMuPDF4LLM for text + PDFPlumber for table pages |
| memo.pdf | 89 | 0.360s / 4 | 0.087s / 6 | 0.043s / 4 | Yes | Hybrid: PyMuPDF4LLM for text + PDFPlumber for table pages |
| budget_at_a_glance.pdf | 13 | 0.280s / 48 | 0.113s / 52 | 0.040s / 48 | No | Hybrid: PyMuPDF4LLM for text + PDFPlumber for table pages |
| frbm1.pdf | 9 | 0.515s / 15 | 0.120s / 17 | 0.011s / 15 | Yes | PyMuPDF4LLM primary + PDFPlumber fallback for dense tables |

## 3. Sample Extractions (First 10 Non-Empty Lines)

### budget_speech.pdf (Page 60)

**PyMuPDF4LLM**
```text
56
|**S. No.**|**Commodity**|**Rate of Basi**<br>**Du**<br>**From**<br>**(per cent)**|**c Customs**<br>**ty**<br>**To**<br>**(per cent)**|
|---|---|---|---|
||drugs, medicines and food for<br>special medical purposes, when<br>imported forpersonal use|||
|**VIII.**|**Personal Imports(with effect from**|**01.04.2026)**||
|12.|All dutiable goods, imported for<br>personal use under Chapter<br>heading 9804|10%/20%|10%|
_Note: Description of entries is indicative. Notification/Tariff may be referred for complete description._
# **C.2 Increase/Modification in Customs duty [with effect from 02.02.2026]**
|**S.**|**Commodity**|**Rate of B**|**asic Customs**|
|---|---|---|---|
```

**PDFPlumber**
```text
56
S. No. Commodity Rate of Basic Customs
Duty
From To
(per cent) (per cent)
drugs, medicines and food for
special medical purposes, when
imported for personal use
VIII. Personal Imports (with effect from 01.04.2026)
12. All dutiable goods, imported for 10%/20% 10%
```

**PyPDF**
```text
56
Note: Description of entries is indicative. Notification/Tariff may be
referred for complete description.
C.2 Increase/Modification in Customs duty [with effect from
02.02.2026]
S.
No.
Commodity Rate of Basic Customs
Duty
From
```

### memo.pdf (Page 89)

**PyMuPDF4LLM**
```text
|**Sl. No.**|**S. No. of**<br>**TABLE I in**<br>**notification**<br>**No. 45/2025-**<br>**Customs**|**Brief Description**|
|---|---|---|
|10.|287|CD-ROMs containing books of an educational nature, journals,<br>periodicals(magazines)or newspapers|
|11.|310|Loco simulators|
_*Effective BCD rate will remain the same for Sl.No. 5 and 6._
_Note: Description of entries is indicative. Notification may be referred to for complete description._
- (d) Other changes in the exemption entries of notification No. 45/2025-Customs:
- (i) Sunset-clause for the following entries is being removed **with effect from 02.02.2026** :
|**Sl. No.**|**S. No. of TABLE**<br>**I in notification**<br>**No. 45/2025-**<br>**Customs**|**Brief Description**|
|---|---|---|
```

**PDFPlumber**
```text
S.No. of
TABLE I in
Sl. No. notification
Brief Description
No. 45/2025-
Customs
10. CD-ROMs containing books of an educational nature, journals,
287
periodicals (magazines) or newspapers
11. Loco simulators
```

**PyPDF**
```text
Sl. No.
S. No. of
TABLE I in
notification
No. 45/2025-
Customs
Brief Description
10. 287 CD-ROMs containing books of an educational nature, journals,
periodicals (magazines) or newspapers
11. 310 Loco simulators
```

### budget_at_a_glance.pdf (Page 13)

**PyMuPDF4LLM**
```text
9
# **व्यय की संरचना** न(` लाख करोड़ में)
## **COMPOSITION OF EXPENDITURE** (₹ in lakh crore)
<!-- Start of picture text -->
Establishment Expenditure<br>60.00 Central Sector Schemes/Projects<br>Other Central Sector Expenditure 53.47<br>Centrally Sponsored Schemes 49.65<br>50.00 Other Grants/Loans/Transfers 46.53 3.12<br>44.43<br>Finance Commission Grants 41.93 2.73 5.49<br>Total 3.85 4.20<br>37.94 3.36<br>40.00 35.10 3.18 4.02<br>4.45<br>2.18 4.38 17.61<br>1.92 16.99<br>4.54<br>30.00 26.86 3.84 14.21<br>13.22<br>23.15 11.05<br>21.42 1.99 7.98 10.11<br>3.10<br>20.00 2.96<br>2.85<br>7.27 17.72<br>6.23 6.77 13.57 12.10 14.46 14.23 14.94 16.37<br>10.00 7.57<br>5.88 6.38<br>4.73 5.21 5.70 5.94 6.93 7.15 7.69 8.29 7.83 8.24<br>0.00<br>2017-18 2018-19 2019-20 2020-21 2021-22 2022-23 2023-24 2024-25 2025-26 RE 2026-27 BE<br><!-- End of picture text -->
# **राजस्व और प ंजीगत व्यय की संरचना** (कुल व्यय का %) **COMPOSITION OF REVENUE AND CAPITAL** न **EXPENDITURE** (% of Total Expenditure)
<!-- Start of picture text -->
100%<br>90%<br>80%<br>70%<br>67.9%<br>60% 78.8% 78.4% 80.6% 81.3% 78.0% 75.0% 71.8% 71.5% 71.7%<br>50%<br>40%<br>30%<br>9.2%<br>6.8% 5.9% 6.2%<br>20% 8.9% 8.3% 6.9% 6.6% 6.4% 7.3%<br>10% 12.3% 13.3% 12.5% 12.1% 15.6% 17.6% 21.4% 22.6% 22.1% 22.8%<br>0%<br>Capital Expenditure Grant in Aid Capex Revenue Expenditure (other than GIA Capex)<br>2017-18 2018-19 2019-20 2020-21 2021-22 2022-23 2023-24 2024-25 2025-26 RE 2026-27 BE<br><!-- End of picture text -->
- प्रगपतिील रूि से, प्रभावी कैिेक्स वर्षों से बढी है जबपक राजस्व लेखा िर व्यय कम हुआ है, जो व्यय की सुधारात्मक गुणवत्ता का संकेत देता है।
- Progressively, share of effective capex has increased over the years while expenditure on revenue account has come down, indicating improved quality of expenditure.
```

**PDFPlumber**
```text
9
व्यय की सरं चना
(` लाख करोड़ में)
न
COMPOSITION OF EXPENDITURE
(₹ in lakh crore)
Establishment Expenditure
60.00 Central Sector Schemes/Projects
Other Central Sector Expenditure 53.47
Centrally Sponsored Schemes 49.65
```

**PyPDF**
```text
9
न
न
व्यय की संरचना (` लाख करोड़ में)
COMPOSITION OF EXPENDITURE (₹ in lakh crore)
राजस्व और प ंजीगत व्यय की संरचना (कु ल व्यय का %)
COMPOSITION OF REVENUE AND CAPITAL
EXPENDITURE (% of Total Expenditure)
* प्रगपतिील रूि से, प्रभावी कै िेक्स वर्षों से बढी है जबपक राजस्व लेखा िर व्यय कम हुआ है, जो व्यय की सुधारात्मक गुणवत्ता का संके त देता है।
*  Progressively, share of effective capex has increased over the years while expenditure on revenue account has come down, indicating improved
```

### frbm1.pdf (Page 9)

**PyMuPDF4LLM**
```text
3
# **Macroeconomic Framework Statement (Economic Performance at a Glance)**
|||**Absolute**|**value**|**Percentag**|**e change**|
|---|---|---|---|---|---|
|**S.No.**|**Item**|**April-Dec**|**ember**|**April-De**|**cember**|
|||**2024-25**|**2025-26**|**2024-25**|**2025-26**|
||**Real Sec**|**tor**||||
|1|**GDP at Market Prices(₹ Crore) **<sup>**@**</sup>|||||
|(a)|At currentprice|33068145|35713886|9.8|8.0|
|(b)|At 2011-12price|18796955|20189919|6.5|7.4|
```

**PDFPlumber**
```text
3
Macroeconomic Framework Statement (Economic Performance at a Glance)
Absolute value Percentage change
S.No. Item April-December April-December
2024-25 2025-26 2024-25 2025-26
Real Sector
1 GDP at Market Prices (₹ Crore) @
(a) At current price 33068145 35713886 9.8 8.0
(b) At 2011-12 price 18796955 20189919 6.5 7.4
2 Index of Industrial Production@@ 149.3 154.2 4.2 3.3
```

**PyPDF**
```text
3
Macroeconomic Framework Statement (Economic Performance at a Glance)
S.No. Item
Absolute value Percentage change
April-December April-December
2024-25 2025-26 2024-25 2025-26
Real Sector
1 GDP at Market Prices (₹ Crore) @
(a) At current price 33068145 35713886 9.8 8.0
(b) At 2011-12 price 18796955 20189919 6.5 7.4
```
