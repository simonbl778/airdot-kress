"""A release report is a review aid; all mutations remain outside this tool."""
import importlib.util
import json
from pathlib import Path
from unittest import mock
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('upstream_check', ROOT / 'tools/check_upstream.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class UpstreamTests(unittest.TestCase):
    def setUp(self):
        self.config = json.loads((ROOT / 'kress/upstream.json').read_text())

    def test_new_release_highlights_our_paths_without_approving_merge(self):
        report = module.review(self.config,
            {'tag_name': 'v1.5.12', 'body': 'New local sensor API'},
            {'status': 'ahead', 'total_commits': 1, 'files': [
                {'filename': 'includes/airdot/setup/setup_settings.h'}, {'filename': 'README.md'}]})
        self.assertEqual(report['protected_paths_touched'], ['includes/airdot/setup/setup_settings.h'])
        self.assertEqual(report['decision'], 'manual_review_required')
        self.assertFalse(report['merged'] or report['device_updated'])

    def test_same_release_is_identified_without_update(self):
        report = module.review(self.config, {'tag_name': 'v1.5.11'}, {'status': 'identical'})
        self.assertEqual(report['decision'], 'same_release')
        self.assertFalse(report['merged'] or report['device_updated'])

    def test_prerelease_and_missing_version_are_rejected(self):
        for release in ({}, {'tag_name': 'v1.6.0-beta', 'prerelease': True}, {'tag_name': 'draft', 'draft': True}):
            with self.assertRaises(ValueError):
                module.review(self.config, release, {})

    def test_large_comparison_does_not_claim_completeness(self):
        report = module.review(self.config, {'tag_name': 'v2.0'}, {'total_commits': 251})
        self.assertTrue(report['may_be_truncated'])

    def test_manual_check_only_reads_official_release_comparison_and_local_diff(self):
        with mock.patch.object(module, 'get_json', side_effect=[{'tag_name': 'v1.5.12'}, {'status': 'ahead'}]) as get:
            with mock.patch.object(module.subprocess, 'run', return_value=mock.Mock(stdout='README.md\n')) as run:
                report = module.check()
        self.assertEqual(get.call_args_list[0].args, (module.API + '/releases/latest',))
        self.assertEqual(get.call_args_list[1].args,
            (module.API + '/compare/' + self.config['base_commit'] + '...v1.5.12',))
        self.assertEqual(run.call_args.args[0],
            ['git', '-C', str(ROOT), 'diff', '--name-only', self.config['base_commit'], '--'])
        self.assertFalse(report['merged'] or report['device_updated'])
