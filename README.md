# Editorial English — public learning data

Independent vocabulary-learning data for CSS/PMS aspirants. Not affiliated with Dawn or any publisher. Newspaper articles and passages are not reproduced.

## Current catalog (30 December 2026)
- 30,000 unique English headwords; all previous 5,000 entries preserved, 25,000 newly added.
- 189 independently written editorial-learning entries with Urdu meanings; 44 link to newspaper pages where the term or its inflected form appeared.
- General vocabulary definitions and sense-specific synonyms come from WordNet 3.0, used under its license. All entries have definitions and synonyms. Direct antonyms are recorded when available (2,373 entries); missing direct antonyms and Urdu translations are not invented.
- The expansion contains 6,416 WordNet usage examples/phrases, 13,857 Tatoeba sentence matches (5,911 with definition/synonym token overlap, 7,946 keyword matches), and 4,727 explicitly labeled definition-based usage notes (not attested examples). Sentence-to-sense matches have not been manually reviewed. These are not 30,000 words verified against Dawn.

## Live schema 2
Manifest: https://raw.githubusercontent.com/learnwithnisar-commits/editorial-english-data/main/catalog.json
The manifest lists 30 numbered JSON shards, count, version, source credits and SHA-256 hashes. The app reads online and verifies count/uniqueness. Version 1.1 supports up to 100,000 headwords and 120 shards, allowing continued daily updates. Existing version 1.0 is limited to 30,000 words.

To add verified original editorial-learning entries, run tools/prepare_update.py against a pinned current catalog, then publish the changed shards and manifest in one atomic Git commit. The script normalizes duplicate keys and computes hashes. Never overwrite old entries or make up examples/antonyms. The expansion generator tools/expand_catalog.py uses original WordNet 3.0 files and Tatoeba exports; input data are licensed independently. The app does not host user accounts or payments.

## Source licenses
- WordNet 3.0 Copyright 2006 Princeton University. See LICENSE-WORDNET.txt. George A. Miller (1995), WordNet: A Lexical Database for English, Communications of the ACM 38(11), 39–41. https://wordnet.princeton.edu/license-and-commercial-use
- Tatoeba example sentences: CC0 1.0 or CC BY 2.0 France. See LICENSE-TATOEBA.md; author, source sentence URL and license are attached to credited examples.
- Original editorial entries use independently written definitions, translations and examples.

Standard public hosting limits and policies apply.