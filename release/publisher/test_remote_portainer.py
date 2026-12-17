import tempfile
import unittest
from pathlib import Path

import yaml
from remote_portainer import render_remote, generate

SOURCE = """services:
  db:
    image: postgres:synthetic
    networks: [appnet]
  api:
    image: api:synthetic
    networks: [appnet]
  web:
    image: web:synthetic
    networks:
      appnet: {}
      proxy:
        aliases: ["${XTRAPEC_PROXY_ALIAS:?Set alias}"]
networks:
  appnet:
  proxy:
    external: true
    name: ${XTRAPEC_PROXY_NETWORK:?Set network}
volumes:
  mail_data:
"""


class RemotePortainerTests(unittest.TestCase):
    def test_only_web_ingress_changes(self):
        old = yaml.safe_load(SOURCE)
        new = yaml.safe_load(render_remote(SOURCE))
        for service in ('db', 'api'):
            self.assertEqual(old['services'][service], new['services'][service])
        self.assertEqual(new['networks'], {'appnet': None})
        self.assertEqual(new['volumes'], old['volumes'])
        self.assertEqual(new['services']['web']['networks'], ['appnet'])
        self.assertEqual(new['services']['web']['ports'][0]['target'], 8080)
        self.assertIn('APP_HTTP_BIND:?', new['services']['web']['ports'][0]['host_ip'])
        self.assertEqual(new['services']['web']['ports'][0]['published'], '${APP_HTTP_PORT:-8088}')

    def test_refuses_unexpected_ports_or_layout(self):
        for source in (SOURCE.replace('    image: postgres:synthetic', '    ports: ["5432:5432"]'),
                       SOURCE.replace('      proxy:', '      other:')):
            with self.assertRaises(ValueError):
                render_remote(source)

    def test_non_destructive_kit_generation(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            for kind in ('integrated','external'):
                for phase in ('preflight','sync'):
                    (folder/f'portainer.{kind}.{phase}.yaml').write_text(SOURCE)
            generate(folder)
            self.assertEqual(len(list(folder.glob('*.yaml'))), 8)
            self.assertEqual((folder/'portainer.integrated.preflight.yaml').read_text(),SOURCE)
            with self.assertRaises(ValueError):
                generate(folder)


if __name__ == '__main__':
    unittest.main()
