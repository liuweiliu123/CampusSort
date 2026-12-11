# Curated image libraries

These are the two original reviewed collection snapshots supplied for the PR, with their matching ZIP downloads. Images, numbering, source/permission records and audit files are preserved. OS `.DS_Store` files are omitted from the folders. Every image hash and every archive member was checked against its copied folder.

| Library | Paper | Cardboard | Plastic | Metal | Glass | Total |
|---|---:|---:|---:|---:|---:|---:|
| [Candidate library](CampusSort_candidate_library/) · [ZIP](CampusSort_candidate_library.zip) | 86 | 62 | 150 | 150 | 150 | 598 |
| [Original final-test collection](CampusSort_final_test_selected/) · [ZIP](CampusSort_final_test_selected.zip) | 84 | 50 | 60 | 63 | 76 | 333 |

The candidate library already contains all 333 images in the original final-test collection. **Do not train on the entire candidate library:** it includes validation/test images.

The name `CampusSort_final_test_selected` and statements in its original Chinese README describe the collection before training. Three later material-quality exclusions left 330 usable independent web images, which were grouped into 66 validation and 264 test images. The candidate library contributes 265 other images to training only. The [completed experiment](../experiments/web_evaluation/README.md) is the authoritative record of the actual evaluated split and results.

[experiment_membership.csv](experiment_membership.csv) maps every image in both libraries to its actual `train`, `val`, `test` or `excluded` role by SHA-256. The retained image numbers differ between the two exports; use hashes and source IDs to join them. [verification.json](verification.json) records counts and original ZIP checksums.

Each folder includes an offline `浏览图片.html` gallery, `manifest.csv`, `counts.csv`, its original Chinese collection notes and audit records. Original local source paths are historical provenance; use the repository-relative image paths when opening or processing the copied images. Source URLs, creators and license fields are preserved rather than inferred.
