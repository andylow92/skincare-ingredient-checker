"""Manage a local copy of this skill without touching agent config or credentials."""

import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path


SOURCE = Path(__file__).resolve().parents[1]
NAME = 'skincare-agent'
MARKER = '.skincare-install.json'
FILES = (
    'DATA.md', 'LICENSE', 'README.md', 'SECURITY.md', 'SKILL.md',
    'assets/ingredients.json', 'scripts/skincare.py',
    'scripts/install.py', 'scripts/build_snapshot.py', 'references/integration.md',
)


def location(agent, workspace):
    if agent == 'openclaw':
        if workspace is None or not workspace.is_dir() or not workspace.is_absolute():
            raise ValueError('OpenClaw needs an existing absolute workspace path.')
        parent = workspace
    else:
        if workspace is not None:
            raise ValueError('Only OpenClaw accepts a workspace path.')
        home = Path.home()
        parent = {
            'codex': home / '.agents', 'claude': home / '.claude',
            'hermes': Path(os.environ.get('HERMES_HOME') or home / '.hermes'),
        }[agent]
    if not parent.is_absolute() or '..' in parent.parts:
        raise ValueError('Use an absolute, normalized profile or workspace directory.')
    target = parent / 'skills' / NAME
    if any(p.is_symlink() for p in (target, *target.parents)):
        raise ValueError('Refusing a linked install path. Choose a real directory.')
    if target == SOURCE or target in SOURCE.parents or SOURCE in target.parents:
        raise ValueError('Run the installer from a separate checkout outside the target.')
    return target


def bundle(folder):
    contents = {}
    for name in FILES:
        entry = folder / name
        if (not entry.is_file() or entry.is_symlink()
                or any((folder / p).is_symlink() for p in Path(name).parents)):
            raise ValueError(f'Missing or linked package member: {name}')
        contents[name] = entry.read_bytes()
    return contents


def manifest(contents):
    checksums = {name: hashlib.sha256(data).hexdigest() for name, data in contents.items()}
    return json.dumps(checksums, sort_keys=True).encode('ascii')


def check_owned(folder):
    expected = set(FILES) | {MARKER}
    expected.update(p.as_posix() for name in FILES for p in Path(name).parents if str(p) != '.')
    if not folder.is_dir() or not (folder / MARKER).is_file():
        raise ValueError('Another installation exists. Move it aside manually first.')
    pending = [folder]
    while pending:
        for entry in pending.pop().iterdir():
            if entry.is_symlink() or entry.relative_to(folder).as_posix() not in expected:
                raise ValueError('Linked or extra files found. Back up the installation first.')
            if entry.is_dir():
                pending.append(entry)
    recorded = (folder / MARKER).read_bytes()
    if recorded != manifest(bundle(folder)):
        raise ValueError('Local changes found. Back up the installation first.')
    return recorded


def verify(folder):
    probe = subprocess.run([sys.executable, '-I', '-S', '-B', str(folder / 'scripts/skincare.py'), 'demo'],
                           cwd=folder, capture_output=True, text=True, timeout=15, check=False)
    if probe.returncode or 'Matched 2 of 3 names.' not in probe.stdout:
        raise ValueError('Local check failed. Use an intact, trusted release.')
    return probe.stdout.strip()


def manage(target, action):
    exists = target.exists()
    if not exists and action != 'install':
        raise ValueError('No installation found at the selected destination.')
    recorded = check_owned(target) if exists else None
    if action == 'verify' and recorded != manifest(bundle(SOURCE)):
        raise ValueError('The installed copy differs from this release. Review before updating.')
    if action == 'verify':
        print(verify(target))
        return
    contents = {} if action == 'uninstall' else bundle(SOURCE)
    if action == 'install' and exists:
        if recorded != manifest(contents):
            raise ValueError('A different release is installed. Use update explicitly.')
        print(verify(target))
        print(f'Already installed: {target}')
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    # Stage on the same filesystem. Only replace a complete, unmodified managed copy.
    with tempfile.TemporaryDirectory(prefix='.skincare-', dir=target.parent) as tmp:
        staged, old = Path(tmp) / 'new', Path(tmp) / 'old'
        if contents:
            for name, data in contents.items():
                path = staged / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)
            (staged / MARKER).write_bytes(manifest(contents))
            check_owned(staged)
            verify(staged)
        if exists:
            if check_owned(target) != recorded:
                raise ValueError('The installation changed during setup. Try again.')
            target.rename(old)
        if action == 'uninstall':
            print(f'Removed managed copy: {target}')
            return
        try:
            staged.rename(target)
            try:
                check_owned(target)
                result = verify(target)
            except BaseException:
                target.rename(staged)
                raise
        except BaseException:
            if exists:
                old.rename(target)
            raise
    print(result)
    print(f'Installed: {target}\nStart a fresh agent session to discover the skill.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('agent', choices=('codex', 'claude', 'hermes', 'openclaw'))
    parser.add_argument('action', nargs='?', default='install',
                        choices=('install', 'verify', 'update', 'uninstall'))
    parser.add_argument('--workspace', type=Path, help='Absolute OpenClaw workspace path')
    args = parser.parse_args()
    if sys.version_info < (3, 10):
        parser.error('Python 3.10 or later is required.')
    try:
        manage(location(args.agent, args.workspace), args.action)
    except (OSError, ValueError, subprocess.TimeoutExpired) as error:
        parser.exit(1, f'Skincare Agent: {error}\n')


if __name__ == '__main__':
    main()
