# Data dictionary

The source assignment describes the following fields (lowercase names used in the pipeline). The demonstration fixture uses the same schema, with independently invented values.

| Field | Definition |
|---|---|
| fiscal_qtr | Fiscal quarter of snapshot |
| account_id | Account identifier |
| global_account_id | Global account identifier |
| success_plan | Good, Better, Best or missing classification |
| product | Main product category |
| subproduct | Specific product within category |
| total_arr | Annual recurring revenue, including success-plan ARR |
| success_plan_arr | Portion of ARR attributable to the success plan |
| market_segment | Reported customer market segment |
| territory | Sales territory |
| geo | Geographic region |

Working financial key: quarter × account × product × subproduct × success plan. No unique subscription-line identifier was supplied. The fixture includes exact repeats, conflicting observations, missing plan labels and segment movement; it is not source data.
