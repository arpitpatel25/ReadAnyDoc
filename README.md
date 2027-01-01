# ReadAnyDoc on OmniDocBench v1.6

`predictions.zip` holds the Markdown that ReadAnyDoc 0.4.9 (Claude Haiku 5.5, plus Claude Sonnet 5.5 on 42 pages; default settings) returned for all 1,651
pages, in one run on 26 November 2026. Descriptions of figures are left out, because the benchmark has no text for
figures. Two pages came back empty and are scored as empty.

The workflow in this branch scores them with OmniDocBench's own image and unchanged code. No model is called.

## Result (official image, v1.6, 1,651 pages, page-level)

| Overall | Text Edit | Formula CDM | Table TEDS | Table TEDS-S | Read Order Edit |
|---|---|---|---|---|---|
| 92.85 | 0.0500 | 92.74 | 90.80 | 93.94 | 0.1399 |

Run: https://github.com/arpitpatel25/ReadAnyDoc/actions/runs/53139189171 (1 January 2027). Its output is in `result/`.
