# Ingredient data and reuse notice

Version 2.4.0, built December 31, 2026. The [snapshot](assets/ingredients.json) has 1,117 entries and 171 lookup shortcuts. Of the entries, 198 have review prompts and 919 have no screening level. This is a selection, not a complete ingredient inventory.

## What the sources establish

The 2025 EU glossary supplies 1,114 label names and their entry numbers.[19] A glossary listing is not authorization to use an ingredient.[15] The other three names come from the original Cosmetics Regulation: Benzene (II/47), Mercury and its compounds (II/221) and Dichloromethane (III/7).[15]

## Categories and functions

`inventory_functions` lists every historical function the 2006 inventory gives for that exact name, in source order.[14] It is empty when the name is not in that inventory, which is common for newer ingredients. A function describes a possible role, not the role in a specific product.

`category` is one simplified role for display. The builder chooses it in this order:

1. A project-curated category from `CURATED_CATEGORIES` in the builder (`category_source: "project"`). It covers UV filters cited in Annex VI, exfoliating acids, retinoids, ceramides and other barrier lipids, brightening agents, peptides, solvents, plant oils and butters, essential oils, botanical extracts, ferments and similar modern ingredients, plus legacy labels that misled, such as Panthenol (`antistatic`), Zinc Oxide (`bulking`) and Salicylic Acid (`preservative` only).
2. `fragrance` for entries selected for fragrance labeling review. This identifies a declared allergen, not its purpose in a specific product.[15][17]
3. Otherwise the most informative 2006 function by a fixed preference order, with generic technical roles such as `antistatic` last (`category_source` names the inventory row).
4. Otherwise `unclassified`.

Categories never establish safety, efficacy, concentration or the function in a particular formula.

## Related records

Some glossary names describe the same material. `related` links them in both directions. Each record keeps its own screening level; a level never transfers to the related name. Report both names when they matter for the same question.

| Records | Relation | Basis |
| :--- | :--- | :--- |
| Beeswax and Cera Alba | `alternate_name` | The 2006 inventory describes Cera Alba as beeswax.[14] |
| Cera Microcristallina and Microcrystalline Wax | `alternate_name` | The 2006 inventory describes Cera Microcristallina as microcrystalline hydrocarbon wax.[14] |
| Ceramide 1 and Ceramide EOP; Ceramide 3 and Ceramide NP; Ceramide 6 II and Ceramide AP | `alternate_name` | Former numbered names, matched by the 2006 chemical descriptions.[14] |
| Titanium Dioxide and CI 77891; Zinc Oxide and CI 77947 | `colorant_name` | The 2006 inventory gives the colour index number for each.[14] |

## Locate a source

`source_url` and `source_entry` locate the name. For a flagged record, `screening_reference` identifies the document and provision behind the prompt. For example, `32024R0996 III/376` means Regulation 2024/996, the change to Annex III, entry 376.[20] Use the exact dated text, not the latest consolidated document, to reproduce a reference. Check current local rules separately before making a consequential decision.

## Read a flag

The numbers are editorial priorities for checking a reference. They are **not** toxicity scores, legal classifications, diagnoses or estimates of personal risk. The source documents do not assign these numbers.

| Value | Entries | What to check |
| :--- | ---: | :--- |
| `null` | 919 | No screening decision. A recognized name is not evidence of safety. |
| 1 | 40 | Function and concentration, such as a preservative or UV filter |
| 2 | 34 | Product type, use conditions such as inhalation or spray limits, age, application site or an unspecified mixture |
| 3 | 107 | Fragrance labeling, a warning or a sensitization question |
| 4 | 17 | Exact identity, exceptions and current rules for an Annex II reference |

The report schema allows zero, but this snapshot assigns no zeroes. A candidate is not a match. For example, `Parfum` signals an unspecified composition, not a specific allergen or origin.[15] A listed substance may have multiple functions. A group reference may be broader than the input. The mixture entry for MCI and MI does not establish that both occur in a product.[27] When a name has several applicable entries, the builder cites the one with the higher level.

## Reference map

The original regulation supplies the starting annexes, including selected preservative, UV filter and fragrance entries.[15] It also supplies review prompts for inorganic sulfites (V/9), hexetidine (V/19), piroctone olamine (V/35), o-cymen-5-ol (V/38), chlorhexidine digluconate (V/42), iodopropynyl butylcarbamate (V/56), etidronic acid (III/53) and UV filters VI/7, 14, 16, 17, 21, 22, 24 and 26. The following amendments supply additional review prompts:

- Selected parabens: 358/2014 and 1004/2014.[25][24]
- Preservative mixture and methylisothiazolinone: 1003/2014 and 2017/1224.[27][22]
- Selected Annex II entries: 2019/831 and 2021/1902, including zinc pyrithione (II/1670).[28][26]
- Polyaminopropyl biguanide (V/28): 2019/831.[28]
- Water-soluble zinc salts (III/24) and sodium hydroxymethylglycinate (V/51): 2021/1902.[26]
- Salicylic acid (III/98), titanium dioxide as a UV filter (VI/27) and as colorant CI 77891 (IV/143): 2021/850. Both titanium dioxide entries refer to the powder-form inhalation conditions that the act adds to Annex III as No [321].[33]
- Zinc oxide as a UV filter (VI/30): 2016/621.[34]
- Tris-biphenyl triazine (VI/29) and alkyltrimethylammonium salts (III/265, III/266, V/44): 2014/866.[35]
- Methylene bis-benzotriazolyl tetramethylbutylphenol (VI/23): 2018/885.[36]
- Methoxypropylamino cyclohexenylidene ethoxyethylcyanoacetate (VI/32): 2020/1684.[37]
- Climbazole (V/32): 2019/698.[38]
- Selected UV filters and BHT: 2022/1176 and 2022/2195.[29][30]
- Additional fragrance declarations: 2023/1545.[17]
- Vitamin A forms, arbutins, kojic acid, triclocarban, triclosan and the 4-methylbenzylidene camphor prohibition (II/1730): 2024/996.[20]

The builder selects entries 67 to 92 except 79 and 83 in the original Annex III and all listed glossary names across entries 327 to 371 of the fragrance amendment (including grouped continuation rows).[15][17] It flags only names listed in an entry's ingredient-name column. Other members of a grouped entry, such as other water-soluble zinc salts, other sulfites or etidronate salts, stay unscreened. Spelling shortcuts, common names, candidate groups, display capitalization, simplified categories, related records, review prompts and priorities are project adaptations. Do not rely on a shortcut to resolve an uncertain label.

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

The [builder](scripts/build_snapshot.py) checks all four input digests before parsing each edition. The remaining amendments are references for the editorial mappings in `apply_flags`, not automatic downloads. Curated categories and related records are fixed tables in the builder, so they rebuild identically. When updating a mapping, inspect the cited row and its scope. If an edition or output differs, stop and review the change rather than bypassing a pin. Update the version, dates, notices, digest, examples and tests together.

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
[34] https://publications.europa.eu/resource/celex/32016R0621
[35] https://publications.europa.eu/resource/celex/32014R0866
[36] https://publications.europa.eu/resource/celex/32018R0885
[37] https://publications.europa.eu/resource/celex/32020R1684
[38] https://publications.europa.eu/resource/celex/32019R0698
