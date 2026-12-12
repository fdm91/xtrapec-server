import unittest
from verify import legacy_imports, buildinfo, BASE

class Verify(unittest.TestCase):
    def test_graph_clean(self):
        self.assertEqual(legacy_imports('github.com/rclone/rclone golang.org/x/crypto/ssh\ngolang.org/x/crypto/ssh\n'), ([], []))
    def test_graph_legacy(self):
        hits, parents = legacy_imports('github.com/rclone/rclone golang.org/x/crypto/openpgp/packet\ngolang.org/x/crypto/openpgp/packet\n')
        self.assertEqual(hits, ['golang.org/x/crypto/openpgp/packet'])
        self.assertEqual(len(parents), 1)
    def test_graph_parent_missing(self):
        self.assertEqual(len(legacy_imports('github.com/rclone/rclone golang.org/x/crypto/openpgp\n')[0]), 1)
    def test_graph_maintained_fork(self):
        self.assertFalse(legacy_imports('github.com/rclone/rclone github.com/ProtonMail/go-crypto/openpgp\n')[0])
    def test_empty(self):
        with self.assertRaises(ValueError): legacy_imports('')
    def test_duplicate(self):
        with self.assertRaises(ValueError): legacy_imports('github.com/rclone/rclone\ngithub.com/rclone/rclone\n')
    def fixture(self):
        return '\n'.join(['rclone: go1.27.5','\tpath\tgithub.com/rclone/rclone','\tmod\tgithub.com/rclone/rclone\tv1.76.0+dirty','\tdep\tgolang.org/x/crypto\tv0.60.0','\tdep\tgolang.org/x/net\tv0.64.0',*[f'\tdep\tgo.opentelemetry.io/otel{s}\tv1.47.0' for s in ('','/metric','/trace')], '\tbuild\tGOOS=linux','\tbuild\tGOARCH=amd64','\tbuild\tCGO_ENABLED=0',f'\tbuild\tvcs.revision={BASE}','\tbuild\tvcs.modified=true'])
    def test_buildinfo_good(self):
        self.assertEqual(len(buildinfo(self.fixture(),'full')),3)
    def test_old_go(self):
        with self.assertRaises(ValueError): buildinfo(self.fixture().replace('go1.27.5','go1.27.4'),'full')
    def test_old_security_modules(self):
        for new, old in (('v0.60.0','v0.59.0'),('v0.64.0','v0.62.0')):
            with self.assertRaises(ValueError): buildinfo(self.fixture().replace(new,old),'full')
    def test_old_otel(self):
        with self.assertRaises(ValueError): buildinfo(self.fixture().replace('v1.47.0','v1.45.0',1),'full')
    def test_wrong_commit(self):
        with self.assertRaises(ValueError): buildinfo(self.fixture().replace(BASE,'0'*40),'full')
    def test_replacement(self):
        with self.assertRaises(ValueError): buildinfo(self.fixture()+'\n\t=>\tbad.example/mod v1.0.0','full')
    def test_wrong_platform(self):
        with self.assertRaises(ValueError): buildinfo(self.fixture().replace('GOARCH=amd64','GOARCH=arm64'),'full')
    def test_wrong_cgo(self):
        with self.assertRaises(ValueError): buildinfo(self.fixture().replace('CGO_ENABLED=0','CGO_ENABLED=1'),'full')
    def test_scoped_absent_otel(self):
        s='\n'.join(x for x in self.fixture().splitlines() if 'go.opentelemetry' not in x).replace('path\tgithub.com/rclone/rclone','path\tgithub.com/rclone/rclone/xtrapec-lab')
        self.assertTrue(all(v=='not linked' for v in buildinfo(s,'scoped').values()))
    def test_full_absent_otel(self):
        with self.assertRaises(ValueError): buildinfo('\n'.join(x for x in self.fixture().splitlines() if 'go.opentelemetry' not in x),'full')
