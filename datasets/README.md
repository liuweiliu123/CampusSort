# Curated image libraries

These are the two original reviewed collection snapshots supplied for the PR, with their matching ZIP downloads. Images, numbering, source/permission records and audit files are preserved. OS `.DS_Store` files are omitted from the folders. Every image hash and every archive member was checked against its copied folder.

| Library | Paper | Cardboard | Plastic | Metal | Glass | Total |
|---|---:|---:|---:|---:|---:|---:|
| [Candidate library](CampusSort_candidate_library/) · [ZIP](CampusSort_candidate_library.zip) | 86 | 62 | 150 | 150 | 150 | 598 |
| [Original final-test collection](CampusSort_final_test_selected/) · [ZIP](CampusSort_final_test_selected.zip) | 84 | 50 | 60 | 63 | 76 | 333 |

The candidate library already contains all 333 images in the original final-test collection. **Do not train on the entire candidate library:** it includes validation/test images.

The name `CampusSort_final_test_selected` and statements in its original Chinese README describe the collection before training. After the original three exclusions and the PR review corrections, the active experiment uses **58 validation and 257 test images** from that collection. The candidate library contributes **256 other images to training**; 27 candidate-library images are excluded in total. The [completed experiment](../experiments/web_evaluation/README.md) is the authoritative record of current roles and results. Its [revision audit](../experiments/web_evaluation/data/revision_audit.csv) records every correction and exclusion. The original run is preserved in the experiment's archive.

[experiment_membership.csv](experiment_membership.csv) maps every image in both libraries to its actual `train`, `val`, `test` or `excluded` role by SHA-256. `original_label` records the unchanged library label; `experiment_label` records the corrected active label. In particular, `web:362` is cardboard even though its historical folder says paper. Use the membership map when constructing a dataset, rather than assigning labels from the historical folders. The retained image numbers differ between the two exports; use hashes and source IDs to join them. [verification.json](verification.json) records current roles, original library counts and unchanged ZIP checksums.

Each folder includes an offline `浏览图片.html` gallery, `manifest.csv`, `counts.csv`, its original Chinese collection notes and audit records. Original local source paths are historical provenance; use the repository-relative image paths when opening or processing the copied images. Source URLs, creators and license fields are preserved rather than inferred.

**Current attribution and permissions:** the [source/license addendum](../data/provenance/README.md) supersedes the corresponding historical creator/license fields for 23 validation/test images, matched by source ID and SHA-256. It includes two substantive license corrections (the Wellcome scan is CC BY 4.0; the Ralf Roletschek bottle photograph is FAL 1.3), source-specific public-domain evidence, and explicit unknown/unverified entries. Supply this addendum with any shared library/ZIP copy; the original manifests alone contain incomplete attribution. Image bytes and ZIP checksums are unchanged.
