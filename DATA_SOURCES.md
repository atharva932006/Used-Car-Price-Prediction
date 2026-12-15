# Data sources

## Used by the app: `data/modern/used_cars_2025_2026.csv` (36,919 rows)

Copied from [Sidd-0710/car-price-prediction](https://github.com/Sidd-0710/car-price-prediction), which merges four public Kaggle datasets and records these licences. Prices were converted from lakh to rupees and columns renamed. No row or price was invented or altered beyond that.

| `source` | Kaggle dataset | Platform | Collected | Licence stated |
|---|---|---|---|---|
| `cardekho_2026` | sumangoudakaggle/second-hand-car-dataset-cardekho | CarDekho | Files dated 30 Apr 2026 | MIT |
| `cardekho_2025` | pankajmaulekhi/indian-second-hand-cars-dataset | CarDekho | File dated 31 Aug 2025 | CC0 |
| `cars24_2025` | sukhmansaran/used-cars-prices-cars-24 | Cars24 | File dated 27 Jul 2025 | Apache 2.0 |
| `spinny_2025` | abhiramasdf/indian-used-cars-dataset | Spinny | Jan to Aug 2025 | MIT |

The listings were scraped from those platforms and shared for learning and research. The licences above are as reported by the merging project; check them and the platforms' terms before any commercial use.

A newer Cars24 snapshot (Aug 2026) exists in another student repository, but it has no licence, so it was not used.

## Kept as the original baseline: `data/used_cars.csv` (980 rows)

The project's first CarDekho sample. It ends at model year 2020 and holds 2020 prices. It is not mixed into the new model: matched by name, age and kilometres, the new model values those cars about 22% above their 2020 asking price.

## Car images and fonts

- Car renders: made for this project from [Car Concept](https://github.com/KhronosGroup/glTF-Sample-Assets/tree/main/Models/CarConcept), © 2024 Darmstadt Graphics Group GmbH, model and textures by Eric Chadwick, based on a public-domain model by Unity Fan. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Repainted, relit, logos removed. Keep the footer credit.
- Fonts: Anton and DM Sans, SIL Open Font License (`frontend/fonts/`).
