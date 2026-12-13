# Licence for data, codebook, results and documentation

Copyright (c) 2026 The authors (names withheld for peer review)

The data in `data/` and `validation/`, the codebook and prompt in `codebook/`, the generated results in `results/`, the atlas data in `docs/data/` and all documentation (Markdown files) are licensed under the **Creative Commons Attribution 4.0 International** licence (CC BY 4.0).

You are free to share and adapt the material for any purpose, including commercially, provided you give appropriate credit, provide a link to the licence and indicate if changes were made.

Full licence text: <https://creativecommons.org/licenses/by/4.0/legalcode>

Please cite as described in `CITATION.cff`.

## Third-party material

- `docs/assets/germany_states.geojson`: federal state boundaries, © GeoBasis-DE / BKG, Data licence Germany – attribution – version 2.0 (<https://www.govdata.de/dl-de/by-2-0>).
- `docs/assets/vendor/d3.min.js`: D3, ISC licence (`docs/assets/vendor/d3-LICENSE.txt`).
- Programme records (identifier, institution, programme name, degree, accreditation dates) are factual information taken from the public database of accredited study programmes of the German Accreditation Council (Stiftung Akkreditierungsrat, ELIAS). Only a selection of fields for 501 of 25,979 records is included. The CC BY 4.0 licence above covers the selection, coding and derived variables, not these source facts.
- Institution coordinates are approximate city locations used only for mapping.

## What is not included

The repository does not contain, and the licence above does not cover, any text of the module handbooks:

- no handbook files (PDF or HTML) and no full texts;
- no learning-outcome sentences or other passages; outcomes are represented only by identifiers and codes;
- module titles longer than 120 characters, which in some handbooks contain descriptive text rather than a title, are withheld (`name_withheld = True`).

Handbooks are referenced by their public URL, retrieval date and SHA-256 hash, so that each coded sentence can be traced back to the source document without redistributing it. The rights in the handbooks remain with the issuing institutions.

The codebook quotes a few short fragments of learning outcomes as coding examples.
