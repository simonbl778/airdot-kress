#!/usr/bin/env python3
"""Manually compare the official release; never fetch Git refs, merge or flash."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import urllib.error
import urllib.parse
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
API = 'https://api.github.com/repos/sensy-one/AirDot'


def get_json(url):
    request = urllib.request.Request(url, headers={
        'Accept': 'application/vnd.github+json', 'User-Agent': 'AirDot-Kress-manual-review'})
    with urllib.request.urlopen(request, timeout=20) as response:
        raw = response.read(2 * 1024 * 1024 + 1)
    if len(raw) > 2 * 1024 * 1024:
        raise ValueError('Herstellerantwort zu groß; gezielt auf GitHub prüfen.')
    return json.loads(raw)


def review(config, release, comparison):
    tag = release.get('tag_name')
    if not isinstance(tag, str) or not tag or release.get('draft') or release.get('prerelease'):
        raise ValueError('Keine eindeutige stabile Hersteller-Version erhalten.')
    files = sorted({entry['filename'] for entry in comparison.get('files', [])})
    total = comparison.get('total_commits', 0)
    protected = set(config['protected_paths'])
    return {
        'checked_utc': datetime.now(timezone.utc).isoformat(),
        'base_tag': config['base_tag'], 'base_commit': config['base_commit'],
        'custom_version': config['custom_version'],
        'latest_tag': tag, 'published_at': release.get('published_at'),
        'release_url': 'https://github.com/sensy-one/AirDot/releases/tag/' + urllib.parse.quote(tag, safe=''),
        'release_notes': release.get('body') or '',
        'comparison_status': comparison.get('status'), 'total_commits': total,
        'changed_files': files, 'protected_paths_touched': sorted(protected.intersection(files)),
        'may_be_truncated': len(files) >= 300 or total > 250,
        'decision': 'manual_review_required' if tag != config['base_tag'] else 'same_release',
        'merged': False, 'device_updated': False,
    }


def check():
    config = json.loads((ROOT / 'kress/upstream.json').read_text())
    if config['repository'] != 'sensy-one/AirDot':
        raise ValueError('Unerwartete Herstellerquelle; Konfiguration prüfen.')
    release = get_json(API + '/releases/latest')
    tag = release.get('tag_name')
    if not isinstance(tag, str) or not tag:
        raise ValueError('Hersteller-Version fehlt.')
    comparison = get_json(API + '/compare/' + config['base_commit'] + '...' + urllib.parse.quote(tag, safe=''))
    result = review(config, release, comparison)
    # Read-only: show local changes as extra review context; do not alter any ref.
    local = subprocess.run(['git', '-C', str(ROOT), 'diff', '--name-only', config['base_commit'], '--'],
                           capture_output=True, text=True, check=True)
    result['local_changed_files'] = sorted(local.stdout.splitlines())
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--json', action='store_true', help='Print a report, without writing a file')
    args = parser.parse_args()
    try:
        result = check()
    except urllib.error.HTTPError as error:
        parser.exit(1, 'Herstellerprüfung fehlgeschlagen: HTTP ' + str(error.code) + '\n')
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
        parser.exit(1, 'Herstellerprüfung fehlgeschlagen: ' + type(error).__name__ + '\n')
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print('Eigene Basis:', result['base_tag'], '| Eigener Stand:', result['custom_version'])
        print('Offiziell aktuell:', result['latest_tag'], '|', result['release_url'])
        print('Geänderte Hersteller-Dateien:', len(result['changed_files']))
        print('Berührte eigene/geschützte Bereiche:', ', '.join(result['protected_paths_touched']) or 'keine direkten Überschneidungen')
        if result['may_be_truncated']:
            print('Großer Vergleich: Dateiliste auf GitHub ergänzend prüfen.')
        print('Entscheidung:', result['decision'], '| kein Merge, Firmwaredownload oder Geräteupdate ausgeführt.')
        print(result['release_notes'])
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
