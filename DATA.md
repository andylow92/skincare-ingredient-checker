# Ingredient data and reuse notice

Version 2.2.0, built December 31, 2026. The [snapshot](assets/ingredients.json) has 1,111 entries and 171 lookup shortcuts. Of the entries, 165 have review prompts and 946 have no screening level. This is a selection, not a complete ingredient inventory.

## What the sources establish

The 2025 EU glossary supplies 1,108 label names and their entry numbers.[19] A glossary listing is not authorization to use an ingredient.[15] The other three names come from the original Cosmetics Regulation: Benzene (II/47), Mercury and its compounds (II/221) and Dichloromethane (III/7).[15]

The 2006 inventory supplies historical functions and selected alternate names.[14] The builder selects one category per record. It prefers UV filter, preservative, surfactant, humectant, emollient and antioxidant in that order, then the first listed function. A missing function gives `unclassified`. The separate `fragrance` category identifies entries selected for fragrance labeling review, not their purpose in a specific product.[15][17]

`source_url` and `source_entry` locate the name. For a flagged record, `screening_reference` identifies the document and provision behind the prompt. For example, `32024R0996 III/376` means Regulation 2024/996, the change to Annex III, entry 376.[20] Use the exact dated text, not the latest consolidated document, to reproduce a reference. Check current local rules separately before making a consequential decision.

## Read a flag

The numbers are editorial priorities for checking a reference. They are **not** toxicity scores, legal classifications, diagnoses or estimates of personal risk. The source documents do not assign these numbers.

| Value | Entries | What to check |
| :--- | ---: | :--- |
| `null` | 946 | No screening decision. A recognized name is not evidence of safety. |
| 1 | 22 | Function and concentration, such as a preservative or UV filter |
| 2 | 21 | Product type, use conditions, age, application site or an unspecified mixture |
| 3 | 107 | Fragrance labeling, a warning or a sensitization question |
| 4 | 15 | Exact identity, exceptions and current rules for an Annex II reference |

The report schema allows zero, but this snapshot assigns no zeroes. A candidate is not a match. For example, `Parfum` signals an unspecified composition, not a specific allergen or origin.[15] A listed substance may have multiple functions. A group reference may be broader than the input. The mixture entry for MCI and MI does not establish that both occur in a product.[27]

## Reference map

The original regulation supplies the starting annexes, including selected preservative, UV filter and fragrance entries.[15] The following amendments supply additional review prompts:

- Selected parabens: 358/2014 and 1004/2014.[25][24]
- Preservative mixture and methylisothiazolinone: 1003/2014 and 2017/1224.[27][22]
- Selected Annex II entries: 2019/831 and 2021/1902.[28][26]
- Salicylic acid: 2021/850.[33]
- Selected UV filters and BHT: 2022/1176 and 2022/2195.[29][30]
- Additional fragrance declarations: 2023/1545.[17]
- Vitamin A forms, arbutins, kojic acid, triclocarban and triclosan: 2024/996.[20]

The builder selects entries 67 to 92 except 79 and 83 in the original Annex III and all listed glossary names across entries 327 to 371 of the fragrance amendment (including grouped continuation rows).[15][17] Spelling shortcuts, common names, candidate groups, display capitalization, simplified categories, review prompts and priorities are project adaptations. Do not rely on a shortcut to resolve an uncertain label.

## Reuse and attribution

Source documents © European Union, via the Publications Office of the European Union. This project adapts selected data from the original legal acts below. Keep this notice with the data, credit the sources and identify changes. Respect third-party rights and any special conditions. Do not misrepresent the source text or imply European Commission endorsement or responsibility for the adaptation.[18]

The [software license](LICENSE) does not relicense these legal documents or grant rights to third-party names or marks. See the [EUR-Lex legal notice](https://eur-lex.europa.eu/content/legal-notice/legal-notice.html?locale=en) and Decision 2011/833/EU, particularly Articles 2, 4 and 6.[18]

## Rebuild the snapshot

The checker does not download anything. To reproduce the data, obtain the English XHTML editions of the four documents below from the Publications Office. Request `Accept: application/xhtml+xml` and `Accept-Language: eng`. Follow the returned Publications Office location over HTTPS. Save the original response bytes as `<CELEX>.xhtml`, not the browser’s rendered HTML.

| CELEX identifier | Use |
| :--- | :--- |
| `32025D1175` | Glossary and entry numbers [19] |
| `32006D0257` | Historical roles and alternate names [14] |
| `32009R1223` | Original annexes [15] |
| `32023R1545` | Additional fragrance entries [17] |

Put those files in `editions/` alongside `scripts/` and run the following from the release root:

```sh
python3 -I -S -B scripts/build_snapshot.py editions > candidate.json
cmp candidate.json assets/ingredients.json
```

The [builder](scripts/build_snapshot.py) checks all four input digests before parsing each edition. The remaining amendments are references for the editorial mappings in `apply_flags`, not automatic downloads. When updating a mapping, inspect the cited row and its scope. If an edition or output differs, stop and review the change rather than bypassing a pin. Update the version, dates, notices, digest, examples and tests together.

## Sources

[14] https://publications.europa.eu/resource/celex/32006D0257
[15] https://publications.europa.eu/resource/celex/32009R1223
[17] https://publications.europa.eu/resource/celex/32023R1545
[18] https://publications.europa.eu/resource/celex/32011D0833
[19] https://publications.europa.eu/resource/celex/32025D1175
[20] https://publications.europa.eu/resource/celex/32024R0996
[22] https://publications.europa.eu/resource/celex/32017R1224
[24] https://publications.europa.eu/resource/celex/32014R1004
[25] https://publications.europa.eu/resource/celex/32014R0358
[26] https://publications.europa.eu/resource/celex/32021R1902
[27] https://publications.europa.eu/resource/celex/32014R1003
[28] https://publications.europa.eu/resource/celex/32019R0831
[29] https://publications.europa.eu/resource/celex/32022R1176
[30] https://publications.europa.eu/resource/celex/32022R2195
[33] https://publications.europa.eu/resource/celex/32021R0850
