import unittest
from unittest.mock import patch

from wsl import with_stable_ci


class StableEvidence(unittest.TestCase):
    def test_explicit_run_is_preserved(self):
        manifest = {'ci_run': 72}
        self.assertIs(with_stable_ci(manifest), manifest)

    @patch('wsl.local.run')
    @patch('wsl.local.api')
    def test_refuses_stable_with_different_tree(self, api, run):
        source, stable = 'a' * 40, 'b' * 40
        run.side_effect = [b'https://github.com/fdm91/xtrapec-server.git', b'', stable.encode(), b'']
        api.side_effect = [
            {'protected': True, 'commit': {'sha': stable}},
            {'tree': {'sha': 'c' * 40}},
            {'tree': {'sha': 'd' * 40}},
        ]
        with self.assertRaisesRegex(ValueError, 'has not been integrated'):
            with_stable_ci({'commit': source})

    @patch('wsl.local.run')
    @patch('wsl.local.api')
    def test_resolves_successful_run_for_exact_stable(self, api, run):
        source, stable = 'a' * 40, 'b' * 40
        run.side_effect = [b'https://github.com/fdm91/xtrapec-server.git', b'', stable.encode(), b'']
        tree = {'tree': {'sha': 'c' * 40}}
        api.side_effect = [
            {'protected': True, 'commit': {'sha': stable}}, tree, tree,
            {'workflow_runs': [{'head_sha': source, 'conclusion': 'success', 'id': 8},
                               {'head_sha': stable, 'conclusion': 'success', 'id': 10}]},
        ]
        self.assertEqual(with_stable_ci({'commit': source}),
                         {'commit': source, 'ci_commit': stable, 'ci_run': 10})
