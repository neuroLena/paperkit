# he2026architecture

Jun-Shan He (2026). Architecture Matters More Than Modalities: An Empirical Study of Multi-Modal Graph Neural Networks for Gene Function Prediction. Proceedings of the 2026 2nd International Conference on Big Data and Intelligent Medicine. https://doi.org/10.1145/3816325.3843649

Added by the evidence search for the discussion section. Everything below is from the abstract only:
add what you find in the full text and correct what is wrong.

## Question

## Design and sample

## Key findings

- In multi-modal gene function prediction, the choice of model architecture mattered more than which input modalities were used, paralleling the finding that measure type can matter as much as modality. (supports, in relation to: Across individual feature sets, overlap varied as widely within modalities as between them, so the …)

## Quotes

> "We conduct a systematic empirical study finding that neural architecture choice matters more than input modality selection in our multi-modal GNN setting for gene function prediction." (abstract)

## Limitations

## Abstract

Gene function prediction remains a central challenge in genomics, yet comparatively few deep learning studies leverage single-cell transcriptomic data directly. We conduct a systematic empirical study finding that neural architecture choice matters more than input modality selection in our multi-modal GNN setting for gene function prediction. Integrating single-cell co-expression networks, gene-level genomic features, and PPI data within a GNN framework, we evaluate 10,000 genes across 250 GO terms through 5-fold cross-validation, four baselines, eight ablation configurations, inductive split evaluation, and zero-shot prediction for 3,992 unannotated genes. In the evaluated baseline and ablation comparisons, GAT improves micro-AUPR over GCN by 52–63%, while adding or removing entire modalities produces only marginal changes. A GO hierarchy-aware loss improves ontological consistency from 69% to 74% without reducing predictive performance. We identify key limitations: label propagation outperforms the evaluated deep models (Fmax=0.619 vs. 0.585); element-wise graph fusion does not preserve edge-type identity; and shallow single-cell feature extraction discards cell-type-resolved information. Our study provides an empirical reference for multi-modal GNN-based gene function prediction and practical directions for future methodological development.
