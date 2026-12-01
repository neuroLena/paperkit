# malikussaid2025diagnosing

Malikussaid, S. C. Floresko, A. Romadhony et al. (2025). Diagnosing Heteroskedasticity and Resolving Multicollinearity Paradoxes in Physicochemical Property Prediction. International Conference on Knowledge and Smart Technology. https://doi.org/10.1109/kst67832.2026.11431952

Added by the evidence search for the discussion section. Everything below is from the abstract only:
add what you find in the full text and correct what is wrong.

## Question

## Design and sample

## Key findings

- This study illustrates how collinear predictors can mask or distort one another's contributions, supporting the caution that our bioimpedance measures should not be read as independent findings. (supports, in relation to: These seven measures are bioimpedance transforms of fat-free mass and body water and are intercorre…)

## Quotes

> "SHAP analysis resolved a critical multicollinearity paradox: despite a weak bivariate correlation of $0. 1 4 6$, molecular weight emerged as the single most important predictor (mean absolute SHAP value of 0.573), with its effect suppressed in simple correlations by confounding with topological polar surface area (TPSA)." (abstract)

## Limitations

## Abstract

Lipophilicity ($\log \mathrm{P}$) prediction remains central to drug discovery, yet linear regression models for this task frequently violate statistical assumptions in ways that invalidate their reported performance metrics. We analyzed 426,850 bioactive molecules from a rigorously curated intersection of PubChem, ChEMBL, and eMolecules databases, revealing severe heteroskedasticity in linear models predicting computed logP values (XLOGP3): residual variance increases 4.2-fold in lipophilic regions ($\log \mathrm{P}$ greater than 5) compared to balanced regions ($\log P 2$ to 4). Classical remediation strategiesWeighted Least Squares and Box-Cox transformation-failed to resolve this violation (Breusch-Pagan p-value less than 0.0001 for all variants). Tree-based ensemble methods (Random Forest $\mathrm{R}$-squared of $0. 7 6 4$, XGBoost $\mathrm{R}$-squared of $0. 7 6 5$) proved inherently robust to heteroskedasticity while delivering superior predictive performance. SHAP analysis resolved a critical multicollinearity paradox: despite a weak bivariate correlation of $0. 1 4 6$, molecular weight emerged as the single most important predictor (mean absolute SHAP value of 0.573), with its effect suppressed in simple correlations by confounding with topological polar surface area (TPSA). These findings demonstrate that standard linear models face fundamental challenges for computed lipophilicity prediction and provide a principled framework for interpreting ensemble models in QSAR applications.
