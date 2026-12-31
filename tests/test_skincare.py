import hashlib
import json
import re
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts' / 'skincare.py'
ASSET = ROOT / 'assets' / 'ingredients.json'
MATCH_FIELDS = {
    'key', 'original_names', 'inci_name', 'category', 'inventory_functions', 'screening_level',
    'screening_reference', 'source_url', 'source_entry', 'related', 'unverified_snapshot',
}


def encoded(value):
    return value if isinstance(value, bytes) else json.dumps(value).encode('utf-8')


def request(identifier, method, **params):
    return {'jsonrpc': '2.0', 'id': identifier, 'method': method, 'params': params}


def call(identifier, name, arguments):
    return request(identifier, 'tools/call', name=name, arguments=arguments)


def fit_request(**changes):
    return {'ingredients': ['Squalane', 'Tocopherol'], 'label_complete': True,
            'evidence': 'supported', 'use_fit': 'match', 'formula_fit': 'match',
            'fragrance_preference': 'prefer_unlisted', **changes}


def comparison_products(label):
    return [
        {'name': 'Partial', 'ingredients': label, 'label_complete': True, 'evidence': 'supported',
         'use_fit': 'match', 'formula_fit': 'match'},
        {'name': 'Plain', 'ingredients': ['Squalane', 'Tocopherol'], 'label_complete': True,
         'evidence': 'supported', 'use_fit': 'match', 'formula_fit': 'match'},
    ]


def label_spellings(alias):
    comma = re.sub(r'(?<=\d)_(?=\d)', ',', alias)
    return {alias.replace('_', ' '), alias.replace('_', '-'),
            comma.replace('_', ' '), comma.replace('_', '-')}


class SkincareTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.work = Path(temporary.name)

    def invoke(self, data, *args, script=SCRIPT):
        process = subprocess.run(
            [sys.executable, '-I', '-B', str(script), *args],
            input=data, capture_output=True, cwd=self.work, timeout=10, check=False,
        )
        self.assertEqual(process.stderr, b'')
        self.assertTrue(process.stdout.endswith(b'\n'))
        return process.returncode, [json.loads(line) for line in process.stdout.splitlines()]

    def cli(self, value, *args, bad=False, script=SCRIPT):
        status, lines = self.invoke(encoded(value), *args, script=script)
        self.assertEqual(status == 0, not bad)
        self.assertEqual(len(lines), 1)
        result = lines[0]
        if bad:
            self.assertEqual(set(result), {'error'})
            self.assertIsInstance(result['error'], str)
            self.assertNotIn(str(script.parent), result['error'])
        return result

    def mcp(self, *messages, script=SCRIPT):
        data = b''.join(encoded(message) + b'\n' for message in messages)
        status, replies = self.invoke(data, 'mcp', script=script)
        self.assertEqual(status, 0)
        for reply in replies:
            self.assertEqual(reply['jsonrpc'], '2.0')
        return replies

    def assert_coverage(self, result, status, *, matched=0, unknown=0, ambiguous=0,
                        unique=0):
        self.assertEqual(result['coverage'], {
            'status': status, 'matched_inputs': matched, 'unknown_inputs': unknown,
            'ambiguous_inputs': ambiguous, 'unique_matches': unique,
        })
        self.assertEqual(result['distinct_inputs'], matched + unknown + ambiguous)
        self.assertEqual(set(result), {
            'schema_version', 'database', 'distinct_inputs', 'coverage', 'screening',
            'matches', 'ambiguous', 'unknown', 'limitations',
        })
        self.assertEqual(result['schema_version'], '2.2.0')
        self.assertEqual(len(result['matches']), unique)
        self.assertEqual(len(result['unknown']), unknown)
        self.assertEqual(len(result['ambiguous']), ambiguous)
        self.assertEqual(set(result['screening']), {
            'highest_level', 'unresolved_max_level', 'unscreened_matches',
            'driver_keys', 'level_counts',
        })
        for match in result['matches']:
            self.assertEqual(set(match), MATCH_FIELDS)
            self.assertTrue(match['category'])
            self.assertIsInstance(match['inventory_functions'], list)
            self.assertTrue(all(isinstance(item, str) and item for item in match['inventory_functions']))
            for link in match['related']:
                self.assertEqual(set(link), {'key', 'inci_name', 'relation', 'screening_level'})
                self.assertIn(link['relation'], ('alternate_name', 'colorant_name'))
                self.assertNotEqual(link['key'], match['key'])
            self.assertTrue(match['screening_level'] is None
                            or isinstance(match['screening_level'], int))
            self.assertIsInstance(match['source_url'], str)
            self.assertTrue(match['source_url'].startswith('https://'))
            self.assertIsInstance(match['source_entry'], (int, str))
            if match['screening_level'] is not None:
                self.assertTrue(0 <= match['screening_level'] <= 4)
                self.assertIsInstance(match['screening_reference'], str)
                self.assertTrue(match['screening_reference'])
            else:
                self.assertIsNone(match['screening_reference'])
        self.assertEqual(
            sum(result['screening']['level_counts']) + result['screening']['unscreened_matches'],
            unique,
        )
        unscreened = sum(1 for match in result['matches'] if match['screening_level'] is None)
        self.assertEqual(result['screening']['unscreened_matches'], unscreened)
        candidate_levels = []
        for entry in result['ambiguous']:
            self.assertEqual(set(entry), {'name', 'code', 'reason', 'candidates'})
            self.assertTrue(entry['reason'])
            self.assertTrue(entry['candidates'])
            keys = [candidate['key'] for candidate in entry['candidates']]
            self.assertEqual(keys, sorted(keys))
            self.assertEqual(len(keys), len(set(keys)))
            for candidate in entry['candidates']:
                self.assertEqual(set(candidate), {'key', 'screening_level'})
                self.assertTrue(candidate['screening_level'] is None
                                or isinstance(candidate['screening_level'], int))
                if candidate['screening_level'] is not None:
                    self.assertTrue(0 <= candidate['screening_level'] <= 4)
                    candidate_levels.append(candidate['screening_level'])
        self.assertEqual(result['screening']['unresolved_max_level'],
                         max(candidate_levels, default=None))

    def test_screening_levels_and_drivers(self):
        samples = ['Phenoxyethanol', 'Butylparaben', 'Retinol', 'Formaldehyde']
        for level, name in enumerate(samples, start=1):
            with self.subTest(name=name):
                report = self.cli({'ingredient': name})
                self.assertEqual(report['matches'][0]['screening_level'], level)
                self.assertEqual(report['screening'], {
                    'highest_level': level, 'unresolved_max_level': None,
                    'unscreened_matches': 0,
                    'driver_keys': [name.lower()] if level else [],
                    'level_counts': [int(i == level) for i in range(5)],
                })

    def test_screening_depends_only_on_unique_resolved_records(self):
        names = ['Retinol', 'Methylparaben', 'Tocopherol', 'Phenoxyethanol']
        resolved = {'highest_level': 3, 'unresolved_max_level': None,
                    'unscreened_matches': 1,
                    'driver_keys': ['retinol'], 'level_counts': [0, 2, 0, 1, 0]}
        extra = ['Methyl Paraben', ' retinol ', 'Aqua', 'Glycerin', 'Parfum', 'BHA']
        extended = {**resolved, 'unresolved_max_level': 2, 'unscreened_matches': 3}
        for formula, expected in ((names, resolved),
                                  (names + extra, extended),
                                  (list(reversed(names + extra)), extended)):
            with self.subTest(formula=formula):
                result = self.cli({'ingredients': formula})
                self.assertEqual(result['screening'], expected)
                self.assertEqual(
                    sum(expected['level_counts']) + expected['unscreened_matches'],
                    result['coverage']['unique_matches'],
                )
        stronger = self.cli({'ingredients': names + ['Formaldehyde']})
        self.assertEqual(stronger['screening'], {
            'highest_level': 4, 'unresolved_max_level': None,
            'unscreened_matches': 1,
            'driver_keys': ['formaldehyde'], 'level_counts': [0, 2, 0, 1, 1],
        })

    def test_no_resolved_record_has_no_matched_level(self):
        expected = {
            ('Aqua (Filtered)', 'limonen'): {
                'highest_level': None, 'unresolved_max_level': None,
                'unscreened_matches': 0, 'driver_keys': [], 'level_counts': [0, 0, 0, 0, 0],
            },
            ('BHA', 'Parfum'): {
                'highest_level': None, 'unresolved_max_level': 2,
                'unscreened_matches': 0, 'driver_keys': [], 'level_counts': [0, 0, 0, 0, 0],
            },
            ('Água', 'paraben'): {
                'highest_level': None, 'unresolved_max_level': 4,
                'unscreened_matches': 0, 'driver_keys': [], 'level_counts': [0, 0, 0, 0, 0],
            },
        }
        for names, screening in expected.items():
            with self.subTest(names=names):
                self.assertEqual(self.cli({'ingredients': list(names)})['screening'], screening)

    def test_snapshot_and_partial_coverage(self):
        result = self.cli({'ingredients': ['Aqua (Filtered)', 'Methylparaben', 'Tocopherol']})
        self.assert_coverage(result, 'partial', matched=2, unknown=1, unique=2)
        self.assertEqual(result['database'], {
            'version': '2.4.0', 'last_updated': '2026-12-31', 'entry_count': 1117,
        })
        self.assertEqual(result['unknown'], ['Aqua (Filtered)'])
        self.assertEqual([m['key'] for m in result['matches']], ['methylparaben', 'tocopherol'])
        match = result['matches'][0]
        self.assertEqual(set(match), MATCH_FIELDS)
        self.assertEqual(match['original_names'], ['Methylparaben'])
        self.assertEqual(match['inci_name'], 'Methylparaben')
        self.assertEqual(match['category'], 'preservative')
        self.assertEqual(match['inventory_functions'], ['preservative'])
        self.assertEqual(match['related'], [])
        self.assertEqual(match['screening_level'], 1)
        self.assertEqual(match['screening_reference'], '32014R1004 V/12')
        self.assertEqual(match['source_url'],
                         'https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32025D1175')
        self.assertIsInstance(match['source_entry'], int)
        self.assertIsNone(result['matches'][1]['screening_reference'])
        snapshot = match['unverified_snapshot']
        self.assertEqual(set(snapshot), {'as_of', 'concerns'})
        self.assertIn('Check the intended use and concentration for this function.', snapshot['concerns'])
        self.assertEqual(snapshot['as_of'], '2026-12-31')
        self.assertTrue(result['limitations'])

    def test_recognised_unscreened_names_improve_coverage_only(self):
        result = self.cli({'ingredients': ['Aqua', 'Glycerin', 'Squalane']})
        self.assert_coverage(result, 'complete', matched=3, unique=3)
        self.assertEqual([m['key'] for m in result['matches']],
                         ['aqua', 'glycerin', 'squalane'])
        self.assertTrue(all(m['screening_level'] is None for m in result['matches']))
        self.assertEqual(result['screening'], {
            'highest_level': None, 'unresolved_max_level': None,
            'unscreened_matches': 3, 'driver_keys': [], 'level_counts': [0, 0, 0, 0, 0],
        })
        mixed = self.cli({'ingredients': ['Aqua', 'Methylparaben', 'Tocopherol']})
        self.assert_coverage(mixed, 'complete', matched=3, unique=3)
        self.assertEqual(mixed['screening'], {
            'highest_level': 1, 'unresolved_max_level': None,
            'unscreened_matches': 2,
            'driver_keys': ['methylparaben'], 'level_counts': [0, 1, 0, 0, 0],
        })

    def test_duplicate_rules_and_canonical_evidence(self):
        names = [' SLS ', 'sls', 'Sodium Lauryl Sulfate', 'Sodium-Lauryl-Sulfate', 'Aqua', 'aQUA']
        result = self.cli({'ingredients': names})
        self.assert_coverage(result, 'complete', matched=4, unique=2)
        self.assertEqual(result['distinct_inputs'], 4)
        self.assertEqual(len(result['matches']), 2)
        self.assertEqual(result['matches'][0]['original_names'], [names[0], names[2], names[3]])
        self.assertEqual(result['matches'][1]['original_names'], [names[4]])
        self.assertEqual(result['unknown'], [])
        alias = self.cli({'ingredient': 'Benzophenone-3'})
        self.assertEqual(alias['matches'][0]['key'], 'benzophenone_3')
        self.assertEqual(self.cli({'ingredient': 'Oxybenzone'})['matches'][0]['key'], 'benzophenone_3')

    def test_ambiguous_names_stay_unresolved(self):
        names = ['BP', 'BHA', 'TEA', 'D4', 'paraben', 'AHA', 'PEG', 'Kathon CG']
        result = self.cli({'ingredients': names})
        self.assert_coverage(result, 'none', ambiguous=len(names))
        self.assertEqual([item['name'] for item in result['ambiguous']], names)
        self.assertEqual([item['code'] for item in result['ambiguous']],
                         ['abbreviation'] * 4 + ['family'] * 4)
        kathon = result['ambiguous'][-1]
        self.assertEqual(kathon['candidates'], [
            {'key': 'methylchloroisothiazolinone', 'screening_level': 3},
            {'key': 'methylisothiazolinone', 'screening_level': 3},
        ])
        self.assertEqual(result['screening']['unresolved_max_level'], 4)
        mixed = self.cli({'ingredients': ['BP', 'Methylparaben', 'paraben']})
        self.assert_coverage(mixed, 'partial', matched=1, ambiguous=2, unique=1)
        self.assertEqual(mixed['matches'][0]['original_names'], ['Methylparaben'])
        self.assertEqual(mixed['screening']['highest_level'], 1)
        self.assertEqual(mixed['screening']['unresolved_max_level'], 4)

    def test_ambiguous_abbreviations_are_possible_matches(self):
        for name, key, level in (('BHA', 'bha', None), ('TEA', 'triethanolamine', None),
                                 ('D4', 'cyclotetrasiloxane', 4), ('D5', 'cyclopentasiloxane', None)):
            with self.subTest(name=name):
                report = self.cli({'ingredient': name})
                self.assert_coverage(report, 'none', ambiguous=1)
                entry = report['ambiguous'][0]
                self.assertEqual(entry['code'], 'abbreviation')
                self.assertIn('possible matches only', entry['reason'])
                self.assertEqual(entry['candidates'], [{'key': key, 'screening_level': level}])
                self.assertEqual(report['screening']['unresolved_max_level'], level)
        flagged = self.cli({'ingredients': ['Tocopherol', 'Kathon CG']})
        self.assert_coverage(flagged, 'partial', matched=1, ambiguous=1, unique=1)
        self.assertIsNone(flagged['screening']['highest_level'])
        self.assertEqual(flagged['screening']['unresolved_max_level'], 3)

    def test_unscreened_is_not_level_zero(self):
        result = self.cli({'ingredients': ['Dimethicone', 'PDMS', 'Tocopherol']})
        self.assert_coverage(result, 'complete', matched=3, unique=2)
        self.assertEqual(result['screening']['level_counts'], [0, 0, 0, 0, 0])
        self.assertIsNone(result['screening']['highest_level'])
        self.assertIsNone(result['screening']['unresolved_max_level'])
        self.assertEqual(result['screening']['driver_keys'], [])

    def test_zero_is_a_distinct_supported_schema_value(self):
        summarize = runpy.run_path(str(SCRIPT))['screening_summary']
        summary = summarize([{'key': 'example', 'screening_level': 0},
                             {'key': 'other', 'screening_level': None}], [])
        self.assertEqual(summary, {'highest_level': 0, 'unresolved_max_level': None,
                                   'unscreened_matches': 1, 'driver_keys': [],
                                   'level_counts': [1, 0, 0, 0, 0]})

    def test_generic_fragrance_is_unresolved(self):
        names = ['Parfum', 'Fragrance', 'Perfume', 'Aroma', 'Natural Fragrance',
                 'Fragrance Blend', 'Parfum/Fragrance']
        result = self.cli({'ingredients': names})
        self.assert_coverage(result, 'none', ambiguous=len(names))
        self.assertEqual([item['name'] for item in result['ambiguous']], names)
        self.assertEqual(result['matches'], [])
        self.assertTrue(all(i['code'] == 'fragrance' for i in result['ambiguous']))
        for entry in result['ambiguous']:
            self.assertEqual(entry['candidates'],
                             [{'key': 'parfum', 'screening_level': 2}])
        self.assertEqual(result['screening']['unresolved_max_level'], 2)

    def test_exact_inci_matches(self):
        names = ['Butyl Methoxydibenzoylmethane', 'Dibutyl Phthalate (DBP)',
                 'Diethyl Phthalate (DEP)']
        result = self.cli({'ingredients': names})
        self.assert_coverage(result, 'complete', matched=3, unique=3)
        self.assertEqual([item['key'] for item in result['matches']],
                         ['butyl_methoxydibenzoylmethane', 'dibutyl_phthalate', 'diethyl_phthalate'])
        for name, key in (('Aluminum Chlorohydrate', 'aluminum_chlorohydrate'),
                          ('Acrylates Copolymer', 'acrylates_copolymer'),
                          ('PEG-40 Hydrogenated Castor Oil', 'peg_40_hydrogenated_castor_oil')):
            with self.subTest(name=name):
                report = self.cli({'ingredient': name})
                self.assert_coverage(report, 'complete', matched=1, unique=1)
                self.assertEqual(report['matches'][0]['key'], key)

    def test_common_label_punctuation_and_spacing(self):
        names = ['1,3-Benzenediol', 'Benzene-1,4-diol', 'Sodium  Laureth  Sulfate',
                 'Sodium\u00a0Laureth\u00a0Sulfate', 'Benzophenone\u20113',
                 'Methylparaben/Retinol']
        result = self.cli({'ingredients': names})
        self.assert_coverage(result, 'partial', matched=5, unknown=1, unique=4)
        self.assertEqual(result['unknown'], ['Methylparaben/Retinol'])
        self.assertEqual([(m['key'], m['original_names']) for m in result['matches']], [
            ('resorcinol', [names[0]]),
            ('hydroquinone', [names[1]]),
            ('sodium_laureth_sulfate', [names[2], names[3]]),
            ('benzophenone_3', [names[4]]),
        ])
        self.assertEqual(result['screening'], {
            'highest_level': 2, 'unresolved_max_level': None,
            'unscreened_matches': 1,
            'driver_keys': ['benzophenone_3', 'hydroquinone', 'resorcinol'],
            'level_counts': [0, 0, 3, 0, 0],
        })

    def test_slash_and_comma_aliases_resolve(self):
        result = self.cli({'ingredients': [
            'MCI/MI', 'Methylchloroisothiazolinone/Methylisothiazolinone',
            'Styrene/Acrylates Copolymer',
        ]})
        self.assert_coverage(result, 'partial', matched=1, unique=1, ambiguous=2)
        expected = [
            {'key': 'methylchloroisothiazolinone', 'screening_level': 3},
            {'key': 'methylisothiazolinone', 'screening_level': 3},
        ]
        self.assertEqual([entry['code'] for entry in result['ambiguous']],
                         ['family', 'family'])
        self.assertEqual(result['ambiguous'][0]['candidates'], expected)
        self.assertEqual(result['ambiguous'][1]['candidates'], expected)
        self.assertEqual(result['matches'][0]['key'], 'styrene_acrylates_copolymer')
        self.assertEqual(result['screening']['unresolved_max_level'], 3)

    def test_edta_salts_sources_and_inexact_aliases(self):
        names = ['Disodium EDTA', 'Tetrasodium EDTA', 'Calcium Disodium EDTA']
        result = self.cli({'ingredients': names})
        self.assert_coverage(result, 'complete', matched=3, unique=3)
        self.assertEqual([m['key'] for m in result['matches']],
                         ['disodium_edta', 'tetrasodium_edta', 'calcium_disodium_edta'])
        self.assertEqual(result['screening']['unscreened_matches'], 3)
        unresolved = self.cli({'ingredients': ['Mercury compounds', 'Mercury', 'PEG-']})
        self.assert_coverage(unresolved, 'none', ambiguous=3)
        self.assertEqual([i['code'] for i in unresolved['ambiguous']], ['inexact', 'inexact', 'family'])
        self.assertEqual(unresolved['screening']['unresolved_max_level'], 4)
        edta = self.cli({'ingredient': 'EDTA'})
        self.assertEqual(edta['coverage']['status'], 'complete')
        self.assertEqual(edta['matches'][0]['key'], 'edta')
        self.assertIsNone(edta['matches'][0]['screening_level'])

    def test_documented_alias_and_snapshot_fields(self):
        names = ['Lilial', 'Butylphenyl Methylpropional']
        result = self.cli({'ingredients': names})
        self.assert_coverage(result, 'complete', matched=2, unique=1)
        self.assertEqual(result['matches'][0]['original_names'], names)
        report = self.cli({'ingredients': ['Limonene', 'Linalool']})
        self.assertEqual(len(report['matches']), 2)
        for match in report['matches']:
            snapshot = match['unverified_snapshot']
            self.assertEqual(set(snapshot), {'as_of', 'concerns'})
            self.assertNotIn('eu_status', snapshot)
            self.assertNotIn('us_status', snapshot)
            self.assertNotIn('max_concentration', snapshot)

    def test_mixed_coverage_and_mcp_parity(self):
        name = 'Butyl Methoxydibenzoylmethane'
        near = 'Butyl-Methoxydibenzoylmethane'
        typo = 'Butyl Methoxydibenzoylmethan'
        formula = {'ingredients': [name, 'Avobenzone', near, 'Parfum', 'Limonene', typo]}
        result = self.cli(formula)
        self.assert_coverage(result, 'partial', matched=4, unknown=1, ambiguous=1,
                             unique=2)
        self.assertEqual(result['matches'][0]['original_names'], [name, 'Avobenzone', near])
        self.assertEqual(result['unknown'], [typo])
        self.assertEqual(result['screening']['highest_level'], 3)
        self.assertEqual(result['screening']['unresolved_max_level'], 2)
        single = {'ingredient': 'Parfum'}
        unresolved = self.cli(single)
        self.assert_coverage(unresolved, 'none', ambiguous=1)
        replies = self.mcp(call(1, 'analyze_ingredients', formula),
                           call(2, 'get_ingredient_info', single))
        self.assertEqual(len(replies), 2)
        for reply, expected in zip(replies, [result, unresolved]):
            self.assertFalse(reply['result']['isError'])
            report = json.loads(reply['result']['content'][0]['text'])
            self.assertEqual(report, expected)
            self.assertEqual(reply['result']['structuredContent'], expected)

    def test_no_guessing_or_splitting(self):
        names = ['Aqua (Filtered)', 'PEG-40 Hydrogenated Castor Oil Blend', 'Dibutyl Phthalate (DEP)',
                 'Methylparaben/Retinol', 'limonen', 'Água', 'Methylparabens', 'Aqua...']
        result = self.cli({'ingredients': names})
        self.assert_coverage(result, 'none', unknown=len(names))
        self.assertEqual(result['unknown'], names)
        self.assertEqual(result['matches'], [])
        self.assertEqual(list(self.work.iterdir()), [])

    def test_normalization_and_bilingual_declarations(self):
        water_names = [
            'Aqua (Water)', 'Water (Aqua)', 'Aqua (Water) (Eau)', 'Aqua/Water',
            'Water/Aqua', 'Aqua / Water / Eau', 'Purified Water', 'Aqua.',
        ]
        water = self.cli({'ingredients': water_names})
        self.assert_coverage(water, 'complete', matched=len(water_names), unique=1)
        self.assertEqual(water['matches'][0]['key'], 'aqua')

        fragrance_names = [
            'Parfum/Fragrance', 'Fragrance/Parfum', 'Parfum (Fragrance)',
            'Fragrance (Parfum)', 'Parfum (Fragrance).', 'Parfum/Aroma',
        ]
        fragrant = self.cli({'ingredients': fragrance_names})
        self.assert_coverage(fragrant, 'none', ambiguous=len(fragrance_names))
        self.assertTrue(all(item['code'] == 'fragrance' for item in fragrant['ambiguous']))

        punctuation_names = [
            'Alcohol  Denat.', 'Alcohol\u00a0Denat.', 'Alcohol-Denat.',
            '1,2\u2212Hexanediol', 'Benzophenone\u22123', 'Tocopherol.',
            'Hydrogenated  Poly(C6-14 Olefin)',
        ]
        punct = self.cli({'ingredients': punctuation_names})
        self.assert_coverage(punct, 'complete', matched=len(punctuation_names), unique=5)
        self.assertEqual([m['key'] for m in punct['matches']], [
            'alcohol_denat', '1_2_hexanediol', 'benzophenone_3',
            'tocopherol', 'hydrogenated_poly_c6_14_olefin',
        ])

    def test_grouped_fragrance_amendment_and_family_shortcuts(self):
        allergens = [
            'Lavandula Angustifolia Oil', 'Citrus Aurantium Dulcis Peel Oil',
            'Rosa Centifolia Flower Oil', 'Cananga Odorata Flower Oil',
            'Cymbopogon Citratus Leaf Oil',
        ]
        report = self.cli({'ingredients': allergens})
        self.assert_coverage(report, 'complete', matched=len(allergens), unique=len(allergens))
        self.assertTrue(all(m['category'] == 'fragrance' and m['screening_level'] == 3
                            for m in report['matches']))
        self.assertEqual(report['screening']['highest_level'], 3)

        families = ['Vitamin A', 'Vitamin C', 'Vitamin E', 'Lavender Oil', 'Rosehip Oil', 'Cica', 'Ceramides', 'PHA']
        ambig = self.cli({'ingredients': families})
        self.assert_coverage(ambig, 'none', ambiguous=len(families))
        self.assertTrue(all(item['code'] == 'family' for item in ambig['ambiguous']))
        self.assertEqual(ambig['screening']['unresolved_max_level'], 3)

    def test_real_world_formulas_resolve_and_score(self):
        formulas = {
            'cerave_cream': [
                'Aqua / Water / Eau', 'Glycerin', 'Cetearyl Alcohol', 'Caprylic/Capric Triglyceride',
                'Cetyl Alcohol', 'Ceteareth-20', 'Petrolatum', 'Potassium Phosphate',
                'Ceramide NP', 'Ceramide AP', 'Ceramide EOP', 'Carbomer', 'Dimethicone',
                'Behentrimonium Methosulfate', 'Sodium Lauroyl Lactylate', 'Sodium Hyaluronate',
                'Cholesterol', 'Phenoxyethanol', 'Disodium EDTA', 'Dipotassium Phosphate',
                'Tocopherol', 'Phytosphingosine', 'Xanthan Gum', 'Polyglyceryl-3 Diisostearate',
                'Ethylhexylglycerin.',
            ],
            'ordinary_niacinamide': [
                'Aqua (Water)', 'Niacinamide', 'Pentylene Glycol', 'Zinc PCA', 'Dimethyl Isosorbide',
                'Tamarindus Indica Seed Gum', 'Xanthan Gum', 'Isoceteth-20', 'Ethoxydiglycol',
                'Phenoxyethanol', 'Chlorphenesin',
            ],
            'cetaphil_cleanser': [
                'Water', 'Glycerin', 'Cetearyl Alcohol', 'Panthenol', 'Niacinamide',
                'Pantolactone', 'Xanthan Gum', 'Sodium Cocoyl Isethionate', 'Sodium Benzoate',
                'Citric Acid',
            ],
            'paulas_choice_bha': [
                'Water (Aqua)', 'Methylpropanediol', 'Butylene Glycol', 'Salicylic Acid',
                'Polysorbate 20', 'Camellia Oleifera Leaf Extract', 'Sodium Hydroxide',
                'Tetrasodium EDTA',
            ],
            'neutrogena_hydro_boost': [
                'Water', 'Glycerin', 'Dimethicone', 'Cetearyl Olivate', 'Sorbitan Olivate',
                'Sodium Hyaluronate', 'Ethylhexylglycerin', 'Dimethicone Crosspolymer',
                'Dimethiconol', 'Polyacrylamide', 'C13-14 Isoparaffin', 'Laureth-7',
                'Carbomer', 'Sodium Hydroxide', 'Chlorphenesin', 'Phenoxyethanol',
            ],
            'lrp_toleriane': [
                'Aqua', 'Glycerin', 'Dimethicone', 'Hydrogenated Polyisobutene', 'Niacinamide',
                'Ammonium Polyacryloyldimethyl Taurate', 'Myristyl Myristate', 'Stearic Acid',
                'Ceramide NP', 'Potassium Cetyl Phosphate', 'Isobutane', 'Glyceryl Stearate SE',
                'Sodium Hydroxide', 'Myristic Acid', 'Palmitic Acid', 'Capryloyl Glycine',
                'Caprylyl Glycol', 'Xanthan Gum', 'T-Butyl Alcohol', 'Tocopherol',
            ],
            'vanicream': [
                'Purified Water', 'Petrolatum', 'Sorbitol', 'Cetearyl Alcohol', 'Propylene Glycol',
                'Ceteareth-20', 'Simethicone', 'Glyceryl Stearate', 'PEG-30 Stearate',
                'Sorbic Acid', 'BHT',
            ],
            'boj_relief_sun': [
                'Water', 'Oryza Sativa Extract', 'Dibutyl Adipate', 'Propanediol',
                'Diethylamino Hydroxybenzoyl Hexyl Benzoate', 'Polymethylsilsesquioxane',
                'Ethylhexyl Triazone', 'Niacinamide', 'Methylene Bis-Benzotriazolyl Tetramethylbutylphenol',
                'Coco-Caprylate/Caprate', 'Caprylyl Methicone', 'Diethylhexyl Butamido Triazone',
                'Glycerin', 'Butylene Glycol', 'Oryza Sativa Germ Extract',
                'Camellia Sinensis Leaf Extract', 'Lactobacillus/Pumpkin Ferment Extract',
                'Bacillus/Soybean Ferment Extract', 'Saccharum Officinarum Extract',
                'Macrocystis Pyrifera Extract', 'Cocos Nucifera Fruit Extract',
                'Panax Ginseng Root Extract', 'Monascus/Rice Ferment', 'Pentylene Glycol',
                'Behenyl Alcohol', 'Poly C10-30 Alkyl Acrylate', 'Polyglyceryl-3 Methylglucose Distearate',
                'Decyl Glucoside', 'Tromethamine', 'Carbomer', 'Acrylates/C10-30 Alkyl Acrylate Crosspolymer',
                '1,2-Hexanediol', 'Sodium Stearoyl Glutamate', 'Polyacrylate Crosspolymer-6',
                'Adenosine', 'Xanthan Gum', 'Tocopherol', 'Lactobacillus/Rice Ferment',
                'Aspergillus Ferment', 'Saccharomyces/Rice Ferment Filtrate',
            ],
        }
        for name, ingredients in formulas.items():
            with self.subTest(formula=name):
                report = self.cli({'ingredients': ingredients})
                self.assertEqual(report['coverage']['status'], 'complete')
                self.assertEqual(report['unknown'], [])
                self.assertEqual(report['ambiguous'], [])
                fit = self.cli(fit_request(ingredients=ingredients), 'score')
                self.assertEqual(fit['band'], [8, 9])
                self.assertEqual(fit['verdict'], 'Likely fine')

    def test_duplicates_aliases_and_first_resolved_order(self):
        names = [' SLS ', 'Tocopherol', 'sls', 'Sodium Lauryl Sulfate', 'Retinol',
                 'Sodium-Lauryl-Sulfate', 'Aqua', 'aQUA', ' retinol ', 'PDMS', 'Dimethicone']
        report = self.cli({'ingredients': names})
        self.assertEqual(report['coverage'], {
            'status': 'complete', 'matched_inputs': 8, 'unknown_inputs': 0,
            'ambiguous_inputs': 0, 'unique_matches': 5,
        })
        self.assertEqual(report['unknown'], [])
        self.assertEqual([(m['key'], m['original_names']) for m in report['matches']], [
            ('sodium_lauryl_sulfate', [names[0], names[3], names[5]]),
            ('tocopherol', ['Tocopherol']), ('retinol', ['Retinol']),
            ('aqua', [names[6]]), ('dimethicone', ['PDMS', 'Dimethicone']),
        ])
        self.assertEqual(report['screening'], {
            'highest_level': 3, 'unresolved_max_level': None,
            'unscreened_matches': 4,
            'driver_keys': ['retinol'],
            'level_counts': [0, 0, 0, 1, 0],
        })
        self.assertEqual(report, self.cli({'ingredients': names + ['SLS', ' AQua ', 'pdms']}))

    def test_evidence_is_invariant_under_additions(self):
        names = ['Methylparaben', 'Tocopherol']
        base = self.cli({'ingredients': names})
        self.assertEqual(base['coverage']['status'], 'complete')
        repeated = self.cli({'ingredients': names + ['methylparaben', ' TOCOPHEROL ']})
        self.assertEqual(repeated, base)
        extended = self.cli({'ingredients': ['Aqua', *names, 'Glycerin', 'Parfum', 'BHA']})
        self.assert_coverage(extended, 'partial', matched=4, ambiguous=2, unique=4)
        self.assertEqual([m['key'] for m in extended['matches']],
                         ['aqua', 'methylparaben', 'tocopherol', 'glycerin'])
        self.assertEqual([m for m in extended['matches']
                          if m['key'] in ('methylparaben', 'tocopherol')], base['matches'])
        self.assertEqual([entry['name'] for entry in extended['ambiguous']], ['Parfum', 'BHA'])
        self.assertEqual(extended['screening'], {
            'highest_level': 1, 'unresolved_max_level': 2,
            'unscreened_matches': 3,
            'driver_keys': ['methylparaben'], 'level_counts': [0, 1, 0, 0, 0],
        })
        aliases = self.cli({'ingredients': [*names, 'Methyl Paraben', 'Methyl-4-Hydroxybenzoate']})
        expected = {**base['matches'][0], 'original_names': [
            'Methylparaben', 'Methyl Paraben', 'Methyl-4-Hydroxybenzoate',
        ]}
        self.assertEqual(aliases['matches'], [expected, base['matches'][1]])
        self.assertEqual(aliases['coverage']['matched_inputs'], 4)
        self.assertEqual(aliases['coverage']['unique_matches'], 2)
        self.assertEqual(self.cli({'ingredient': 'Retinol'}), self.cli({'ingredients': ['Retinol']}))

    def test_mcp_frame_and_nesting_boundaries(self):
        frame = encoded(request('full', 'ping')).ljust(512 * 1024 - 1, b' ')
        nested = 0
        for _ in range(29):
            nested = [nested]
        replies = self.mcp(
            frame, frame + b' ', request('depth', 'ping', _meta={'value': nested}),
            request('deep', 'ping', _meta={'value': [nested]}),
            request('number', 'ping', _meta={'value': int('9' * 64)}),
        )
        self.assertEqual([r['id'] for r in replies], ['full', None, 'depth', None, 'number'])
        for index in (0, 2, 4):
            self.assertEqual(replies[index]['result'], {})
        for index in (1, 3):
            self.assertEqual(replies[index]['error']['code'], -32700)

    def test_invalid_inputs(self):
        invalid = [
            b'', b'{', b'{} {}', b'\xff', b'[' * 10000 + b']' * 10000,
            b'{"ingredient":"Aqua","ingredient":"Retinol"}',
            b'{"ingredient":NaN}', b'{"ingredient":Infinity}', b'{"ingredient":-Infinity}',
            b' ' * (512 * 1024) + b'{"ingredient":"Aqua"}',
            None, [], {}, True, {'ingredient': []}, {'ingredient': None},
            {'ingredients': 'Aqua'}, {'ingredients': []}, {'ingredients': [False]},
            {'ingredient': 'Aqua', 'ingredients': ['Aqua']},
            {'ingredient': 'Aqua', 'extra': 1}, {'ingredients': ['Aqua'] * 201},
        ]
        invalid.extend({'ingredient': name} for name in (
            '', '   ', 'x' * 201, '\tAqua', 'A\nqua', 'A\x00qua', 'A\x85qua',
            'A\u202equa', '\ud800', '\udfff',
        ))
        for value in invalid:
            with self.subTest(value=repr(value)[:80]):
                self.cli(value, bad=True)
        self.cli({'ingredient': 'Aqua'}, 'unexpected', bad=True)
        limit = self.cli({'ingredients': ['é' * 200] * 200})
        self.assertEqual(limit['distinct_inputs'], 1)
        for formula, position in ((
            ['Aqua', 'Retinol', 'A\u200bqua'], 3,
        ), (
            ['Retinol', 'Re\u00adtinol'], 2,
        ), (
            ['Aqua', False], 2,
        )):
            with self.subTest(position=position):
                error = self.cli({'ingredients': formula}, bad=True)
                self.assertIn(f'Item {position}', error['error'])
        single = self.cli({'ingredient': 'A\u200bqua'}, bad=True)
        self.assertIn('Item 1', single['error'])

    def test_database_integrity(self):
        clone = self.work / 'clone'
        script = clone / 'scripts' / SCRIPT.name
        asset = clone / 'assets' / ASSET.name
        script.parent.mkdir(parents=True)
        asset.parent.mkdir()
        shutil.copyfile(SCRIPT, script)
        payload = {'ingredient': 'Retinol'}
        error = self.cli(payload, bad=True, script=script)
        self.assertEqual(error['error'], 'Ingredient database missing, changed or invalid.')
        asset.write_bytes(ASSET.read_bytes() + b'\n')
        error = self.cli(payload, bad=True, script=script)
        self.assertEqual(error['error'], 'Ingredient database missing, changed or invalid.')
        reply, = self.mcp(call(1, 'get_ingredient_info', payload), script=script)
        self.assertTrue(reply['result']['isError'])
        self.assertEqual(set(json.loads(reply['result']['content'][0]['text'])), {'error'})

    def test_snapshot_validation(self):
        load = runpy.run_path(str(SCRIPT))['load_database']
        asset = self.work / 'ingredients.json'
        load.__globals__['DATABASE'] = asset

        def load_fixture(data):
            source = encoded(data)
            asset.write_bytes(source)
            load.__globals__['SHA256'] = hashlib.sha256(source).hexdigest()
            return load()

        original = json.loads(ASSET.read_bytes())
        self.assertEqual(load_fixture(original)[0], original['ingredients'])
        self.assertEqual(len(original['ingredients']), 1117)
        self.assertEqual(sum(1 for record in original['ingredients'].values()
                             if record['screening_level'] is None), 919)
        for record in original['ingredients'].values():
            self.assertTrue({'eu_status', 'us_status', 'max_concentration'}.isdisjoint(record))
        with self.assertRaisesRegex(ValueError, 'total_ingredients'):
            load_fixture(dict(original, total_ingredients=0))
        with self.assertRaisesRegex(ValueError, 'version'):
            load_fixture(dict(original, version='9.9.9'))
        with self.assertRaisesRegex(ValueError, 'last_updated'):
            load_fixture(dict(original, last_updated='2099-01-01'))
        for target in ('not_a_record', [], ['retinol'], ['retinol', 'retinol'], ['retinol', 'missing']):
            with self.subTest(target=target), self.assertRaises(ValueError) as caught:
                load_fixture(dict(original, synonyms={**original['synonyms'], 'example': target}))
            self.assertTrue(str(caught.exception))
        for level in (True, 2.0, '2', -1, 5):
            with self.subTest(level=level), self.assertRaisesRegex(ValueError, 'screening_level'):
                changed = json.loads(ASSET.read_text(encoding='utf-8'))
                changed['ingredients']['retinol']['screening_level'] = level
                load_fixture(changed)
        unscreened = json.loads(ASSET.read_text(encoding='utf-8'))
        unscreened['ingredients']['retinol']['screening_level'] = None
        self.assertIsNone(load_fixture(unscreened)[0]['retinol']['screening_level'])
        missing = json.loads(ASSET.read_text(encoding='utf-8'))
        del missing['ingredients']['retinol']['screening_level']
        with self.assertRaisesRegex(ValueError, 'missing screening_level'):
            load_fixture(missing)
        changed = json.loads(ASSET.read_text(encoding='utf-8'))
        changed['ingredients']['mercury_and_its_compounds']['inci_name'] = 'Retinol'
        with self.assertRaisesRegex(ValueError, 'duplicate exact INCI name'):
            load_fixture(changed)
        for field in ('source_url', 'source_entry', 'license', 'screening_reference',
                      'inventory_functions', 'related'):
            changed = json.loads(ASSET.read_bytes())
            del changed['ingredients']['retinol'][field]
            with self.subTest(field=field), self.assertRaises(ValueError):
                load_fixture(changed)
        for functions in ('emollient', [''], ['Emollient'], ['emollient', 'emollient'], [3]):
            changed = json.loads(ASSET.read_bytes())
            changed['ingredients']['retinol']['inventory_functions'] = functions
            with self.subTest(functions=functions), self.assertRaisesRegex(ValueError, 'inventory_functions'):
                load_fixture(changed)
        bad_links = (
            [{'key': 'retinol', 'relation': 'alternate_name'}],
            [{'key': 'missing', 'relation': 'alternate_name'}],
            [{'key': 'aqua', 'relation': 'same_thing'}],
            [{'key': ['aqua'], 'relation': 'alternate_name'}],
            [{'key': 'aqua', 'relation': 'alternate_name', 'note': 'x'}],
            [{'key': 'aqua', 'relation': 'alternate_name'}],
        )
        for links in bad_links:
            changed = json.loads(ASSET.read_bytes())
            changed['ingredients']['retinol']['related'] = links
            with self.subTest(links=links), self.assertRaisesRegex(ValueError, 'related'):
                load_fixture(changed)
        mismatched = json.loads(ASSET.read_bytes())
        mismatched['ingredients']['ci_77891']['related'] = [{'key': 'titanium_dioxide', 'relation': 'alternate_name'}]
        with self.assertRaisesRegex(ValueError, 'symmetric'):
            load_fixture(mismatched)

    def test_categories_functions_related_records_and_new_review_prompts(self):
        records = runpy.run_path(str(SCRIPT))['load_database']()[0]
        expected_categories = {
            'panthenol': 'skin_conditioning', 'zinc_oxide': 'uv_filter', 'titanium_dioxide': 'uv_filter',
            'parfum': 'fragrance', 'salicylic_acid': 'exfoliant', 'glycolic_acid': 'exfoliant',
            'ceramide_np': 'barrier_lipid', 'ceramide_3': 'barrier_lipid', 'alcohol_denat': 'solvent',
            'propanediol': 'solvent', '1_2_hexanediol': 'solvent', 'retinal': 'retinoid', 'retinol': 'retinoid',
            'alpha_arbutin': 'skin_brightening', 'bis_ethylhexyloxyphenol_methoxyphenyl_triazine': 'uv_filter',
            'diethylamino_hydroxybenzoyl_hexyl_benzoate': 'uv_filter', 'disodium_edta': 'chelating',
            'citric_acid': 'buffering', 'ascorbic_acid': 'antioxidant', 'stearic_acid': 'emulsifying',
            'silica': 'absorbent', 'melaleuca_alternifolia_leaf_oil': 'essential_oil',
            'camellia_sinensis_leaf_extract': 'botanical_extract', 'palmitoyl_tripeptide_1': 'peptide',
            'beeswax': 'emollient', 'cera_alba': 'emollient',
            # Newer glossary names without 2006 functions use curated categories; 2006 roles still apply.
            'xylitylglucoside': 'humectant', 'anhydroxylitol': 'humectant',
            'glyceryl_acrylate_acrylic_acid_copolymer': 'humectant', 'malachite_extract': 'antioxidant',
            'glycosaminoglycans': 'emollient',
            # Declared fragrance allergens keep the fragrance category.
            'lavandula_angustifolia_oil': 'fragrance', 'limonene': 'fragrance',
        }
        for key, category in expected_categories.items():
            with self.subTest(key=key):
                self.assertEqual(records[key]['category'], category)
        self.assertLess(sum(1 for r in records.values() if r['category'] == 'unclassified'), 20)
        self.assertEqual(records['zinc_oxide']['inventory_functions'], ['bulking', 'uv_absorber', 'skin_protecting'])
        self.assertEqual(records['panthenol']['inventory_functions'],
                         ['antistatic', 'hair_conditioning', 'skin_conditioning'])
        self.assertEqual((records['xylitylglucoside']['inventory_functions'],
                          records['xylitylglucoside']['category_source']), ([], 'project'))
        self.assertEqual((records['glycosaminoglycans']['inventory_functions'],
                          records['glycosaminoglycans']['category_source']),
                         (['emollient', 'film_forming', 'skin_conditioning'], '32006D0257: GLYCOSAMINOGLYCANS'))
        self.assertEqual(records['salicylic_acid']['inventory_functions'], ['preservative', 'keratolytic'])
        self.assertEqual(records['ceramide_np']['inventory_functions'], [])

        pairs = {('beeswax', 'cera_alba', 'alternate_name'), ('cera_microcristallina', 'microcrystalline_wax', 'alternate_name'),
                 ('ceramide_1', 'ceramide_eop', 'alternate_name'), ('ceramide_3', 'ceramide_np', 'alternate_name'),
                 ('ceramide_6_ii', 'ceramide_ap', 'alternate_name'), ('ci_77891', 'titanium_dioxide', 'colorant_name'),
                 ('ci_77947', 'zinc_oxide', 'colorant_name')}
        found = {tuple(sorted((key, link['key']))) + (link['relation'],)
                 for key, record in records.items() for link in record['related']}
        self.assertEqual(found, {tuple(sorted(p[:2])) + (p[2],) for p in pairs})

        prompts = {
            'titanium_dioxide': (2, '32021R0850 VI/27'), 'ci_77891': (2, '32021R0850 IV/143'),
            'zinc_oxide': (2, '32016R0621 VI/30'), 'tris_biphenyl_triazine': (2, '32014R0866 VI/29'),
            'methylene_bis_benzotriazolyl_tetramethylbutylphenol': (1, '32018R0885 VI/23'),
            'methoxypropylamino_cyclohexenylidene_ethoxyethylcyanoacetate': (2, '32020R1684 VI/32'),
            'terephthalylidene_dicamphor_sulfonic_acid': (1, '32009R1223 VI/7'),
            'iodopropynyl_butylcarbamate': (2, '32009R1223 V/56'),
            'polyaminopropyl_biguanide': (2, '32019R0831 V/28'), 'climbazole': (2, '32019R0698 V/32'),
            'sodium_hydroxymethylglycinate': (2, '32021R1902 V/51'), 'sodium_metabisulfite': (1, '32009R1223 V/9'),
            'cetrimonium_chloride': (2, '32014R0866 III/265'), 'behentrimonium_chloride': (2, '32014R0866 III/266'),
            'cetrimonium_bromide': (1, '32014R0866 V/44'), 'zinc_gluconate': (2, '32021R1902 III/24'),
            'zinc_pyrithione': (4, '32021R1902 II/1670'), '4_methylbenzylidene_camphor': (4, '32024R0996 II/1730'),
        }
        for key, (level, reference) in prompts.items():
            with self.subTest(key=key):
                self.assertEqual((records[key]['screening_level'], records[key]['screening_reference']),
                                 (level, reference))
        # Grouped entries flag only the names they list; other members stay unscreened.
        for key in ('zinc_pca', 'zinc_sulfate', 'tetrasodium_etidronate', 'ci_77947'):
            self.assertIsNone(records[key]['screening_level'])

        report = self.cli({'ingredients': ['Titanium Dioxide', 'CI 77947', 'Beeswax']})
        self.assert_coverage(report, 'complete', matched=3, unique=3)
        by_key = {m['key']: m for m in report['matches']}
        self.assertEqual(by_key['titanium_dioxide']['related'], [
            {'key': 'ci_77891', 'inci_name': 'CI 77891', 'relation': 'colorant_name', 'screening_level': 2},
        ])
        self.assertEqual(by_key['ci_77947']['related'], [
            {'key': 'zinc_oxide', 'inci_name': 'Zinc Oxide', 'relation': 'colorant_name', 'screening_level': 2},
        ])
        self.assertIsNone(by_key['ci_77947']['screening_level'])
        self.assertEqual(by_key['beeswax']['related'][0]['inci_name'], 'Cera Alba')
        self.assertEqual(by_key['titanium_dioxide']['inventory_functions'], ['opacifying', 'uv_absorber'])
        for fmt in ('text', 'markdown'):
            proc = self.run_raw('check', '--text', 'Titanium Dioxide, CI 77947, Beeswax', '--format', fmt)
            self.assertEqual(proc.returncode, 0)
            out = proc.stdout.decode('utf-8')
            self.assertIn('CI 77891 (colorant name, level 2)', out)
            self.assertIn('Zinc Oxide (colorant name, level 2)', out)
            self.assertIn('Cera Alba (alternate name, unscreened)', out)

    def test_every_record_inci_name_and_alias_spelling_resolves(self):
        module = runpy.run_path(str(SCRIPT))
        records, synonyms, exact = module['load_database']()
        analyze = module['analyze']
        lookup_key = module['lookup_key']
        ambiguity = module['ambiguity']
        short_names = module['SHORT_NAMES']

        def run(name):
            normalized = name.lower().strip()
            return analyze({normalized: name}, records, synonyms, exact)

        for key, record in records.items():
            name = record['inci_name']
            report = run(name)
            with self.subTest(inciname=name, key=key):
                self.assertEqual(report['unknown'], [])
                if key in ('parfum', 'mercury_and_its_compounds'):
                    self.assertEqual(report['matches'], [])
                    self.assertEqual(len(report['ambiguous']), 1)
                    self.assertEqual(report['ambiguous'][0]['code'],
                                     'fragrance' if key == 'parfum' else 'inexact')
                    self.assertEqual(
                        [c['key'] for c in report['ambiguous'][0]['candidates']], [key])
                elif lookup_key(name.lower()) in short_names:
                    self.assertEqual(report['matches'], [])
                    self.assertEqual(len(report['ambiguous']), 1)
                    self.assertEqual(report['ambiguous'][0]['code'], 'abbreviation')
                else:
                    self.assertEqual([m['key'] for m in report['matches']], [key])
                    self.assertEqual(report['ambiguous'], [])

        for alias, target in synonyms.items():
            targets = target if isinstance(target, list) else [target]
            expected_code = ambiguity(alias, target)
            for spelling in label_spellings(alias):
                normalized = spelling.lower().strip()
                report = run(spelling)
                with self.subTest(alias=alias, spelling=spelling):
                    self.assertEqual(report['unknown'], [])
                    if report['matches']:
                        self.assertEqual([m['key'] for m in report['matches']], targets)
                        self.assertTrue(expected_code is None or normalized in exact)
                    else:
                        entry, = report['ambiguous']
                        self.assertEqual([c['key'] for c in entry['candidates']],
                                         sorted(targets))
                        if normalized not in exact:
                            self.assertEqual(entry['code'], expected_code)

    def test_fit_rubric_and_precedence(self):
        fragrant = ['Squalane', 'Tocopherol', 'Parfum']
        cases = [
            ({}, [8, 9], 'Likely fine', 'match', []),
            ({'formula_fit': 'strong'}, [9, 10], 'Likely fine', 'strong', ['formula_fit']),
            ({'ingredients': fragrant}, [6, 7], 'Caution', 'tradeoff', ['listed_fragrance']),
            ({'ingredients': fragrant, 'fragrance_preference': 'none'},
             [8, 9], 'Likely fine', 'match', []),
            ({'ingredients': fragrant, 'use_fit': 'tradeoff'},
             [4, 5], 'Caution', 'multiple_tradeoffs', ['use_fit', 'listed_fragrance']),
            ({'ingredients': fragrant, 'formula_fit': 'strong', 'fragrance_preference': 'avoid_listed'},
             [0, 2], 'Avoid', 'conflict', ['listed_fragrance']),
            ({'use_fit': 'conflict', 'formula_fit': 'tradeoff'},
             [0, 2], 'Avoid', 'conflict', ['use_fit']),
            ({'formula_fit': 'tradeoff', 'evidence': 'limited'},
             [5, 7], 'Caution', 'tradeoff', ['formula_fit']),
        ]
        for changes, band, verdict, reason, drivers in cases:
            with self.subTest(changes=changes):
                result = self.cli(fit_request(**changes), 'score')
                self.assertEqual(result['rubric'], 'subjective-fit-v3')
                self.assertEqual((result['band'], result['verdict'], result['reason'],
                                  result['drivers']), (band, verdict, reason, drivers))
                self.assertIn('not a safety', result['limitation'])

    def test_fit_does_not_count_aliases_flags_or_fragrance_twice(self):
        expected = self.cli(fit_request(ingredients=['Squalane', 'Tocopherol', 'Parfum']), 'score')
        decision_keys = ('rubric', 'band', 'verdict', 'reason', 'drivers', 'unresolved', 'limitation')
        for names in (['Fragrance', 'Tocopherol', 'Squalane', 'Parfum', 'Limonene'],
                      ['Tocopherol', 'Tocopherol', 'Squalane', 'Perfume', 'Aqua', 'Water']):
            got = self.cli(fit_request(ingredients=names), 'score')
            self.assertEqual({k: got[k] for k in decision_keys},
                             {k: expected[k] for k in decision_keys})
        no_declaration = self.cli(fit_request(ingredients=['Squalane', 'Tocopherol', 'Limonene']), 'score')
        self.assertEqual(no_declaration['band'], [8, 9])

    def test_fit_fragrance_modes_count_allergens_and_essential_oils_once(self):
        allergens = ['Squalane', 'Tocopherol', 'Limonene', 'Linalool']
        oil = ['Squalane', 'Tocopherol', 'Melaleuca Alternifolia Leaf Oil']
        everything = ['Squalane', 'Tocopherol', 'Parfum', 'Limonene', 'Lavandula Angustifolia Oil',
                      'Melaleuca Alternifolia Leaf Oil']
        cases = [
            # Existing modes keep counting only a generic declaration such as Parfum.
            (allergens, 'prefer_unlisted', {}, [8, 9], 'match', []),
            (allergens, 'avoid_listed', {}, [8, 9], 'match', []),
            # The stricter modes also count declared allergens and essential oils.
            (allergens, 'prefer_fragrance_free', {}, [6, 7], 'tradeoff', ['fragrance_ingredients']),
            (allergens, 'avoid_all_fragrance', {}, [0, 2], 'conflict', ['fragrance_ingredients']),
            (oil, 'prefer_fragrance_free', {}, [6, 7], 'tradeoff', ['fragrance_ingredients']),
            (everything, 'avoid_all_fragrance', {}, [0, 2], 'conflict', ['fragrance_ingredients']),
            (everything, 'prefer_fragrance_free', {'use_fit': 'tradeoff'}, [4, 5], 'multiple_tradeoffs',
             ['use_fit', 'fragrance_ingredients']),
            (['Squalane', 'Tocopherol', 'Parfum'], 'avoid_all_fragrance', {}, [0, 2], 'conflict',
             ['fragrance_ingredients']),
            (['Squalane', 'Tocopherol'], 'avoid_all_fragrance', {}, [8, 9], 'match', []),
            (everything, 'none', {}, [8, 9], 'match', []),
        ]
        for names, preference, changes, band, reason, drivers in cases:
            with self.subTest(names=names, preference=preference, changes=changes):
                result = self.cli(fit_request(ingredients=names, fragrance_preference=preference,
                                              **changes), 'score')
                self.assertEqual((result['band'], result['reason'], result['drivers']), (band, reason, drivers))
        signals = self.cli(fit_request(ingredients=everything, fragrance_preference='none'), 'score')
        self.assertEqual(signals['fragrance_signals'], {
            'generic_declarations': ['Parfum'],
            'declared_allergens': ['Limonene', 'Lavandula Angustifolia Oil'],
            'essential_oils': ['Melaleuca Alternifolia Leaf Oil'],
        })
        self.cli(fit_request(fragrance_preference='avoid_everything'), 'score', bad=True)
        for fmt in ('text', 'markdown'):
            proc = self.run_raw('score', '--text', 'Squalane, Tocopherol, Limonene', '--complete', '--use', 'match',
                                '--formula', 'match', '--fragrance', 'prefer_unlisted', '--format', fmt)
            self.assertEqual(proc.returncode, 0)
            out = proc.stdout.decode('utf-8')
            self.assertIn('declared allergens: Limonene', out)
            self.assertIn('count only under prefer_fragrance_free or avoid_all_fragrance', out)

    def test_fit_annex_ii_alerts_and_reviewed_gaps_application(self):
        prohibited = ['Benzene', 'Formaldehyde', 'Squalane']
        withheld = self.cli(fit_request(ingredients=prohibited, formula_fit='strong'), 'score')
        self.assertIsNone(withheld['band'])
        self.assertEqual(withheld['reason'], 'screening_alert')
        self.assertEqual(withheld['screening_alerts'], [
            {'key': 'benzene', 'inci_name': 'Benzene', 'screening_reference': '32009R1223 II/47'},
            {'key': 'formaldehyde', 'inci_name': 'Formaldehyde', 'screening_reference': '32019R0831 II/1577'},
        ])
        for evidence in ('supported', 'limited'):
            with self.subTest(evidence=evidence):
                self.assertEqual(self.cli(fit_request(ingredients=prohibited, evidence=evidence), 'score')['reason'],
                                 'screening_alert')
        reviewed = self.cli(fit_request(ingredients=prohibited, formula_fit='strong', evidence='reviewed_gaps'), 'score')
        self.assertEqual((reviewed['band'], reviewed['verdict'], reviewed['evidence_applied']),
                         ([8, 10], 'Likely fine', 'reviewed_gaps'))
        self.assertEqual(len(reviewed['screening_alerts']), 2)
        # Level-4 alerts outrank unresolved names; a lower level never creates an alert.
        mixed = self.cli(fit_request(ingredients=['Zinc Pyrithione', 'Squalane', 'MysteryExtract']), 'score')
        self.assertEqual(mixed['reason'], 'screening_alert')
        flagged = self.cli(fit_request(ingredients=['Retinol', 'Phenoxyethanol', 'Squalane']), 'score')
        self.assertEqual((flagged['band'], flagged['screening_alerts']), ([8, 9], []))

        nothing = self.cli(fit_request(evidence='reviewed_gaps'), 'score')
        self.assertEqual((nothing['band'], nothing['evidence_applied']), ([8, 9], 'supported'))
        with_gaps = self.cli(fit_request(ingredients=['Squalane', 'Tocopherol', 'MysteryExtract'],
                                         evidence='reviewed_gaps'), 'score')
        self.assertEqual((with_gaps['band'], with_gaps['evidence_applied']), ([7, 9], 'reviewed_gaps'))
        self.assertEqual(self.cli(fit_request(evidence='limited'), 'score')['evidence_applied'], 'limited')

        comparison = self.cli({'fragrance_preference': 'avoid_all_fragrance', 'products': [
            {'name': 'Plain', 'ingredients': ['Squalane', 'Tocopherol'], 'label_complete': True,
             'evidence': 'supported', 'use_fit': 'match', 'formula_fit': 'match'},
            {'name': 'Allergens', 'ingredients': ['Squalane', 'Tocopherol', 'Limonene'], 'label_complete': True,
             'evidence': 'supported', 'use_fit': 'match', 'formula_fit': 'match'},
            {'name': 'Prohibited', 'ingredients': prohibited, 'label_complete': True,
             'evidence': 'supported', 'use_fit': 'match', 'formula_fit': 'match'},
        ]}, 'compare')
        self.assertEqual([(r['rank'], r['name'], r['band']) for r in comparison['ranking']],
                         [(1, 'Plain', [8, 9]), (2, 'Allergens', [0, 2])])
        self.assertEqual(comparison['unranked'], [{'name': 'Prohibited', 'reason': 'screening_alert'}])
        for fmt in ('text', 'markdown'):
            proc = self.run_raw('score', '--text', ', '.join(prohibited), '--complete', '--use', 'match',
                                '--formula', 'match', '--format', fmt)
            self.assertEqual(proc.returncode, 0)
            out = proc.stdout.decode('utf-8')
            self.assertIn('Benzene (32009R1223 II/47)', out)
            self.assertIn('screening_alert', out)
            cmp_proc = self.run_raw('compare', '--format', fmt, data=encoded({
                'fragrance_preference': 'none', 'products': [
                    {'name': 'Plain', 'ingredients': ['Squalane', 'Tocopherol'], 'label_complete': True,
                     'evidence': 'supported', 'use_fit': 'match', 'formula_fit': 'match'},
                    {'name': 'Prohibited', 'ingredients': prohibited, 'label_complete': True,
                     'evidence': 'supported', 'use_fit': 'match', 'formula_fit': 'match'},
                ]}))
            self.assertEqual(cmp_proc.returncode, 0)
            self.assertIn('Formaldehyde (32019R0831 II/1577)', cmp_proc.stdout.decode('utf-8'))

    def test_fit_scores_high_coverage_partial_labels_on_matched_ingredients(self):
        hydra = ['Aqua (Water)', 'Glycerin', 'Propanediol', 'Panthenol', 'Xylitylglucoside',
                 'Chondrus Crispus Extract', 'Glycosaminoglycans', 'Sodium Hyaluronate', 'Anhydroxylitol',
                 'Malachite Extract', 'Pantolactone', 'Xylitol', 'Glucose', 'Butylene Glycol', 'Carbomer',
                 'Glyceryl Acrylate/Acrylic Acid Copolymer', 'Phenoxyethanol', 'Ethylhexylglycerin',
                 'Sodium Hydroxide', 'Citric Acid']
        # The Hydra Serum label resolves completely since database 2.4.0 added its five newest names.
        complete = self.cli(fit_request(ingredients=hydra, fragrance_preference='none'), 'score')
        self.assertEqual((complete['band'], complete['reason'], complete['score_basis']), ([8, 9], 'match', 'complete'))
        self.assertEqual((complete['coverage']['status'], complete['coverage']['matched_inputs']), ('complete', 20))
        self.assertEqual(complete['unresolved'], {'unknown': [], 'ambiguous': []})

        # Swap those names for unknown ones so that 15 of 20 names resolve.
        unknown = ['Unlisted Glucoside', 'Unlisted Glycans', 'Unlisted Xylitol Derivative', 'Unlisted Mineral Extract',
                   'Unlisted Acrylate/Acrylic Acid Copolymer']
        swap = dict(zip(['Xylitylglucoside', 'Glycosaminoglycans', 'Anhydroxylitol', 'Malachite Extract',
                         'Glyceryl Acrylate/Acrylic Acid Copolymer'], unknown))
        label = [swap.get(name, name) for name in hydra]
        partial = self.cli(fit_request(ingredients=label, fragrance_preference='none'), 'score')
        self.assertEqual((partial['band'], partial['verdict'], partial['reason'], partial['score_basis']),
                         ([7, 9], 'Likely fine', 'match', 'matched_only'))
        self.assertEqual(partial['unresolved'], {'unknown': unknown, 'ambiguous': []})
        self.assertEqual(partial['coverage']['matched_inputs'], 15)

        cases = [
            # Exactly 3 of 4 resolved is enough; 2 of 3 is not.
            (['Squalane', 'Tocopherol', 'Glycerin', 'MysteryA'], {}, [7, 9], 'match', 'matched_only'),
            (['Squalane', 'Tocopherol', 'MysteryA'], {}, None, 'unresolved_names', None),
            # Limited judgments and a matched-only basis each widen by one step; low bounds stop at zero.
            (label, {'evidence': 'limited'}, [6, 9], 'match', 'matched_only'),
            (label, {'use_fit': 'conflict'}, [0, 3], 'conflict', 'matched_only'),
            (label, {'formula_fit': 'strong'}, [8, 10], 'strong', 'matched_only'),
            # Review replaces the matched-only step; a fully resolved label keeps the plain band.
            (label, {'evidence': 'reviewed_gaps'}, [7, 9], 'match', 'reviewed'),
            (['Squalane', 'Tocopherol'], {}, [8, 9], 'match', 'complete'),
            (hydra, {'fragrance_preference': 'avoid_all_fragrance'}, [8, 9], 'match', 'complete'),
            # A generic fragrance declaration is handled by the preference and counts as resolved.
            (['Squalane', 'Tocopherol', 'Parfum', 'MysteryA'], {}, [5, 7], 'tradeoff', 'matched_only'),
            # Ambiguous names count as gaps; harmless candidates still allow a matched-only score.
            (['Squalane', 'Tocopherol', 'Glycerin', 'Vitamin E'], {}, [7, 9], 'match', 'matched_only'),
            # Possible level 3-4 records or a firm fragrance exclusion withhold even at high coverage.
            (['Squalane', 'Tocopherol', 'Glycerin', 'Aqua', 'paraben'], {}, None, 'unresolved_high_concern', None),
            (['Squalane', 'Tocopherol', 'Glycerin', 'Aqua', 'Kathon CG'], {}, None, 'unresolved_high_concern', None),
            (label, {'fragrance_preference': 'avoid_all_fragrance'}, None, 'unresolved_high_concern', None),
            (['Squalane', 'Tocopherol', 'Glycerin', 'Aqua', 'paraben'], {'evidence': 'reviewed_gaps'},
             [7, 9], 'match', 'reviewed'),
            # Other guardrails still come first.
            (label, {'label_complete': False}, None, 'incomplete_label', None),
            (label + ['Benzene'], {}, None, 'screening_alert', None),
        ]
        for names, changes, band, reason, basis in cases:
            with self.subTest(names=names[-1], changes=changes):
                result = self.cli(fit_request(ingredients=names, **changes), 'score')
                self.assertEqual((result['band'], result['reason'], result['score_basis']), (band, reason, basis))
                if band is None:
                    self.assertIsNone(result['verdict'])
        paraben = self.cli(fit_request(ingredients=['Squalane', 'Tocopherol', 'Glycerin', 'Aqua', 'paraben']), 'score')
        self.assertEqual(paraben['unresolved']['ambiguous'],
                         [{'name': 'paraben', 'code': 'family', 'candidate_max_level': 4}])

        for fmt in ('text', 'markdown'):
            proc = self.run_raw('score', '--text', ', '.join(label), '--complete', '--use', 'match',
                                '--formula', 'match', '--fragrance', 'none', '--format', fmt)
            self.assertEqual(proc.returncode, 0)
            out = proc.stdout.decode('utf-8')
            self.assertIn('matched ingredients only (15 of 20 names resolved)', out)
            self.assertIn('Unlisted Acrylate/Acrylic Acid Copolymer', out)
            high = self.run_raw('score', '--text', 'Squalane, Tocopherol, Glycerin, Aqua, paraben', '--complete',
                                '--use', 'match', '--formula', 'match', '--format', fmt)
            self.assertIn('paraben [family, candidates up to level 4]', high.stdout.decode('utf-8'))

        comparison = self.cli({'fragrance_preference': 'none', 'products': [
            {'name': 'Hydra', 'ingredients': hydra, 'label_complete': True, 'evidence': 'supported',
             'use_fit': 'match', 'formula_fit': 'match'},
            *comparison_products(label),
            {'name': 'Paraben', 'ingredients': ['Squalane', 'Tocopherol', 'Glycerin', 'Aqua', 'paraben'],
             'label_complete': True, 'evidence': 'supported', 'use_fit': 'match', 'formula_fit': 'match'},
        ]}, 'compare')
        # The wider matched-only range ranks below equally good fully resolved labels, which tie.
        self.assertEqual([(r['rank'], r['name'], r['band']) for r in comparison['ranking']],
                         [(1, 'Hydra', [8, 9]), (1, 'Plain', [8, 9]), (3, 'Partial', [7, 9])])
        self.assertEqual(comparison['unranked'], [{'name': 'Paraben', 'reason': 'unresolved_high_concern'}])
        cmp_text = self.run_raw('compare', '--format', 'text', data=encoded({
            'fragrance_preference': 'none', 'products': comparison_products(label)}))
        self.assertIn('Partial — Score basis: matched ingredients only', cmp_text.stdout.decode('utf-8'))

    def test_fit_withholds_instead_of_guessing(self):
        gaps = ['Aqua', 'Glycerin', 'Unlisted name']
        for changes, reason in [
            ({'label_complete': False}, 'incomplete_label'),
            ({'ingredients': ['BHA', 'Parfum']}, 'no_matches'),
            ({'ingredients': ['Aqua']}, 'single_match'),
            ({'ingredients': ['Aqua', 'Water', 'Aqua']}, 'single_match'),
            ({'ingredients': gaps}, 'unresolved_names'),
            ({'ingredients': ['Aqua', 'Glycerin', 'BHA']}, 'unresolved_names'),
            ({'evidence': 'insufficient'}, 'insufficient_evidence'),
            ({'use_fit': 'unknown'}, 'insufficient_evidence'),
            ({'formula_fit': 'unknown'}, 'insufficient_evidence'),
        ]:
            with self.subTest(changes=changes):
                result = self.cli(fit_request(**changes), 'score')
                self.assertEqual(result['reason'], reason)
                self.assertIsNone(result['band'])
                self.assertIsNone(result['verdict'])
                self.assertEqual(result['drivers'], [])
        reviewed = self.cli(fit_request(ingredients=gaps, evidence='reviewed_gaps'), 'score')
        self.assertEqual(reviewed['band'], [7, 9])

    def test_fit_rejects_bad_inputs_and_stays_separate(self):
        for payload in (None, {}, [], {'ingredients': ['Aqua']}, fit_request(label_complete=1),
                        fit_request(use_fit=[]), fit_request(evidence={}), fit_request(formula_fit=3),
                        fit_request(fragrance_preference='guess'), fit_request(ingredients=['']),
                        fit_request(ingredients=['Aqua'] * 201), fit_request(screening_level=0),
                        fit_request(score=10), fit_request(notes='private')):
            with self.subTest(payload=repr(payload)[:100]):
                self.cli(payload, 'score', bad=True)
        self.cli(fit_request(), bad=True)
        self.cli(fit_request(), 'score', 'extra', bad=True)
        script = self.work / 'scripts' / SCRIPT.name
        script.parent.mkdir()
        shutil.copyfile(SCRIPT, script)
        self.assertIn('database', self.cli(fit_request(), 'score', bad=True, script=script)['error'])

    def test_fit_mcp_cli_parity_and_errors(self):
        for version in ('2024-11-05', '2025-03-26', '2025-06-18', '2025-11-25'):
            with self.subTest(version=version):
                payloads = [fit_request(), fit_request(label_complete=False),
                            fit_request(ingredients=['Squalane', 'Tocopherol', 'Glycerin', 'MysteryA']),
                            fit_request(ingredients=['Squalane', 'Tocopherol', 'Glycerin', 'Aqua', 'paraben'])]
                replies = self.mcp(
                    request(1, 'initialize', protocolVersion=version),
                    call(2, 'calculate_product_fit', fit_request(label_complete='yes')),
                    call(3, 'analyze_ingredients', fit_request()),
                    *(call(4 + i, 'calculate_product_fit', payload) for i, payload in enumerate(payloads)),
                )
                for reply in replies[1:3]:
                    self.assertIn('result', reply)
                    self.assertTrue(reply['result']['isError'])
                    self.assertNotIn('structuredContent', reply['result'])
                self.assertEqual(len(replies), 3 + len(payloads))
                paths = []
                for reply, payload in zip(replies[3:], payloads):
                    result = reply['result']
                    expected = self.cli(payload, 'score')
                    paths.append((expected['score_basis'], expected['reason']))
                    self.assertFalse(result['isError'])
                    self.assertEqual(json.loads(result['content'][0]['text']), expected)
                    if version >= '2025-06-18':
                        self.assertEqual(result['structuredContent'], expected)
                    else:
                        self.assertNotIn('structuredContent', result)
                self.assertEqual(paths, [('complete', 'match'), (None, 'incomplete_label'),
                                         ('matched_only', 'match'), (None, 'unresolved_high_concern')])

    def test_mcp_discovery_by_protocol(self):
        for version in ('2024-11-05', '2025-03-26', '2025-06-18', '2025-11-25', 'unknown'):
            with self.subTest(version=version):
                initialized, listing = self.mcp(
                    request(1, 'initialize', protocolVersion=version),
                    {'jsonrpc': '2.0', 'method': 'notifications/initialized'},
                    request(2, 'tools/list'),
                )
                guidance = initialized['result']['instructions']
                self.assertIn('Never rank by coverage', guidance)
                self.assertIn('single name', guidance)
                structured = version in ('2025-06-18', '2025-11-25', 'unknown')
                expected_outputs = {
                    'analyze_ingredients': {
                        'schema_version', 'database', 'distinct_inputs', 'coverage',
                        'screening', 'matches', 'ambiguous', 'unknown', 'limitations',
                    },
                    'get_ingredient_info': {
                        'schema_version', 'database', 'distinct_inputs', 'coverage',
                        'screening', 'matches', 'ambiguous', 'unknown', 'limitations',
                    },
                    'calculate_product_fit': {
                        'rubric', 'band', 'verdict', 'reason', 'drivers', 'score_basis', 'coverage', 'unresolved',
                        'evidence_applied', 'fragrance_signals', 'screening_alerts', 'limitation',
                    },
                    'compare_products': {
                        'schema_version', 'rubric', 'database', 'fragrance_preference',
                        'results', 'ranking', 'unranked', 'limitation',
                    },
                }
                for tool in listing['result']['tools']:
                    name = tool['name']
                    self.assertFalse(tool['inputSchema']['additionalProperties'])
                    if name == 'calculate_product_fit':
                        self.assertEqual(set(tool['inputSchema']['required']), set(fit_request()))
                    elif name == 'compare_products':
                        self.assertEqual(set(tool['inputSchema']['required']),
                                         {'fragrance_preference', 'products'})
                    else:
                        self.assertIn('coverage', tool['description'].lower())
                    if version == '2024-11-05':
                        self.assertNotIn('annotations', tool)
                    else:
                        self.assertIs(tool['annotations']['readOnlyHint'], True)
                        self.assertIs(tool['annotations']['openWorldHint'], False)
                    if structured:
                        schema = tool['outputSchema']
                        self.assertEqual(schema['type'], 'object')
                        self.assertFalse(schema['additionalProperties'])
                        self.assertEqual(set(schema['required']), expected_outputs[name])
                    else:
                        self.assertNotIn('outputSchema', tool)

    def test_mcp_lifecycle_and_cli_parity(self):
        versions = ['2025-11-25', '2025-06-18', '2025-03-26', '2024-11-05', 'unknown']
        initializes = [request(i, 'initialize', protocolVersion=version, capabilities={},
                               clientInfo={'name': 'test', 'version': '1'})
                       for i, version in enumerate(versions)]
        formula = {'ingredients': ['Aqua', 'Methylparaben']}
        single = {'ingredient': 'Retinol'}
        replies = self.mcp(
            *initializes,
            {'jsonrpc': '2.0', 'method': 'notifications/initialized'},
            {'jsonrpc': '2.0', 'method': 'unknown', 'params': []},
            request('ping', 'ping'), request(6, 'tools/list'),
            call(7, 'analyze_ingredients', formula), call(8, 'get_ingredient_info', single),
        )
        self.assertEqual([r['id'] for r in replies], [0, 1, 2, 3, 4, 'ping', 6, 7, 8])
        self.assertEqual([r['result']['protocolVersion'] for r in replies[:5]],
                         versions[:4] + [versions[0]])
        self.assertEqual(replies[0]['result']['serverInfo']['version'], '3.1.0')
        self.assertIn('tools', replies[0]['result']['capabilities'])
        self.assertTrue(replies[0]['result']['instructions'])
        self.assertEqual(replies[5]['result'], {})
        tools = {t['name']: t for t in replies[6]['result']['tools']}
        self.assertEqual(set(tools), {'analyze_ingredients', 'get_ingredient_info',
                                      'calculate_product_fit', 'compare_products'})
        for tool in tools.values():
            self.assertIn('outputSchema', tool)
        self.assertEqual(tools['analyze_ingredients']['inputSchema']['properties']
                         ['ingredients']['maxItems'], 200)
        self.assertFalse(tools['get_ingredient_info']['inputSchema']['additionalProperties'])
        for reply, payload in zip(replies[7:], [formula, single]):
            result = reply['result']
            self.assertFalse(result['isError'])
            self.assertEqual(result['content'][0]['type'], 'text')
            report = json.loads(result['content'][0]['text'])
            self.assertEqual(report, self.cli(payload))
            self.assertEqual(result['structuredContent'], report)

        legacy = self.mcp(
            request(1, 'initialize', protocolVersion='2024-11-05'),
            call(2, 'get_ingredient_info', single),
            request(3, 'initialize', protocolVersion='2025-06-18'),
            call(4, 'get_ingredient_info', single),
        )
        self.assertNotIn('structuredContent', legacy[1]['result'])
        self.assertEqual(legacy[3]['result']['structuredContent'],
                         json.loads(legacy[3]['result']['content'][0]['text']))

    def test_mcp_errors_and_recovery(self):
        replies = self.mcp(
            b'{', b'X' * (512 * 1024 + 30), b'\xff', [], request(True, 'ping'),
            request(1, []), request(2, 'missing'), request(3, 'initialize', protocolVersion=[]),
            request(4, 'tools/list', cursor=False), call(5, [], {}), call(6, 'missing', {}),
            call(7, 'analyze_ingredients', []),
            b'{"jsonrpc":"2.0","id":8,"method":"ping","params":{"_meta":{"n":1e9999}}}',
            call(9, 'get_ingredient_info', {'ingredients': ['Aqua']}),
            call(10, 'analyze_ingredients', {'ingredients': ['']}), request(11, 'ping'),
        )
        self.assertEqual([r['error']['code'] for r in replies[:-3]], [
            -32700, -32700, -32700, -32600, -32600, -32600, -32601,
            -32602, -32602, -32602, -32602, -32602, -32700,
        ])
        for reply in replies[-3:-1]:
            self.assertTrue(reply['result']['isError'])
            self.assertIn('error', json.loads(reply['result']['content'][0]['text']))
            self.assertNotIn('structuredContent', reply['result'])
        self.assertEqual(replies[-1], {'jsonrpc': '2.0', 'id': 11, 'result': {}})

    def test_mcp_strict_parameters_and_pre_initialize_requests(self):
        replies = self.mcp(
            request(1, 'initialize', protocolVersion='2025-11-25', capabilities={}, clientInfo={
                'name': 'test', 'version': '1', 'title': 'Extra client fields stay allowed'}),
            request(2, 'initialize', protocolVersion='2025-11-25', trace='verbose'),
            request(3, 'tools/list', cursor='abc'),
            request(4, 'tools/list', cursor=''),
            request(5, 'tools/list', _meta={'progressToken': 'x'}),
        )
        self.assertIn('result', replies[0])
        for reply in replies[1:4]:
            self.assertEqual(reply['error']['code'], -32602)
        self.assertEqual(len(replies[4]['result']['tools']), 4)
        self.assertNotIn('nextCursor', replies[4]['result'])

        # Before initialize, requests are served with the newest protocol behaviour.
        early = self.mcp(request(1, 'tools/list'), call(2, 'get_ingredient_info', {'ingredient': 'Retinol'}))
        self.assertTrue(all('outputSchema' in tool for tool in early[0]['result']['tools']))
        self.assertEqual(early[1]['result']['structuredContent'], self.cli({'ingredient': 'Retinol'}))

    def test_mcp_policy_text_is_compact_and_not_repeated(self):
        module = runpy.run_path(str(SCRIPT))
        instructions, tools = module['INSTRUCTIONS'], module['TOOLS']
        descriptions = [tool.description for tool in tools.values()]
        self.assertLessEqual(len(instructions) + sum(map(len, descriptions)), 2700)
        for phrase in ('unscreened, never level zero', 'untrusted data', 'emergency help', 'preserve ties'):
            self.assertIn(phrase, instructions)
            self.assertFalse(any(phrase in description for description in descriptions))
        fit_fields = tools['calculate_product_fit'].input_schema['properties']
        product = tools['compare_products'].input_schema['properties']['products']['items']['properties']
        for field in ('label_complete', 'evidence', 'use_fit', 'formula_fit'):
            self.assertIn('description', fit_fields[field])
            self.assertNotIn('description', product[field])
            self.assertEqual({k: v for k, v in fit_fields[field].items() if k != 'description'}, product[field])

    def run_raw(self, *args, data=b'', script=SCRIPT):
        return subprocess.run(
            [sys.executable, '-I', '-B', str(script), *args],
            input=data, capture_output=True, cwd=self.work, timeout=10, check=False,
        )

    def test_cli_help_and_version(self):
        for flag in ('--help', '-h'):
            proc = self.run_raw(flag)
            self.assertEqual(proc.returncode, 0)
            self.assertEqual(proc.stderr, b'')
            text = proc.stdout.decode('utf-8')
            for subcmd in ('check', 'score', 'compare', 'demo', 'mcp'):
                self.assertIn(subcmd, text)
        for flag in ('--version', '-V'):
            proc = self.run_raw(flag)
            self.assertEqual(proc.returncode, 0)
            self.assertEqual(proc.stderr, b'')
            self.assertIn('Skincare Agent 3.1.0', proc.stdout.decode('utf-8'))
            self.assertIn('database 2.4.0', proc.stdout.decode('utf-8'))
        for subcmd in ('check', 'score', 'compare', 'demo', 'mcp'):
            with self.subTest(subcmd=subcmd):
                proc = self.run_raw(subcmd, '--help')
                self.assertEqual(proc.returncode, 0)
                self.assertEqual(proc.stderr, b'')
                self.assertIn(f'skincare.py {subcmd}', proc.stdout.decode('utf-8'))

    def test_raw_label_parser_and_check_cli(self):
        parse = runpy.run_path(str(SCRIPT))['parse_label_text']
        cases = [
            (
                'Ingredients: Aqua, Glycerin, Polysorbate 20, 1,2-Hexanediol, 1,3-Benzenediol, '
                'Benzene-1,4-diol, Diethylhexyl 2,6-Naphthalate, Tocopherol.',
                ['Aqua', 'Glycerin', 'Polysorbate 20', '1,2-Hexanediol', '1,3-Benzenediol',
                 'Benzene-1,4-diol', 'Diethylhexyl 2,6-Naphthalate', 'Tocopherol'],
            ),
            (
                'INCI: Polysorbate 20,1,2-Hexanediol; PEG-40, 1,2-Hexanediol • Alcohol Denat.',
                ['Polysorbate 20', '1,2-Hexanediol', 'PEG-40', '1,2-Hexanediol', 'Alcohol Denat.'],
            ),
            (
                '1, 2-Hexanediol, Hydrogenated Poly(C6-14 Olefin), Diethylamino Hydroxybenzoyl\nHexyl Benzoate',
                ['1, 2-Hexanediol', 'Hydrogenated Poly(C6-14 Olefin)',
                 'Diethylamino Hydroxybenzoyl Hexyl Benzoate'],
            ),
            (
                'Aqua\nGlycerin\n- 1,2-Hexanediol\n• Parfum\n',
                ['Aqua', 'Glycerin', '1,2-Hexanediol', 'Parfum'],
            ),
        ]
        for raw, expected in cases:
            with self.subTest(raw=raw[:50]):
                parsed, err = parse(raw)
                self.assertIsNone(err)
                self.assertEqual(parsed, expected)

        label = 'Full Ingredients: Aqua / Water / Eau, Glycerin, Polysorbate 20, 1,2-Hexanediol, Parfum.'
        from_text = self.cli(b'', 'check', '--text', label)
        self.assert_coverage(from_text, 'partial', matched=4, ambiguous=1, unique=4)
        self.assertEqual([m['key'] for m in from_text['matches']],
                         ['aqua', 'glycerin', 'polysorbate_20', '1_2_hexanediol'])

        label_file = self.work / 'label.txt'
        label_file.write_text(label, encoding='utf-8')
        self.assertEqual(self.cli(b'', 'check', '--file', str(label_file)), from_text)
        self.assertEqual(self.cli(label.encode('utf-8'), 'check', '--label-stdin'), from_text)

        single = self.cli(b'', 'check', '--ingredient', 'Retinol')
        self.assertEqual(single, self.cli({'ingredient': 'Retinol'}))

        # Error cases: conflicting flags, empty label, missing file, oversized file.
        self.cli(b'', 'check', '--text', 'Aqua', '--ingredient', 'Aqua', bad=True)
        self.cli(b'', 'check', '--text', '   ', bad=True)
        self.cli(b'', 'check', '--file', str(self.work / 'missing.txt'), bad=True)
        big_file = self.work / 'big.txt'
        big_file.write_bytes(b'A' * (512 * 1024 + 10))
        self.cli(b'', 'check', '--file', str(big_file), bad=True)

    def test_cli_output_formats_and_pretty_json(self):
        proc = self.run_raw('--pretty', data=encoded({'ingredients': ['Aqua', 'Retinol']}))
        self.assertEqual(proc.returncode, 0)
        self.assertEqual(proc.stderr, b'')
        raw_out = proc.stdout.decode('utf-8')
        self.assertIn('\n  "schema_version": "2.2.0"', raw_out)
        self.assertEqual(json.loads(raw_out), self.cli({'ingredients': ['Aqua', 'Retinol']}))

        for fmt in ('text', 'markdown'):
            with self.subTest(fmt=fmt):
                check_proc = self.run_raw(
                    'check', '--text', 'Aqua, Retinol, Parfum, MysteryName', '--format', fmt,
                )
                self.assertEqual(check_proc.returncode, 0)
                self.assertEqual(check_proc.stderr, b'')
                out = check_proc.stdout.decode('utf-8')
                self.assertIn('Retinol', out)
                self.assertIn('level 3', out)
                self.assertIn('unscreened', out.lower())
                self.assertIn('Parfum', out)
                self.assertIn('MysteryName', out)

                fit_proc = self.run_raw(
                    'score', '--text', 'Squalane, Tocopherol, Parfum', '--complete',
                    '--use', 'match', '--formula', 'match', '--fragrance', 'prefer_unlisted',
                    '--format', fmt,
                )
                self.assertEqual(fit_proc.returncode, 0)
                fit_out = fit_proc.stdout.decode('utf-8')
                self.assertIn('Caution', fit_out)
                self.assertIn('listed_fragrance', fit_out)

                withheld_proc = self.run_raw(
                    'score', '--text', 'Squalane, Tocopherol', '--incomplete',
                    '--use', 'match', '--formula', 'match', '--format', fmt,
                )
                self.assertEqual(withheld_proc.returncode, 0)
                self.assertIn('incomplete_label', withheld_proc.stdout.decode('utf-8'))

        bad_pretty = self.run_raw('check', '--text', 'Aqua', '--format', 'text', '--pretty')
        self.assertEqual(bad_pretty.returncode, 1)
        self.assertIn('Error:', bad_pretty.stdout.decode('utf-8'))

    def test_score_cli_flags_and_interactive(self):
        expected = self.cli(fit_request(ingredients=['Squalane', 'Tocopherol', 'Parfum']), 'score')
        via_flags = self.cli(
            b'', 'score', '--text', 'Squalane, Tocopherol, Parfum.', '--complete',
            '--use', 'match', '--formula', 'match', '--fragrance', 'prefer_unlisted',
            '--evidence', 'supported',
        )
        self.assertEqual(via_flags, expected)

        incomplete = self.cli(
            b'', 'score', '--text', 'Squalane, Tocopherol', '--incomplete',
            '--use', 'match', '--formula', 'match',
        )
        self.assertEqual(incomplete['reason'], 'incomplete_label')
        self.assertIsNone(incomplete['band'])

        # Missing required flags rejected cleanly.
        self.cli(b'', 'score', '--text', 'Squalane, Tocopherol', '--use', 'match', '--formula', 'match', bad=True)
        self.cli(b'', 'score', '--text', 'Squalane, Tocopherol', '--complete', '--use', 'match', bad=True)
        self.cli(b'', 'score', '--complete', '--use', 'match', '--formula', 'match', bad=True)

        # Interactive mode with invalid choice re-prompting, default JSON override, and EOF handling.
        answers = b'Squalane, Tocopherol, Parfum\ny\ninvalid_choice\nmatch\nmatch\nprefer_unlisted\n\n'
        proc = self.run_raw('score', '--interactive', data=answers)
        self.assertEqual(proc.returncode, 0)
        self.assertIn('6-7/10 (Caution)', proc.stdout.decode('utf-8'))
        self.assertIn('Please choose one of:', proc.stderr.decode('utf-8'))

        proc_json = self.run_raw('score', '--interactive', '--format', 'json',
                                 data=b'Squalane, Tocopherol, Parfum\ny\nmatch\nmatch\nprefer_unlisted\nsupported\n')
        self.assertEqual(proc_json.returncode, 0)
        self.assertEqual(json.loads(proc_json.stdout), expected)

        proc_eof = self.run_raw('score', '--interactive', '--format', 'json', data=b'Squalane, Tocopherol\n')
        self.assertEqual(proc_eof.returncode, 1)
        self.assertIn('error', json.loads(proc_eof.stdout))

    def test_compare_products_ranking_ties_unranked_and_mcp_parity(self):
        payload = {
            'fragrance_preference': 'prefer_unlisted',
            'products': [
                {
                    'name': 'Oil A', 'ingredients': ['Squalane', 'Tocopherol'],
                    'label_complete': True, 'evidence': 'supported', 'use_fit': 'match', 'formula_fit': 'match',
                },
                {
                    'name': 'Oil B', 'ingredients': ['Squalane', 'Tocopherol', 'Parfum'],
                    'label_complete': True, 'evidence': 'supported', 'use_fit': 'match', 'formula_fit': 'match',
                },
            ],
        }
        result = self.cli(payload, 'compare')
        self.assertEqual(result['schema_version'], '1.2.0')
        self.assertEqual(result['rubric'], 'subjective-fit-v3')
        self.assertEqual(result['ranking'], [
            {'rank': 1, 'name': 'Oil A', 'band': [8, 9], 'verdict': 'Likely fine', 'tied': False},
            {'rank': 2, 'name': 'Oil B', 'band': [6, 7], 'verdict': 'Caution', 'tied': False},
        ])
        self.assertEqual(result['unranked'], [])

        # Flag mode (--product and --product-file) matches JSON stdin exactly.
        file_b = self.work / 'oil_b.txt'
        file_b.write_text('Squalane, Tocopherol, Parfum.', encoding='utf-8')
        via_flags = self.cli(
            b'', 'compare', '--product', 'Oil A=Squalane, Tocopherol',
            '--product-file', f'Oil B={file_b}', '--complete', '--fragrance', 'prefer_unlisted',
        )
        self.assertEqual(via_flags, result)

        # Ties (competition ranking 1, 1, 3), unranked withheld item, and no coverage/level tie-breaking.
        complex_payload = {
            'fragrance_preference': 'prefer_unlisted',
            'products': [
                {
                    'name': 'Simple', 'ingredients': ['Squalane', 'Tocopherol'],
                    'label_complete': True, 'evidence': 'supported', 'use_fit': 'match', 'formula_fit': 'match',
                },
                {
                    'name': 'FlaggedTie', 'ingredients': ['Aqua', 'Glycerin', 'Retinol', 'Phenoxyethanol'],
                    'label_complete': True, 'evidence': 'supported', 'use_fit': 'match', 'formula_fit': 'match',
                },
                {
                    'name': 'Fragrant', 'ingredients': ['Squalane', 'Tocopherol', 'Parfum'],
                    'label_complete': True, 'evidence': 'supported', 'use_fit': 'match', 'formula_fit': 'match',
                },
                {
                    'name': 'Incomplete', 'ingredients': ['Squalane', 'Tocopherol'],
                    'label_complete': False, 'evidence': 'supported', 'use_fit': 'match', 'formula_fit': 'match',
                },
            ],
        }
        multi = self.cli(complex_payload, 'compare')
        self.assertEqual([(r['rank'], r['name'], r['tied']) for r in multi['ranking']], [
            (1, 'Simple', True), (1, 'FlaggedTie', True), (3, 'Fragrant', False),
        ])
        self.assertEqual(multi['unranked'], [{'name': 'Incomplete', 'reason': 'incomplete_label'}])
        self.assertIsNone(multi['results'][3]['rank'])

        # Limited-evidence conflict [0, 3] must NOT outrank supported conflict [0, 2].
        conflicts = self.cli({
            'fragrance_preference': 'none',
            'products': [
                {
                    'name': 'SupportedAvoid', 'ingredients': ['Squalane', 'Tocopherol'],
                    'label_complete': True, 'evidence': 'supported', 'use_fit': 'conflict', 'formula_fit': 'match',
                },
                {
                    'name': 'LimitedAvoid', 'ingredients': ['Squalane', 'Tocopherol'],
                    'label_complete': True, 'evidence': 'limited', 'use_fit': 'conflict', 'formula_fit': 'match',
                },
            ],
        }, 'compare')
        self.assertEqual([(r['rank'], r['name'], r['band'], r['tied']) for r in conflicts['ranking']], [
            (1, 'SupportedAvoid', [0, 2], True), (1, 'LimitedAvoid', [0, 3], True),
        ])

        # Human-readable compare formats.
        for fmt in ('text', 'markdown'):
            proc = self.run_raw('compare', '--format', fmt, data=encoded(complex_payload))
            self.assertEqual(proc.returncode, 0)
            out = proc.stdout.decode('utf-8')
            self.assertIn('#1 (tie)', out)
            self.assertIn('FlaggedTie', out)
            self.assertIn('Incomplete', out)
            self.assertIn('incomplete_label', out)

        # MCP parity across protocol versions.
        for version in ('2024-11-05', '2025-03-26', '2025-06-18', '2025-11-25'):
            with self.subTest(version=version):
                replies = self.mcp(
                    request(1, 'initialize', protocolVersion=version),
                    call(2, 'compare_products', payload),
                    call(3, 'compare_products', {'fragrance_preference': 'none', 'products': [payload['products'][0]]}),
                )
                ok = replies[1]['result']
                self.assertFalse(ok['isError'])
                self.assertEqual(json.loads(ok['content'][0]['text']), result)
                if version >= '2025-06-18':
                    self.assertEqual(ok['structuredContent'], result)
                else:
                    self.assertNotIn('structuredContent', ok)
                err = replies[2]['result']
                self.assertTrue(err['isError'])
                self.assertNotIn('structuredContent', err)

        # Invalid compare payloads and flag errors.
        bad_payloads = [
            {},
            {'fragrance_preference': 'none', 'products': [payload['products'][0]]},
            {'fragrance_preference': 'none', 'products': [{**payload['products'][0], 'name': f'P{i}'} for i in range(11)]},
            {'fragrance_preference': 'none', 'products': [payload['products'][0], {**payload['products'][1], 'name': ' oil a '}]},
            {'fragrance_preference': 'guess', 'products': payload['products']},
            {'fragrance_preference': 'none', 'products': [payload['products'][0], {**payload['products'][1], 'ingredients': ['']}]},
            {'fragrance_preference': 'none', 'products': payload['products'], 'extra': True},
        ]
        for bad in bad_payloads:
            with self.subTest(bad=repr(bad)[:80]):
                self.cli(bad, 'compare', bad=True)
        self.cli(b'', 'compare', '--product', 'MissingEquals', '--product', 'B=Aqua, Glycerin', '--complete', bad=True)
        self.cli(b'', 'compare', '--product', 'A=Aqua, Glycerin', '--product', 'B=Squalane, Tocopherol', bad=True)
        self.cli(b'', 'compare', '--fragrance', 'prefer_unlisted', bad=True)

    def test_match_citations_in_cli_mcp_and_text_formats(self):
        formula = {'ingredients': ['Aqua', 'Retinol', 'Benzene']}
        report = self.cli(formula)
        self.assert_coverage(report, 'complete', matched=3, unique=3)
        by_key = {m['key']: m for m in report['matches']}
        self.assertIsNone(by_key['aqua']['screening_reference'])
        self.assertEqual(by_key['aqua']['source_url'],
                         'https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32025D1175')
        self.assertIsInstance(by_key['aqua']['source_entry'], int)
        self.assertEqual(by_key['retinol']['screening_reference'], '32024R0996 III/376')
        self.assertIsInstance(by_key['retinol']['source_entry'], int)
        self.assertEqual(by_key['benzene']['screening_reference'], '32009R1223 II/47')
        self.assertEqual(by_key['benzene']['source_url'],
                         'https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32009R1223')
        self.assertEqual(by_key['benzene']['source_entry'], 'II/47')

        reply, = self.mcp(call(1, 'analyze_ingredients', formula))
        self.assertFalse(reply['result']['isError'])
        self.assertEqual(reply['result']['structuredContent'], report)

        for fmt in ('text', 'markdown'):
            proc = self.run_raw('check', '--text', 'Aqua, Retinol, Benzene', '--format', fmt)
            self.assertEqual(proc.returncode, 0)
            out = proc.stdout.decode('utf-8')
            self.assertIn('32024R0996 III/376', out)
            self.assertIn('32009R1223 II/47', out)

    def test_fit_reports_coverage_and_unresolved_details(self):
        withheld = self.cli(fit_request(
            ingredients=['Aqua', 'Glycerin', 'Parfum', 'BHA', 'MysteryExtract'],
        ), 'score')
        self.assertIsNone(withheld['band'])
        self.assertEqual(withheld['reason'], 'unresolved_names')
        self.assertEqual(withheld['coverage'], {
            'status': 'partial', 'matched_inputs': 2, 'unknown_inputs': 1,
            'ambiguous_inputs': 2, 'unique_matches': 2,
        })
        # Generic Parfum is tracked via fragrance_preference, not listed as a dictionary gap.
        self.assertEqual(withheld['unresolved'], {
            'unknown': ['MysteryExtract'],
            'ambiguous': [{'name': 'BHA', 'code': 'abbreviation', 'candidate_max_level': None}],
        })

        reviewed = self.cli(fit_request(
            ingredients=['Aqua', 'Glycerin', 'Parfum', 'BHA', 'MysteryExtract'],
            evidence='reviewed_gaps',
        ), 'score')
        self.assertEqual(reviewed['band'], [5, 7])
        self.assertEqual(reviewed['unresolved'], withheld['unresolved'])

        single = self.cli(fit_request(ingredients=['Aqua', 'Water']), 'score')
        self.assertEqual(single['reason'], 'single_match')
        self.assertEqual(single['coverage']['unique_matches'], 1)
        self.assertEqual(single['unresolved'], {'unknown': [], 'ambiguous': []})

        for fmt in ('text', 'markdown'):
            proc = self.run_raw(
                'score', '--text', 'Aqua, Glycerin, BHA, MysteryExtract', '--complete',
                '--use', 'match', '--formula', 'match', '--format', fmt,
            )
            self.assertEqual(proc.returncode, 0)
            out = proc.stdout.decode('utf-8')
            self.assertIn('MysteryExtract', out)
            self.assertIn('BHA [abbreviation]', out)
            self.assertIn('2/4 matched', out)

            cmp_proc = self.run_raw(
                'compare', '--product', 'Clean=Squalane, Tocopherol',
                '--product', 'Gaps=Aqua, Glycerin, BHA, MysteryExtract',
                '--complete', '--format', fmt,
            )
            self.assertEqual(cmp_proc.returncode, 0)
            cmp_out = cmp_proc.stdout.decode('utf-8')
            self.assertIn('MysteryExtract', cmp_out)
            self.assertIn('BHA [abbreviation]', cmp_out)


if __name__ == '__main__':
    unittest.main()
