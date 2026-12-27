# v2_story: story version of the EDA

A second, separate version of the exploratory analysis. It re-tells the same data as a business story for the 12-slide presentation. The original notebooks (`../notebooks/01` to `06`), figures and deck are untouched.

| Path | Contents |
|---|---|
| `notebooks/story_eda.ipynb` | One notebook, five story sections; recomputes every number from `../data/processed/orders_level.csv` and checks it against Chapter 4 |
| `outputs/figures_slides/` | The nine charts used on slides 3 to 11 |
| `outputs/tables/` | Tables behind each chart and `story_checks_vs_chapter4.csv` |
| `docs/slide_outline.md` | Slide titles, bullets and the chart for each slide |

Shared with the main project (not copied): `../src/eda_style.py` (TikTok palette, TikTok Sans), `../src/features.py`, and the de-identified data.

To rerun (project root): open `notebooks/story_eda.ipynb` with the project `.venv` kernel and run all cells. The last cell stops with an error if any number differs from Chapter 4.

Privacy: only the de-identified order-level file is used; nothing personal is printed or saved.
