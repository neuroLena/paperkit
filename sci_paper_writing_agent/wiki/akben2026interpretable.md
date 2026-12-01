# akben2026interpretable

S. B. Akben, Hilal Yumrutaş (2026). Interpretable machine learning for gallstone risk prediction: an ensemble stacking approach with SHAP analysis.. Computer Methods in Biomechanics and Biomedical Engineering. https://doi.org/10.1080/10255842.2026.2714840

Added by the evidence search for the discussion section. Everything below is from the abstract only:
add what you find in the full text and correct what is wrong.

## Question

## Design and sample

## Key findings

- This study found severe multicollinearity among bioimpedance and related features in a prediction model, echoing the redundancy among our bioimpedance measures. (supports, in relation to: These seven measures are bioimpedance transforms of fat-free mass and body water and are intercorre…)

## Quotes

> "However, substantial multicollinearity (VIF >100) caused directional instability for vitamin D and diabetes." (abstract)

## Limitations

## Abstract

Gallstone disease is a gastrointestinal condition requiring accessible, low-cost screening tools. We developed an interpretable ensemble stacking model for noninvasive gallstone prediction using bioimpedance/laboratory data from 319 individuals (157 patients, 162 controls) with 38 features. Bayesian-optimized SVM, logistic regression, and decision tree models were combined with a deep neural network meta-learner. Ten repeated nested cross-validation yielded 82.3% accuracy and 85.7% AUC, outperforming classical stacking and eight algorithms. SHAP identified CRP, liver enzymes, and HDL cholesterol as key, clinically consistent contributors. However, substantial multicollinearity (VIF >100) caused directional instability for vitamin D and diabetes. Prospective multicenter validation remains necessary before implementation.
