# Reviewed experiment data

The active collection has 2,571 training images (2,315 filtered TrashNet and 256 supplementary images), 58 ordinary-web validation images, and 257 ordinary-web test images. Web images are independently curated for material classification, rather than taken from an ML benchmark. They are not campus photographs. Source URLs, creators, licences, collection dates and SHA-256 identities are retained in `collection.csv`.

The original PR collection and results are preserved in `../archive/initial_2026_12_11/`. `review_decisions.json` records source/visual evidence; `revision_audit.csv` maps every original record to its revised label, role and reason. `exclusions.csv` includes the original five exclusions and 91 additional exclusions. The original library folders and ZIPs remain historical snapshots; [the membership map](../../../datasets/experiment_membership.csv) supplies corrected roles and labels.

The review corrects `web:362` from paper to cardboard based on its source's explicit cardboard-box description. Seven person, scene or illustration images fail the existing material-object rule. Printed labels on identifiable objects remain eligible. These decisions are based on image/source properties, not on prediction correctness.

Known author aliases are canonicalized globally, including across different material classes. Reviewed product families and previous design groups are joined transitively. For a cluster crossing splits, the original test has priority over validation, and validation over training: lower-priority records are excluded. No original test image becomes training or validation data. This removes 76 training and eight validation records. Cluster IDs describe dependence controls, not verified physical objects. Unrecognized or unreadable product identities can remain.

The test contains 201 clusters. Because a cluster can span materials, confidence intervals resample complete clusters without class stratification, with the same 2,000 bootstrap draws paired across A/B/C. The intervals describe sample uncertainty conditional on the fitted models, not training-seed variation.

The original test outcomes were already inspected before this correction. This run is explicitly a post-review re-evaluation, not a new blind final test. Model/hyperparameter choices use only the revised validation split; the original search grid is unchanged. A separately collected, locked test set would be needed for a new blind assessment. B and C have the same selected epoch count but different numbers of optimizer steps.
