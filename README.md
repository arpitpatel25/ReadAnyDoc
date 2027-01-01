# ReadAnyDoc on OmniDocBench v1.6

`predictions.zip` holds the Markdown that ReadAnyDoc 0.4.9 (Claude Haiku 5.5, default settings) returned for all 1,651
pages, in one run on 26 November 2026. Descriptions of figures are left out, because the benchmark has no text for
figures. Two pages came back empty and are scored as empty.

The workflow in this branch scores them with OmniDocBench's own image and unchanged code. No model is called.
