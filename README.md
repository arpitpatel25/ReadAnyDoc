# ReadAnyDoc on OmniDocBench v1.6

`predictions.zip` holds the Markdown ReadAnyDoc 0.4.8 (Claude Haiku 5.5, default settings) returned for all 1,651 pages,
read in November 2026. Descriptions of figures are left out, because the benchmark has no text for figures. 39 pages that
Claude declined to read hold the page's OCR text instead.

The workflow in this branch scores them with OmniDocBench's own image and unchanged code. No model is called.
