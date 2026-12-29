"""Rebuild the public snapshot from cited inputs, never from an older database.

Usage: python3 -I -B scripts/build_snapshot.py DIRECTORY > candidate.json
See DATA.md for the required English XHTML editions. No network access.
"""

import hashlib
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


DIGESTS = {
    '32025D1175': '11000119ab7aec1be8e94ead69e4e37516130ea27fda3f1b5ac500f34ffe6546',
    '32006D0257': 'acd1f773311afa7eb5191d26f58bf65ffbeffe30eb1a0ba3dd5bd3162211f4dd',
    '32009R1223': '858298b0649bd04c96565e92c5db593d8c88ed9b67f96f91189c2b194a1efec8',
    '32023R1545': '26f767f196826cd364d8096717a016354548c26a5fd5813b493d0ae0ce4dd6ba',
}
EU = 'https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:'
COSMETICS = '32009R1223'
# Display spellings for a selected subset. Every name must match the numbered glossary.
NAMES = '''
1,2-Hexanediol|3-O-Ethyl Ascorbic Acid|4-t-Butylcyclohexanol|Acrylates/C10-30 Alkyl Acrylate Crosspolymer
Alcohol Denat.|Allantoin|Amodimethicone|Aqua|Argania Spinosa Kernel Oil|Arginine|Ascorbic Acid
Ascorbyl Glucoside|Ascorbyl Palmitate|Azelaic Acid|Beeswax|Behentrimonium Chloride|Behenyl Alcohol
Benzethonium Chloride|Benzoic Acid|Bis-Ethylhexyloxyphenol Methoxyphenyl Triazine|Bisabolol|Butane
Butyl Methoxydibenzoylmethane|Butylene Glycol|Butylparaben|Butyrospermum Parkii Butter
C12-15 Alkyl Benzoate|Caprylic/Capric Triglyceride|Caprylyl Glycol|Carbomer|Ceramide AP|Ceramide EOP
Ceramide NP|Ceresin|Cetearyl Alcohol|Cetearyl Glucoside|Cetrimonium Bromide|Cetrimonium Chloride
Cetyl Alcohol|Chlorhexidine Digluconate|Chlorphenesin|Cholesterol|Citric Acid|Cocamide DEA|Cocamide MEA
Cocamidopropyl Betaine|Coco-Glucoside|Cocos Nucifera Oil|Cyclopentasiloxane|Decyl Glucoside
Dehydroacetic Acid|Diethylamino Hydroxybenzoyl Hexyl Benzoate|Dimethicone|Dimethiconol|Disiloxane
Disodium EDTA|Disodium Lauryl Sulfosuccinate|DMDM Hydantoin|Elaeis Guineensis Oil
Ethylhexyl Methoxycinnamate|Ethylhexyl Salicylate|Ethylhexyl Triazone|Ethylhexylglycerin|Ethylparaben
Glycerin|Glyceryl Stearate|Glycine|Glycine Soja Extract|Glycine Soja Germ Extract|Glycine Soja Oil
Glycol Distearate|Glycol Palmitate|Glycolic Acid|Glycyrrhetinic Acid|Helianthus Annuus Seed Oil
Hexylresorcinol|Hydrogenated Castor Oil|Hydrogenated Lecithin|Isobutane|Isohexadecane|Isopropyl Myristate
Jojoba Esters|Lactic Acid|Laminaria Ochroleuca Extract|Lanolin|Lauryl Glucoside|Limnanthes Alba Seed Oil
Maltodextrin|Mannitol|Methylchloroisothiazolinone|Methylisothiazolinone|Methylparaben|Niacinamide
Octocrylene|Olus Oil|Oryza Sativa Starch|Palmitic Acid|Panthenol|Paraffinum Liquidum|Parfum
PEG-100 Stearate|PEG-7 Glyceryl Cocoate|Pentylene Glycol|Persea Gratissima Oil|Petrolatum|Phenoxyethanol
Phenylbenzimidazole Sulfonic Acid|Phenylethyl Resorcinol|Phytosphingosine|Polysorbate 20|Polysorbate 60
Potassium Sorbate|Propane|Propanediol|Propylene Glycol|Propylparaben|Retinol|Rhamnose|Salicylic Acid
Sodium Benzoate|Sodium Chloride|Sodium Coco-Sulfate|Sodium Cocoamphoacetate|Sodium Cocoyl Isethionate
Sodium Dehydroacetate|Sodium Hyaluronate|Sodium Hydroxide|Sodium Laureth Sulfate|Sodium Lauryl Sulfate
Sodium Metabisulfite|Sodium PCA|Sorbic Acid|Sorbitan Isostearate|Sorbitol|Squalane
Stearamidopropyl Dimethylamine|Stearic Acid|Stearyl Alcohol|Titanium Dioxide|Tocopherol|Tocopheryl Acetate
Triethanolamine|Trisodium Ethylenediamine Disuccinate|Triticum Vulgare Starch|Undecylenoyl Phenylalanine
Urea|Vitis Vinifera Seed Oil|Xanthan Gum|Xylitol|Zinc Oxide
Isobutylparaben|Isopropylparaben|Benzylparaben|Phenylparaben|Formaldehyde|Quaternium-15|Butylphenyl Methylpropional
Imidazolidinyl Urea|Diazolidinyl Urea|Sodium Hydroxymethylglycinate|Triclosan|Triclocarban
Ammonium Lauryl Sulfate|Ammonium Laureth Sulfate|Dibutyl Phthalate|Diethyl Phthalate
Diethylhexyl Phthalate|Benzophenone-3|Homosalate|Retinyl Palmitate|Retinyl Acetate
Hydroquinone|Lead Acetate|Coal Tar|Toluene|Paraffin|Talc|Silica|Aluminum Chlorohydrate
BHA|BHT|Diethanolamine|Ethanolamine|Benzalkonium Chloride|Glycol|Cyclotetrasiloxane
Cyclohexasiloxane|Acrylates Copolymer|Styrene/Acrylates Copolymer|EDTA|Tetrasodium EDTA
Calcium Disodium EDTA|Ammonia|Resorcinol|p-Phenylenediamine|Hydrogen Peroxide|Benzoyl Peroxide
CI 77491|CI 77492|CI 77499|Mica|CI 75470|CI 77891|PEG-8|PEG-40|PEG-100|PEG-40 Hydrogenated Castor Oil
Coco-Betaine|Alpha-Arbutin|Arbutin|Kojic Acid|Potassium Hydroxide|Alcohol|Zinc PCA|Hyaluronic Acid
Sodium Ascorbyl Phosphate|Sodium Lactate|Sodium Citrate|Madecassoside|Centella Asiatica Extract
Betaine|Squalene|Hydroxyethylcellulose|Polyacrylamide|Gluconolactone|Tranexamic Acid|Bakuchiol
Retinal|Ceramide NS|Aloe Barbadensis Leaf Juice|Caffeine|Ceteareth-20|Cetyl Palmitate|Cetyl Ethylhexanoate
Polysorbate 80|Phenyl Trimethicone|Isododecane|Methylpropanediol|Hydrolyzed Hyaluronic Acid
Camellia Sinensis Leaf Extract|Zinc Gluconate|Disodium Phosphate|Sodium Phosphate|Hydroxyacetophenone
Hydrogenated Polyisobutene|Magnesium Sulfate|Cera Alba|Cera Microcristallina
'''
# Additional label spellings and query shortcuts. Lists are candidates, never synonyms.
SHORTCUTS = {
    'fragrance': 'parfum', 'mi': 'methylisothiazolinone', 'mci': 'methylchloroisothiazolinone',
    'sls': 'sodium_lauryl_sulfate', 'sles': 'sodium_laureth_sulfate', 'sci': 'sodium_cocoyl_isethionate',
    'shea_butter': 'butyrospermum_parkii_butter', 'coconut_oil': 'cocos_nucifera_oil',
    'grapeseed_oil': 'vitis_vinifera_seed_oil', 'argan_oil': 'argania_spinosa_kernel_oil',
    'sunflower_seed_oil': 'helianthus_annuus_seed_oil', 'soybean_oil': 'glycine_soja_oil',
    'avocado_oil': 'persea_gratissima_oil',
    'parfum_fragrance': 'parfum', 'aroma': 'parfum', 'perfume': 'parfum',
    'natural_fragrance': 'parfum', 'fragrance_blend': 'parfum',
    'oxybenzone': 'benzophenone_3', 'octinoxate': 'ethylhexyl_methoxycinnamate',
    'octisalate': 'ethylhexyl_salicylate', 'ensulizole': 'phenylbenzimidazole_sulfonic_acid',
    'bemotrizinol': 'bis_ethylhexyloxyphenol_methoxyphenyl_triazine',
    'sodium_dodecyl_sulphate': 'sodium_lauryl_sulfate', 'sodium_dodecyl_sulfate': 'sodium_lauryl_sulfate',
    'sodium_lauryl_sulphate': 'sodium_lauryl_sulfate', 'sodium_laureth_sulphate': 'sodium_laureth_sulfate',

    'methylene_chloride': 'dichloromethane', 'ethylene_glycol': 'glycol',
    'butylated_hydroxyanisole': 'bha', 'butylated_hydroxytoluene': 'bht',
    'monoethanolamine': 'ethanolamine', 'pdms': 'dimethicone', 'lilial': 'butylphenyl_methylpropional',
    '1_3_benzenediol': 'resorcinol', 'benzene_1_4_diol': 'hydroquinone',
    'carmine': 'ci_75470', 'tio2': 'titanium_dioxide', 'zno': 'zinc_oxide',
    'bp': 'benzophenone_3', 'tea': 'triethanolamine', 'dea': 'diethanolamine',
    'mea': 'ethanolamine', 'd4': 'cyclotetrasiloxane', 'd5': 'cyclopentasiloxane',
    'd6': 'cyclohexasiloxane', 'mit': 'methylisothiazolinone', 'cmit': 'methylchloroisothiazolinone',
    'pg': 'propylene_glycol', 'bg': 'butylene_glycol', 'ppd': 'p_phenylenediamine',
    'dep': 'diethyl_phthalate', 'dbp': 'dibutyl_phthalate', 'bac': 'benzalkonium_chloride',
    'bkc': 'benzalkonium_chloride', 'omc': 'ethylhexyl_methoxycinnamate', 'eph': 'phenoxyethanol',
    'aha': ['glycolic_acid', 'lactic_acid'], 'iron_oxides': ['ci_77491', 'ci_77492', 'ci_77499'],
    'sulfates': ['sodium_lauryl_sulfate', 'sodium_laureth_sulfate', 'ammonium_lauryl_sulfate',
                 'ammonium_laureth_sulfate', 'sodium_coco_sulfate'],
    'phthalates': ['dibutyl_phthalate', 'diethyl_phthalate', 'diethylhexyl_phthalate'],
    'peg': ['peg_8', 'peg_40', 'peg_100'],
    'paraben': ['methylparaben', 'ethylparaben', 'propylparaben', 'butylparaben',
                'isopropylparaben', 'isobutylparaben', 'benzylparaben', 'phenylparaben'],
}


def rows(directory, identifier):
    source = (directory / (identifier + '.xhtml')).read_bytes()
    if hashlib.sha256(source).hexdigest() != DIGESTS[identifier]:
        raise ValueError(f'Unexpected edition: {identifier}')
    for row in ET.fromstring(source).findall('.//{*}tr'):
        yield [' '.join(''.join(cell.itertext()).split()) for cell in row.findall('{*}td')]


def key(name):
    return re.sub('[^a-z0-9]+', '_', name.lower()).strip('_')


def record(name, category, source, locator):
    return {'inci_name': name, 'category': category, 'source_url': EU + source,
            'source_entry': locator, 'license': 'EU legal documents (see DATA.md)',
            'screening_level': None, 'concerns': []}


def ingredients(directory):
    glossary = {r[1]: int(r[0]) for r in rows(directory, '32025D1175')
                if len(r) == 2 and r[0].isdigit()}
    inventory = {r[0]: r for r in rows(directory, '32006D0257') if len(r) == 8}
    records = {}
    aliases = dict(SHORTCUTS)
    # Do not import the full synonym column: some historical entries conflict.
    for name in ('AQUA', 'GLYCERIN', 'NIACINAMIDE', 'DIMETHICONE', 'DISODIUM EDTA',
                 'GLYCYRRHETINIC ACID', 'PARAFFINUM LIQUIDUM', 'OCTOCRYLENE',
                 'TRIETHANOLAMINE', 'BUTYL METHOXYDIBENZOYLMETHANE'):
        aliases[key(inventory[name][1])] = key(name)

    def add(name, category=None):
        index = glossary[name.upper()]
        if key(name) in records:
            if records[key(name)]['source_entry'] != index:
                raise ValueError(f'Conflicting names: {name}')
            return
        row = inventory.get(name.upper())
        roles = [key(f) for f in row[-1].split('/')] if row else []
        preferred = ('uv_filter', 'preservative', 'surfactant', 'humectant', 'emollient', 'antioxidant')
        function = next((role for role in preferred if role in roles), roles[0] if roles else '')
        entry = record(name, category or function or 'unclassified', '32025D1175', index)
        if not category and function:
            entry['category_source'] = '32006D0257: ' + name.upper()
        records[key(name)] = entry

    for name in NAMES.strip().replace('\n', '|').split('|'):
        add(name)
    for name, section in [('Benzene', 'II/47'), ('Mercury and its compounds', 'II/221'),
                          ('Dichloromethane', 'III/7')]:
        records[key(name)] = record(name, 'unclassified', COSMETICS, section)
    aliases['mercury_compounds'] = 'mercury_and_its_compounds'
    aliases['mercury'] = 'mercury_and_its_compounds'
    for stem in ('methyl', 'ethyl', 'butyl', 'propyl'):
        aliases[stem + '_paraben'] = stem + 'paraben'
        aliases[stem + '_4_hydroxybenzoate'] = stem + 'paraben'
    for alias in ('mci_mi', 'kathon_cg', 'methylchloroisothiazolinone_methylisothiazolinone',
                  'methylisothiazolinone_methylchloroisothiazolinone'):
        aliases[alias] = ['methylchloroisothiazolinone', 'methylisothiazolinone']
    aliases['parabens'] = aliases['paraben']
    # The original act lists the older names; the amendment lists additional ones.
    legacy = {}
    for row in rows(directory, COSMETICS):
        if len(row) >= 8 and row[0].isdigit() and 67 <= int(row[0]) <= 92:
            legacy.setdefault(int(row[0]), row[2])
    for number, name in legacy.items():
        if number in (79, 83):  # Withdrawn; 83 is handled under the later act below.
            continue
        add(name.title(), 'fragrance')
        annotate(records, key(name), 3, COSMETICS, f'III/{number}', 'fragrance allergen')
    for row in rows(directory, '32023R1545'):
        number = row[0].lstrip('‘') if row else ''
        if len(row) >= 7 and number.isdigit() and 327 <= int(number) <= 371:
            name = row[2].split(';')[0]
            add(name, 'fragrance')
            annotate(records, key(name), 3, '32023R1545', f'III/{number}', 'fragrance allergen')
    return records, aliases


def annotate(records, name, level, source, locator, reason):
    entry = records[name]
    if entry['screening_level'] is not None:
        raise ValueError(f'Duplicate flag: {name}')
    entry['screening_level'] = level
    entry['screening_reference'] = f'{source} {locator}'
    if reason not in entry['concerns']:
        entry['concerns'].append(reason)


def apply_flags(records):
    # Editorial review priorities, not toxicity scores. Every row points to one dated text.
    def mark(level, source, annex, entries, reason):
        for name, number in entries.items():
            annotate(records, name, level, source, f'{annex}/{number}', reason)

    use = 'Check the intended use and concentration for this function.'
    mark(1, COSMETICS, 'V', {
        'sodium_benzoate': 1, 'benzoic_acid': 1, 'potassium_sorbate': 4, 'sorbic_acid': 4,
        'dehydroacetic_acid': 13, 'sodium_dehydroacetate': 13, 'imidazolidinyl_urea': 27,
        'phenoxyethanol': 29, 'dmdm_hydantoin': 33, 'diazolidinyl_urea': 46, 'chlorphenesin': 50,
        'benzethonium_chloride': 53, 'benzalkonium_chloride': 54,
    }, use)
    mark(1, COSMETICS, 'VI', {
        'phenylbenzimidazole_sulfonic_acid': 6, 'butyl_methoxydibenzoylmethane': 8,
        'ethylhexyl_methoxycinnamate': 12, 'ethylhexyl_triazone': 15, 'ethylhexyl_salicylate': 20,
        'bis_ethylhexyloxyphenol_methoxyphenyl_triazine': 25, 'diethylamino_hydroxybenzoyl_hexyl_benzoate': 28,
    }, use)
    mark(1, '32014R1004', 'V', {'methylparaben': 12, 'ethylparaben': 12}, use)
    mark(2, '32014R1004', 'V', {'butylparaben': '12a', 'propylparaben': '12a'},
         'Check age, application site and leave-on use for young children.')
    mark(2, '32024R0996', 'III', {'kojic_acid': 375, 'alpha_arbutin': 377, 'arbutin': 378},
         'Check product type and concentration for skin-lightening use.')
    mark(2, '32024R0996', 'V', {'triclocarban': 23, 'triclosan': 25},
         'Check product type, including age guidance for toothpaste.')
    mark(2, '32022R1176', 'VI', {'benzophenone_3': 4, 'octocrylene': 10},
         'Check UV filter concentration and spray format.')
    mark(2, '32022R2195', 'VI', {'homosalate': 3}, 'Check application site and product format.')
    mark(2, '32022R2195', 'III', {'bht': 325}, 'Check product type and concentration.')
    mark(2, '32021R0850', 'III', {'salicylic_acid': 98}, 'Check use, product type and age guidance.')
    mark(2, COSMETICS, 'III', {'ammonia': 4, 'hydrogen_peroxide': 12, 'hydroquinone': 14,
         'sodium_hydroxide': '15a', 'potassium_hydroxide': '15a', 'resorcinol': 22,
         'talc': 59, 'benzoyl_peroxide': 94}, 'Check product-specific conditions and pack warnings.')
    mark(2, COSMETICS, 'Article 19(1)', {'parfum': 'g'}, 'The composition of this mixture is not specified.')
    mark(3, '32024R0996', 'III', {'retinol': 376, 'retinyl_acetate': 376, 'retinyl_palmitate': 376},
         'Check the vitamin A warning and other sources of exposure.')
    mark(3, COSMETICS, 'III', {'p_phenylenediamine': 8}, 'Check the hair dye allergy warning.')
    mark(3, '32017R1224', 'V', {'methylisothiazolinone': 57}, 'Check rinse-off use and sensitization history.')
    mark(3, '32014R1003', 'V', {'methylchloroisothiazolinone': 39},
         'Check for the MCI/MI mixture; the citation concerns that combination.')
    special = 'Verify exact identity, exceptions and current local rules before interpreting this match.'
    mark(4, COSMETICS, 'II', {'benzene': 47, 'mercury_and_its_compounds': 221, 'lead_acetate': 289,
         'coal_tar': 420, 'dibutyl_phthalate': 675, 'diethylhexyl_phthalate': 677}, special)
    mark(4, '32014R0358', 'II', {'isopropylparaben': 1374, 'isobutylparaben': 1375,
         'phenylparaben': 1376, 'benzylparaben': 1377}, special)
    mark(4, '32019R0831', 'II', {'quaternium_15': 1386, 'cyclotetrasiloxane': 1388,
         'dichloromethane': 1389, 'formaldehyde': 1577}, special)
    mark(4, '32021R1902', 'II', {'butylphenyl_methylpropional': 1666}, special)


def build(directory):
    records, aliases = ingredients(directory)
    apply_flags(records)
    return {'version': '2.1.0', 'last_updated': '2026-12-29', 'total_ingredients': len(records),
            'ingredients': dict(sorted(records.items())), 'synonyms': dict(sorted(aliases.items())),
            'provenance': 'DATA.md'}


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit('Provide the directory of verified XHTML editions listed in DATA.md.')
    print(json.dumps(build(Path(sys.argv[1])), indent=2))
