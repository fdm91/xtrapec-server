import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import prepare as p

REV = 'a' * 40
DIGESTS = {part: 'sha256:' + hashlib.sha256(part.encode()).hexdigest() for part in p.PARTS}


def template(external):
    start = ('name: xtrapec\nx-backend-env: &backend-env\n'
             '  UPDATE_IMAGE_NAMESPACE: ${UPDATE_IMAGE_NAMESPACE:-${XTRAPEC_IMAGE_NAMESPACE}}\n'
             '  UPDATE_AUTO_CHECK: ${UPDATE_AUTO_CHECK:-true}\n'
             '  UPDATE_CHANNEL: ${UPDATE_CHANNEL:-latest}\n'
             '  POSTGRES_DB: ${POSTGRES_DB:?}\n  POSTGRES_USER: ${POSTGRES_USER:?}\n'
             'services:\n')
    if not external:
        start += '  db:\n    image: ${XTRAPEC_POSTGRES_IMAGE:?exact}\n    networks: [appnet]\n'
    for name in ('migrate', 'api', 'worker', 'web'):
        part = 'WEB' if name == 'web' else 'API'
        start += f'  {name}:\n    image: ${{XTRAPEC_{part}_IMAGE:?exact}}\n'
        if name in ('api', 'worker'):
            start += '    depends_on:\n      migrate: { condition: service_completed_successfully }\n'
        if name == 'web':
            start += '    ports:\n      - "127.0.0.1:${APP_HTTP_PORT:-8088}:8080"\n    depends_on:\n      api: { condition: service_healthy }\n'
        start += '    networks: [appnet]\n'
    return start + 'networks:\n  appnet:\nvolumes:\n  mail_data:\n'


class PrepareTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def inventory(self):
        directory = self.root / 'evidence'
        directory.mkdir()
        (directory / 'a').write_bytes(b'original')
        (directory / 'SHA256SUMS.txt').write_text(p.file_sha(directory / 'a') + '  ./a\n')
        return directory

    def metadata(self):
        stage = self.root / 'stage'
        stage.mkdir()
        identities = {}
        for part in p.PARTS:
            diff = 'sha256:' + hashlib.sha256(part.encode()).hexdigest()
            config = {'os': 'linux', 'architecture': 'amd64', 'rootfs': {'diff_ids': [diff]},
                      'config': {'Labels': {'org.opencontainers.image.revision': REV,
                                            'org.opencontainers.image.version': p.VERSION}}}
            cp = stage / f'{part}.config.json'
            cp.write_text(json.dumps(config))
            digest = 'sha256:' + p.file_sha(cp)
            manifest = {'schemaVersion': 2, 'mediaType': 'application/vnd.oci.image.manifest.v1+json',
                        'config': {'digest': digest, 'size': cp.stat().st_size},
                        'layers': [{'digest': diff, 'size': 100}]}
            (stage / f'{part}.manifest.json').write_text(json.dumps(manifest))
            identities[part] = {'config_digest': digest, 'revision': REV, 'version': p.VERSION, 'diff_ids': [diff]}
        return stage, identities

    def test_inventory(self):
        d = self.inventory()
        self.assertEqual(p.verify_inventory(d), p.file_sha(d / 'SHA256SUMS.txt'))

    def test_tamper(self):
        d = self.inventory(); (d / 'a').write_bytes(b'tampered')
        with self.assertRaises(ValueError): p.verify_inventory(d)

    def test_extra(self):
        d = self.inventory(); (d / 'extra').touch()
        with self.assertRaises(ValueError): p.verify_inventory(d)

    def test_duplicate(self):
        d = self.inventory(); f = d / 'SHA256SUMS.txt'; f.write_text(f.read_text() * 2)
        with self.assertRaises(ValueError): p.verify_inventory(d)

    def test_traversal(self):
        d = self.inventory(); f = d / 'SHA256SUMS.txt'; f.write_text(f.read_text().replace('./a', '../a'))
        with self.assertRaises(ValueError): p.verify_inventory(d)

    def test_symlink(self):
        d = self.inventory(); (d / 'link').symlink_to(d / 'a')
        with self.assertRaises(ValueError): p.verify_inventory(d)

    def test_json_duplicate(self):
        f = self.root / 'duplicate.json'; f.write_text('{"a":1,"a":2}')
        with self.assertRaises(ValueError): p.json_file(f)

    def test_status(self):
        f = self.root / 'status'; f.write_text(f'commit={REV}\nversion=1.0.0\narchitecture=amd64\nrun=local-20261209T000000Z-{REV[:12]}\npublic_release=BLOCKED\n')
        self.assertEqual(p.read_status(f, REV)['version'], p.VERSION)
        f.write_text(f.read_text().replace('version=1.0.0', 'version=0.8.3'))
        with self.assertRaises(ValueError): p.read_status(f, REV)

    def test_regression_summary_with_optional_elapsed_time(self):
        backend = self.root / 'alpine-regression.log'
        gateway = self.root / 'gateway-alpine-regression.log'
        gateway.write_text('18 passed in 1.25s\n')
        for summary in ('582 passed, 6 skipped in 4.00s',
                        '582 passed, 6 skipped, 25 warnings in 193.21s (0:03:13)'):
            backend.write_text(summary + '\n')
            p.verify_regressions(self.root)
        for summary in ('580 passed, 6 skipped in 4.00s',
                        '582 passed, 7 skipped in 4.00s',
                        '1 failed, 582 passed, 6 skipped in 4.00s',
                        '582 passed, 6 skipped in 193.21s (0:99:13)',
                        '582 passed, 6 skipped in 4.00s extra'):
            backend.write_text(summary + '\n')
            with self.assertRaises(ValueError):
                p.verify_regressions(self.root)
        backend.write_text('582 passed, 6 skipped in 4.00s\n')
        gateway.write_text('17 passed in 1.25s\n')
        with self.assertRaises(ValueError):
            p.verify_regressions(self.root)

    def test_stage_manifest_digest(self):
        stage, ids = self.metadata()
        self.assertEqual(p.stage_digest(stage, 'api', ids['api']), 'sha256:' + p.file_sha(stage / 'api.manifest.json'))

    def test_stage_bad_config(self):
        stage, ids = self.metadata(); (stage / 'api.config.json').write_text('{}')
        with self.assertRaises(ValueError): p.stage_digest(stage, 'api', ids['api'])

    def test_stage_wrong_revision(self):
        stage, ids = self.metadata(); ids['api']['revision'] = 'b' * 40
        with self.assertRaises(ValueError): p.stage_digest(stage, 'api', ids['api'])

    def test_stage_wrong_layer_count(self):
        stage, ids = self.metadata(); f = stage / 'api.manifest.json'; m = json.loads(f.read_text()); m['layers'] = []; f.write_text(json.dumps(m))
        with self.assertRaises(ValueError): p.stage_digest(stage, 'api', ids['api'])

    def test_no_index(self):
        stage, ids = self.metadata(); f = stage / 'api.manifest.json'; m = json.loads(f.read_text()); m['manifests'] = []; f.write_text(json.dumps(m))
        with self.assertRaises(ValueError): p.stage_digest(stage, 'api', ids['api'])

    def test_no_external_layer(self):
        stage, ids = self.metadata(); f = stage / 'api.manifest.json'; m = json.loads(f.read_text()); m['layers'][0]['urls'] = ['https://example.invalid/layer']; f.write_text(json.dumps(m))
        with self.assertRaises(ValueError): p.stage_digest(stage, 'api', ids['api'])

    def test_release_manifest(self):
        m = p.release_manifest(DIGESTS)
        self.assertEqual(m['tested_edges'], [])
        self.assertEqual(m['releases'][p.VERSION]['schema'], p.SCHEMA)
        with self.assertRaises(ValueError): p.release_manifest(dict.fromkeys(p.PARTS, DIGESTS['api']))

    def test_all_render_variants(self):
        for external in (False, True):
            for proxy in (False, True):
                for preflight in (False, True):
                    with self.subTest(external=external, proxy=proxy, preflight=preflight):
                        s = p.render(template(external), DIGESTS, external, preflight, proxy)
                        self.assertEqual('  db:\n' in s, not external)
                        self.assertEqual('  worker:\n' in s, not preflight)
                        self.assertEqual('  proxy:\n' in s, proxy)
                        self.assertEqual('    ports:\n' in s, not proxy)
                        self.assertNotIn('XTRAPEC_API_IMAGE', s)
                        self.assertIn('publication BLOCKED', s)
                        self.assertIn('UPDATE_CHANNEL:-stable', s)
                        self.assertIn('UPDATE_AUTO_CHECK:-false', s)
                        self.assertEqual(s.count('platform: linux/amd64'), 4 + (not external) - preflight)
                        if not preflight:
                            self.assertIn('api: { condition: service_healthy }', s.split('  worker:\n')[1].split('  web:\n')[0])

    def test_unexpected_template(self):
        with self.assertRaises(ValueError): p.render(template(False).replace('  worker:\n', '  extra:\n'), DIGESTS, False, True)

    def test_write_kit(self):
        stage, ids = self.metadata()
        templates = self.root / 'release/first-public/templates'; templates.mkdir(parents=True)
        for name, external in (('integrated', False), ('external', True)):
            (templates / f'compose.{name}.yaml').write_text(template(external))
        output = self.root / 'output'
        with patch.object(p, 'ROOT', self.root):
            p.write_kit(output, {'commit': REV, 'run': 'synthetic'}, 'a' * 64, ids, stage)
            self.assertEqual(len(list(output.glob('*.yaml'))), 8)
            self.assertEqual(len(list(output.glob('.env*.example'))), 4)
            self.assertEqual(p.json_file(output / 'promotion-plan.json')['public_release'], 'BLOCKED')
            plan = p.json_file(output / 'promotion-plan.json')
            self.assertEqual(plan['github_repository'], 'fdm91/xtrapec-server')
            self.assertEqual(plan['immutable_docker_destinations'], {
                'fdm91/xtrapec-' + part + ':1.0.0':
                    'sha256:' + hashlib.sha256((stage / f'{part}.manifest.json').read_bytes()).hexdigest()
                for part in p.PARTS
            })
            self.assertNotIn('api_alias_destination', plan)
            self.assertEqual(len((output / 'SHA256SUMS.txt').read_text().splitlines()), 14)
            p.verify_inventory(output)
            with self.assertRaises(FileExistsError): p.write_kit(output, {'commit': REV, 'run': 'synthetic'}, 'a' * 64, ids, stage)


if __name__ == '__main__':
    unittest.main()
