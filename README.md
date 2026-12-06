# Know · Use · Like: do the three kinds of evidence about Notion agree?

Interactive single-page report. **Independent analysis. Not affiliated with Notion**; no Notion logo or branding.

- Open `index.html` in any browser (offline, no server, no runtime fetch).
- Rebuild: `python3 build.py` (Python 3.12+). It reads `data/*.csv`, computes every number and headline, and inlines CSS, JS and data into one `index.html`.
- `template.html` holds the markup, styles and JS; `build.py` injects the data.

## Sources
- Google Trends, US, monthly (partial 2026-11 excluded everywhere)
- English Wikipedia pageviews, Notion and Jira (secondary; Notion starts 2021-07)
- App Store aggregates, latest 500 US iPhone reviews, 22 Feb – 16 Nov 2026 (no review text used)
- Stack Overflow Developer Survey 2023–2025, `StackExchange/Survey`, `technology.json`, key `OfficeStackAsync`: dataset `_prof` (professional developers) and all respondents. Entered in `build.py` and checked against the archive: the professional-developer table equals the one supplied, and all counts, n and percentages match the archive files. Percentages are the archive's own `percent` field rounded half-up (dividing counts would give Confluence 2024 = 35.2 and Asana 2024 = 4.8).

## Notes
- The App Store data cover the Notion app only, so the Like layer shows "no data" when Notion is not selected; Wikipedia covers Notion and Jira only; the survey ends in 2025. The page says so wherever a layer has no data, and never interpolates.
- "Nearest survey year" is shown as is and labelled as not interpolated.
- Indexed = each series divided by its own 2023 value (search and Wikipedia: 2023 average; survey: 2023 share).
- Months with fewer than 40 reviews (Feb, Aug, Oct, Nov) are marked low confidence.
- Limits: no non-developer users; no conversion rate; iPhone/US/latest-500 sample; keyword tags mean "mentioned"; no causation.

## Data coverage and what was checked later

- The timeline marks the **comparable windows** with shaded bands (ranges computed in `build.py`). No period has search, survey and review data together: search interest runs Nov 2021 to Oct 2026, the survey 2023–2025, App Store reviews Feb 2026 to Oct 2026 (Notion app only). Know and Use overlap 2023–2025 (36 months); Know and Like overlap Feb–Oct 2026 (9 months); Use and Like never overlap, so they are not compared.
- `fetch_reviews.py` archives the newest US App Store reviews (Apple's public feed returns at most 500, ten pages of 50) into `reviews_archive/`. Run it monthly so the review history grows. `build.py` does not read this archive yet.
- `data/so_raw/technology_2022.json` and `technology_2026.json` come from github.com/StackExchange/Survey (`packages/archive/<year>/json/`). They were checked, **not plotted**:
  - 2022 has the same question key (`OfficeStackAsync`), but Trello reads 31.6% in 2022 against 19.1% in 2023 while Notion barely moves, so it is not joined to the 2023–2025 series.
  - The 2026 technology file has no `OfficeStackAsync`; it asks about knowledge-management platforms (`KnowMgmt`) instead. Other 2026 chapter files were not checked.
