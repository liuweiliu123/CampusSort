# CampusSort experiment data

Training combines a filtered pinned TrashNet source and training-only curated pictures. Independently collected ordinary-web pictures are grouped before splitting into validation and test. No web picture is described as a campus photograph.

Source pages, attribution, licences, original collection dates and split membership are recorded in collection.csv. Exclusions and known product-family overlaps are recorded separately. Grouping uses conservative source-author and product-family clusters, not a verified count of physical items. Undetected similarities and the absence of real campus photographs limit the conclusions.

All configuration choices use validation macro-F1. Test images and membership are fixed before training and are scored once after model selection. The B/C comparison changes both extra training data and optimizer-step count at the same epoch count.
