# Interpreting the outputs

The official test run is committed in [final/](final/). Other generated files stay out of Git.

| Generated file | Contents |
|---|---|
| `validation.json` | All validation trials, selected settings and model hashes |
| `final/metrics.json` | Accuracy, macro-F1, per-class precision, recall, F1 and support, raw confusion matrices and paired intervals |
| `final/predictions.csv` | One row per test image with its path, source group, background (plain/scene), ground truth and A/B/C predictions |
| `final/confusion.png` | Three matrices with true classes in rows, predictions in columns, counts as labels and row proportions as shading |

The proposed targets are macro-F1 ≥ 0.80 and recall ≥ 0.70 in every class for B. Both are checked in the result JSON. Evaluate all methods on the same self-collected web test set. Do not tune the models after reviewing that set.

The paired bootstrap resamples source groups (`design_id`) within each true class, retaining all images of a sampled group together. For each of 2,000 draws, all three methods use the same resampled groups. The 2.5th and 97.5th percentiles of the macro-F1 differences give marginal 95% intervals for B − A and B − C. An interval crossing zero does not establish that either method is better. These intervals describe test-sample uncertainty conditional on the fitted models, not variance across training seeds. Similar photos from different source groups can still be correlated.

Generated files are excluded from Git by default. Review identifiers in any per-image results before sharing. To publish aggregate results in the **private** repository after collecting data, explicitly stage the reviewed JSON and PNG files. Archive the existing final directory before an independently planned new evaluation.
