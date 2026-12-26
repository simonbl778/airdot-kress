#!/usr/bin/env python3
"""Review changed source files without printing matched credential values."""
import argparse
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
PATTERNS = {
    'private-key': re.compile(r'-----BEGIN (?:OPENSSH |RSA |EC |DSA )?PRIVATE KEY-----'),
    'github-credential': re.compile(r'\b(?:gh[pousr]_[A-Za-z0-9]{25,}|github_pat_[A-Za-z0-9_]{25,})'),
    'jwt': re.compile(r'\beyJ[A-Za-z0-9_-]{12,}\.[A-Za-z0-9_-]{12,}\.[A-Za-z0-9_-]{12,}'),
    'url-credentials': re.compile(r'''(?i)\b(?:https?|mqtts?|rtsps?)://[^\s/"']+:[^\s/@"']+@'''),
}


def git(*args):
    return subprocess.check_output(['git', '-C', str(ROOT), *args])


def check(staged=False, all_tracked=False):
    args = ['ls-files', '-z'] if all_tracked else ['diff', '--name-only', '--diff-filter=ACMR', '-z']
    if not all_tracked:
        args += ['--cached'] if staged else ['HEAD']
    paths = [p for p in git(*args).decode().split('\0') if p]
    errors = []
    for path in paths:
        parts = Path(path).parts
        if (Path(path).name in {'secrets.yaml', '.env', 'ha_token', 'hosts.yml'}
                or any(p in {'.storage', '.esphome', '.venv', 'node_modules'} for p in parts)
                or Path(path).suffix.lower() in {'.bin', '.elf', '.jpg', '.jpeg'}):
            errors.append((path, 'runtime-secret-or-binary-artifact'))
            continue
        try:
            if staged or all_tracked:
                if not git('ls-files', '-s', '--', path).decode().startswith(('100644 ', '100755 ')):
                    errors.append((path, 'nonregular-file'))
                    continue
                raw = git('show', ':' + path)
            else:
                if (ROOT / path).is_symlink():
                    errors.append((path, 'symlink'))
                    continue
                raw = (ROOT / path).read_bytes()
            text = raw.decode('utf-8')
        except UnicodeDecodeError:
            # Existing vendor display placeholder and enclosure CAD, not runtime exports.
            vendor_resource = path in {
                'banner.webp', 'design/AirDot_back.stl',
                'design/AirDot_button.stl', 'design/AirDot_front.stl',
            }
            if not (all_tracked and vendor_resource):
                errors.append((path, 'binary-file-needs-review'))
            continue
        for name, pattern in PATTERNS.items():
            if pattern.search(text):
                errors.append((path, name))
        assignment = re.compile(r'''(?im)^\s*(?:password|passwd|api_key|access_token|auth_token)\s*:\s*["']?([^\n"']+)''')
        for match in assignment.finditer(text):
            value = match.group(1).strip()
            if value and not any(s in value for s in ('${', '!secret', 'YOUR_', 'DEIN_', '<REDACTED>', '#')):
                errors.append((path, 'literal-credential'))
    for path, rule in errors:
        print('BLOCKED', path + ':', rule)
    if not errors:
        print('OK:', len(paths), 'changed source files checked; no detected credentials or runtime artifacts.')
    return int(bool(errors))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--staged', action='store_true')
    parser.add_argument('--all-tracked', action='store_true')
    args = parser.parse_args()
    raise SystemExit(check(args.staged, args.all_tracked))
