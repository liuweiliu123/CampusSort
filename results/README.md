# Interpreting the outputs

The completed [post-review web evaluation](../experiments/web_evaluation/README.md) includes corrected source records, metrics, per-image predictions, confusion matrices and a full execution log. Its test set has 257 ordinary-web images in 201 connected author/product clusters. Original results and the original Kaggle notebook are preserved in its archive. Because those test outcomes were already inspected before the correction, the revised scores are a re-evaluation rather than a new blind test.

Only [preview.json](preview.json) is included with the demo. The decreasing cross-entropy values describe the training batches. They do not measure performance on new campus items.

| Generated file | Contents |
|---|---|
| `validation.json` | All validation trials, selected settings and model hashes |
| `final/metrics.json` | Accuracy, macro-F1, per-class precision, recall, F1 and support, raw confusion matrices and paired intervals |
| `final/predictions.csv` | One row per test photo with anonymous identifiers, scene, ground truth and A/B/C predictions |
| `final/confusion.png` | Three matrices with true classes in rows, predictions in columns, counts as labels and row proportions as shading |

The proposed targets are macro-F1 ≥ 0.80 and recall ≥ 0.70 in every class for B. Both are checked in the result JSON. Evaluate all methods on the same independently collected campus test set. Do not tune the models after reviewing that set.

The original campus-photo pipeline resamples physical items within each true class. The separate web experiment resamples whole connected author/product clusters without stratification, because an author or family can span several materials. For each of 2,000 draws, all three methods use the same resampled clusters. The 2.5th and 97.5th percentiles of the macro-F1 differences give marginal 95% intervals for B − A and B − C. An interval crossing zero does not establish that either method is better. These intervals describe test-sample uncertainty conditional on the fitted models, not variance across training seeds. Web clusters are not verified physical items, and unidentified product similarities can remain.

Generated files are excluded from Git by default. Review identifiers in any per-image results before sharing. To publish aggregate results in the **private** repository after collecting data, explicitly stage the reviewed JSON and PNG files. Archive the existing final directory before an independently planned new evaluation.
