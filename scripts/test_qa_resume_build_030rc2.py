import hashlib,io,unittest,zipfile,warnings
from qa_resume_build_030rc2 import installed_libxml,verify_members

class TestResumeBuild(unittest.TestCase):
    def test_installed_version(self):
        self.assertEqual(installed_libxml('libxml2-2.13.9-r3\nlibxslt-1.1.43-r4\n'),'2.13.9-r3')
        self.assertEqual(installed_libxml('libxml2-2.14.0-r0\nlibxml2-utils-2.14.0-r0\n'),'2.14.0-r0')
    def test_missing(self):
        for bad in ('', 'libxml2-utils-2.13.9-r3', 'libxml2-2.13.9-r3 description', 'libxml2-2.13.9-r3\nlibxml2-2.13.9-r2'):
            with self.subTest(bad=bad), self.assertRaises(ValueError): installed_libxml(bad)
    def archive(self,rows):
        buf=io.BytesIO()
        with warnings.catch_warnings():
            warnings.simplefilter('ignore',UserWarning)
            with zipfile.ZipFile(buf,'w') as z:
                for k,v in rows:z.writestr(k,v)
        return zipfile.ZipFile(buf)
    def test_archive(self):
        expected={'a':(2,hashlib.sha256(b'ok').hexdigest())}
        with self.archive([('a',b'ok')]) as z:self.assertEqual(verify_members(z,expected),{'a':b'ok'})
    def test_archive_reject(self):
        expected={'a':(2,hashlib.sha256(b'ok').hexdigest())}
        for rows in ([],[('a',b'no')],[('a',b'long')],[('a',b'ok'),('a',b'ok')],[('a',b'ok'),('../x',b'x')]):
            with self.subTest(rows=rows),self.archive(rows) as z,self.assertRaises(ValueError):verify_members(z,expected)

if __name__=='__main__':unittest.main()
