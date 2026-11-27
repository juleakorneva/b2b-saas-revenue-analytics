# Beyond Revenue Growth

B2B SaaS | Customer Success | Revenue Analytics

## Business Objective

Identify revenue retention risks and expansion opportunities to support strategic Customer Success decisions in a B2B SaaS business.

## Executive Summary

- 15.2% annual ARR growth.
- 69% of net revenue growth driven by existing paying accounts.
- $96.3M in ARR reductions from still-paying customers.

## Dataset

The analysis is based on fictional B2B SaaS data:

- 1,844,035 records
- 11 variables
- 8 quarterly snapshots (FY24 Q1 – FY25 Q4)

[Download dataset — Google Drive](https://drive.google.com/file/d/1lmBH2MP8gjDO7IcX5ipMvMfZxMGg2CJD/view?usp=drivesdk)

The dataset is fictional. Redistribution rights have not been independently confirmed.

## Analytical Approach

- Data quality assessment and financial reconciliation
- ARR growth decomposition
- Customer retention and revenue contraction analysis
- Product adoption and expansion opportunities
- Customer segment migration
- Success Plan performance
- Sensitivity analysis

## Tools

Python, pandas, Jupyter Notebook

## Project Files

- [Analysis notebook](case_study.ipynb) — authoritative implementation, including cleaning, reconciliation and analysis.
- [Data dictionary](data_dictionary.md)
- [Executive presentation](Beyond%20Revenue%20Growth%20-%20B2B%20SaaS%20Case%20Study.pdf)
- [Full business case in Notion](https://app.notion.com/p/425c04ee78f1816c8f0cdd99741f9cdd)

## Reproducibility

The final notebook includes 19 presentation-figure checks. An independent recalculation on the original CSV using the notebook's financial selection and aggregation rules passed all 19 checks (pandas 2.2.3). This was not a full fresh cell-by-cell execution of the notebook.

### Run locally

1. Download the CSV using the dataset link above and save it as `offer_analytics_case_data (1).csv` in the same directory as `case_study.ipynb`.
2. In that directory, install the dependencies and launch Jupyter:

   ```bash
   python -m pip install pandas==2.2.3 notebook
   python -m notebook
   ```

3. Open `case_study.ipynb`, select a Python 3 kernel and choose **Run All**.
4. Check the final output: `PASS — 19 slide figures checked`.

The notebook is the authoritative implementation. The dataset is approximately 150 MB; processing requires additional RAM.

## Limitations

The analysis uses quarterly snapshots; retention metrics are proxies rather than contractual churn measures. Product adoption and paid-plan growth do not establish causal effects. Recommendations are proposed interventions, not measured outcomes.
