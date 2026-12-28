# RSE Survey Reports

Project website and planning documents for my Institute for
Research Software Fellowship 2027 (January 2027 to March 2028).

The project adds a downloadable, reproducible, and citable report to the
existing [RSE Survey dashboard](https://rse-survey.soton.ac.uk/superset/dashboard/RSE_survey/)
for the [International RSE Survey](https://github.com/softwaresaved/RSE_survey_longitudinal).
RSE communities can customise the report for their questions, countries, and
years of interest.

Website: https://florence-bockting.github.io/resurvey/

## Contents

| Folder | Content |
| :-- | :-- |
| `site/` | Project website (Quarto) |
| `project-management/` | Software management plan and data rules |
| `free-text-answers/` | Method to find themes in free-text answers (prototypes and benchmarks) |

The code for the report is not in this repository. The current prototype is in
[nordic-rse/rse-survey-2026#15](https://github.com/nordic-rse/rse-survey-2026/pull/15).

## Build the website

```bash
quarto render site
```

The output is in `site/_site/`.

## Contact

See the [get involved](site/get-involved.qmd) page.

## License

[MIT](LICENSE)
