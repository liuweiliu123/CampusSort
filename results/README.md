# Interpreting the outputs

The completed [independent web evaluation](../experiments/web_evaluation/README.md) includes reviewed metrics, per-image predictions, a confusion matrix and the executed Notebook. Its test set has 264 ordinary-web images grouped by source/product clusters.

Only [preview.json](preview.json) is included with the demo. The decreasing cross-entropy values describe the training batches. They do not measure performance on new campus items.

| Generated file | Contents |
|---|---|
| `validation.json` | All validation trials, selected settings and model hashes |
| `final/metrics.json` | Accuracy, macro-F1, per-class precision, recall, F1 and support, raw confusion matrices and paired intervals |
| `final/predictions.csv` | One row per test photo with anonymous identifiers, scene, ground truth and A/B/C predictions |
| `final/confusion.png` | Three matrices with true classes in rows, predictions in columns, counts as labels and row proportions as shading |

The proposed targets are macro-F1 ≥ 0.80 and recall ≥ 0.70 in every class for B. Both are checked in the result JSON. Evaluate all methods on the same independently collected campus test set. Do not tune the models after reviewing that set.

The paired bootstrap resamples physical items within each true class, retaining all photos of the sampled items together. For each of 2,000 draws, all three methods use the same resampled items. The 2.5th and 97.5th percentiles of the macro-F1 differences give marginal 95% intervals for B − A and B − C. An interval crossing zero does not establish that either method is better. These intervals describe test-sample uncertainty conditional on the fitted models, not variance across training seeds. Similar designs across different physical items can still be correlated.

Generated files are excluded from Git by default. Review identifiers in any per-image results before sharing. To publish aggregate results in the **private** repository after collecting data, explicitly stage the reviewed JSON and PNG files. Archive the existing final directory before an independently planned new evaluation.
