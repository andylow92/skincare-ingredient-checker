import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
INSTALL = ROOT / 'scripts' / 'install.py'
NAME = 'skincare-agent'


class InstallerTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix='skill home ')
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.env = {**os.environ, 'HOME': str(self.home), 'USERPROFILE': str(self.home),
                    'HERMES_HOME': str(self.home / 'selected profile')}

    def invoke(self, *args, script=INSTALL, bad=False):
        result = subprocess.run([sys.executable, '-I', '-S', '-B', str(script), *args],
                                cwd=self.home, env=self.env, capture_output=True, text=True, timeout=20)
        self.assertEqual(result.returncode == 0, not bad, result.stderr or result.stdout)
        if bad:
            self.assertNotIn('Traceback', result.stderr)
            self.assertNotIn(' ready.', result.stdout)
        elif 'uninstall' not in args:
            self.assertIn('Matched 2 of 3 names.', result.stdout)
            self.assertIn('Example fit: 6-7/10 (Caution)', result.stdout)
        return result

    def test_install_verify_update_and_remove_for_each_host(self):
        workspace = self.home / 'my workspace'
        workspace.mkdir()
        for host, parent in [('codex', '.agents'), ('claude', '.claude'),
                             ('hermes', 'selected profile'), ('openclaw', 'my workspace')]:
            with self.subTest(host=host):
                options = ['--workspace', str(workspace)] if host == 'openclaw' else []
                target = self.home / parent / 'skills' / NAME
                self.invoke(host, *options)
                self.assertIn('Already installed', self.invoke(host, *options).stdout)
                self.invoke(host, 'verify', *options)
                self.invoke(host, 'update', *options)
                self.assertEqual((target / 'SKILL.md').read_bytes(), (ROOT / 'SKILL.md').read_bytes())
                self.assertFalse((target / '.git').exists())
                self.assertFalse((target / 'tests').exists())
                checker = target / 'scripts' / 'skincare.py'
                report = json.loads(subprocess.check_output(
                    [sys.executable, '-I', '-S', '-B', str(checker)], cwd=self.home,
                    input=b'{"ingredients":["Squalane","Tocopherol"]}', env=self.env, timeout=10))
                self.assertEqual(report['coverage']['matched_inputs'], 2)
                self.assertIsNone(report['screening']['highest_level'])
                payload = {'ingredients': ['Squalane', 'Tocopherol', 'Parfum'],
                           'label_complete': True, 'evidence': 'supported', 'use_fit': 'match',
                           'formula_fit': 'match', 'fragrance_preference': 'prefer_unlisted'}
                score = json.loads(subprocess.check_output(
                    [sys.executable, '-I', '-S', '-B', str(checker), 'score'], cwd=self.home,
                    input=json.dumps(payload).encode(), env=self.env, timeout=10))
                self.assertEqual((score['band'], score['verdict']), ([6, 7], 'Caution'))
                sibling = target.parent / 'unrelated'
                sibling.write_text('keep')
                self.invoke(host, 'uninstall', *options)
                self.assertFalse(target.exists())
                self.assertEqual(sibling.read_text(), 'keep')
        self.assertFalse((self.home / '.hermes').exists())

    def test_unmanaged_and_modified_directories_stay_intact(self):
        target = self.home / '.agents' / 'skills' / NAME
        target.mkdir(parents=True)
        self.invoke('codex', bad=True)
        target.rmdir()
        self.invoke('codex')
        for name in ('notes.txt', 'README.md', 'scripts/skincare.py'):
            path = target / name
            original = path.read_bytes() if path.exists() else None
            path.write_bytes(b'local edits')
            for action in ('install', 'verify', 'update', 'uninstall'):
                self.invoke('codex', action, bad=True)
                self.assertEqual(path.read_bytes(), b'local edits')
            if original is None:
                path.unlink()
            else:
                path.write_bytes(original)

    def test_only_explicit_reviewed_updates_replace_working_copy(self):
        self.invoke('hermes')
        target = self.home / 'selected profile' / 'skills' / NAME
        source = self.home / 'another release'
        shutil.copytree(target, source)
        installer = source / 'scripts' / 'install.py'
        (source / 'README.md').write_bytes(b'new release notes')
        self.invoke('hermes', script=installer, bad=True)
        self.invoke('hermes', 'verify', script=installer, bad=True)
        self.invoke('hermes', 'update', script=installer)
        self.assertEqual((target / 'README.md').read_bytes(), b'new release notes')
        (source / 'assets' / 'ingredients.json').write_bytes(b'{}')
        self.invoke('hermes', 'update', script=installer, bad=True)
        self.assertEqual((target / 'assets' / 'ingredients.json').read_bytes(),
                         (ROOT / 'assets' / 'ingredients.json').read_bytes())
        self.invoke('hermes', 'update')
        self.invoke('hermes', 'verify')

    @unittest.skipIf(os.name == 'nt', 'Creating symlinks requires privileges on Windows')
    def test_symlinks_and_ambiguous_destinations_are_rejected(self):
        self.invoke('openclaw', bad=True)
        self.invoke('openclaw', '--workspace', '.', bad=True)
        self.invoke('claude', '--workspace', str(self.home), bad=True)
        outside = self.home / 'unrelated'
        outside.mkdir()
        (self.home / '.agents').symlink_to(outside, target_is_directory=True)
        self.invoke('codex', bad=True)
        self.assertEqual(list(outside.iterdir()), [])
        self.invoke('claude')
        target = self.home / '.claude' / 'skills' / NAME
        (target / 'alias').symlink_to(outside, target_is_directory=True)
        self.invoke('claude', 'uninstall', bad=True)
        self.assertTrue(target.is_dir())
        self.assertTrue(outside.is_dir())
