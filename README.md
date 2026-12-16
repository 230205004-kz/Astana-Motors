# project2-astana-motors

**Case:** Astana Motors Manufacturing Kazakhstan (AMMKZ), Almaty. Is late arrival of imported parts kits the bottleneck that holds back output?

**Important:** the shift-level data is **simulated**. No public shift log exists. The log is anchored on real public numbers (below). The effects inside it are assumptions written in `generate_data.py` before any test was run. Results show the method; they are not measurements of the real plant.

## Files
| File | What it is |
|---|---|
| `data_raw.csv` | Simulated log as an export would look: duplicates, mixed date formats, typos, hours vs minutes, missing codes, impossible values (1,446 rows, 14 columns) |
| `data_clean.csv` | Cleaned file (1,428 rows, 16 columns) |
| `analysis.ipynb` | Cleaning step by step, outlier decisions, two hypothesis tests |
| `generate_data.py` | Simulation script, random seed 2026 (same raw file every run) |
| `data_dictionary.csv` | Every column: meaning, type, unit, allowed range, missing code |
| `data_note.pdf` | 1 page: sources, content, what is missing, bias check, what not to use it for |
| `memo.pdf` | 1 page: Problem, Bottleneck, H1, H0, Result, Advice |
| `test_results.json` | Numbers written by the notebook and used in the memo |

## How to reproduce
```
pip install pandas numpy scipy statsmodels matplotlib
python generate_data.py          # writes data_raw.csv
# run analysis.ipynb top to bottom -> data_clean.csv, test_results.json
```

## Hypotheses (tested at alpha = 0.05)
1. **H0:** mean output (% of plan) is the same on late-parts and on-time shifts. Welch t-test. Result: H0 rejected (about 10.5 points lower when parts are late).
2. **H0:** the line-stop rate is the same for Chery, Haval and Changan. Chi-square. Result: H0 not rejected.

## Real base (all accessed 15 Dec 2026)
- AMMKZ output Jan-Jun 2026 = 25,678 cars: https://forbes.kz/articles/premer-ministr-bektenov-poruchil-smagulovu-naladit-proizvodstvo-byd-4794f4
- Capacity 120,000 cars a year: https://24.kz/ru/news/social/744173-kak-rabotayut-zavody-astana-motors
- Earlier plan 90,000 cars a year: https://www.inbusiness.kz/ru/news/astana-motors-lokalizuet-avtokomponenty
- Plant launched Sept 2025, three plants make about every 4th new car in Kazakhstan: https://digitalbusiness.kz/2025-12-10/otsborki-kproizvodstvu-kak-astana-motors-vlozhila-okolo-250-mlrd-tenge-vavtoprom-kazahstana/
- Plan 40% domestic / 60% export at full capacity: https://kapital.kz/business/143100/kak-proizvodyat-avtomobili-na-zavodah-astana-motors-v-almaty.html
- Dealer sales below 2025 record while plants produce more: https://kolesa.kz/content/news/bolee-chem-na-tret-vyros-vypusk-avto-v-kazahstane/
- Government meeting on the car industry, 21 Jul 2026: https://primeminister.kz/assets/media/k-zp-ot-21-iiulia-2026-g.pdf
- Localization target 51% in 5 years: https://www.zakon.kz/ekonomika-biznes/6500419-kak-rabotayut-zavody-nurlana-smagulova-v-almaty.html

## Assumptions (not real)
Brand shares 40/35/25 %; 300 working days; second shift staffed on 3-8 % of days; 22 % of running shifts have late parts; each day of delay cuts output 6 % (max 5 days); stop probability 8 % + 22 points if late + brand add-on (Chery 0, Haval 2, Changan 5 points).
Note: the Changan add-on exists in the generator, but test 2 did not detect it. With about 255 running shifts per brand the test has low power. This is a real lesson: "H0 not rejected" is not "no difference".

## Limits
Only one plant, 16 Sep 2025 to 30 Jun 2026 (ramp-up). No personal data. Do not use for statements about the real company.
