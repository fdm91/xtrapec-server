import copy
import unittest
from qualify import TARGET, LEGACY, mod_delta, sum_delta, graph_delta, binary, scan

class Qualification(unittest.TestCase):
    def setUp(self):
        self.old = {"Module":{"Path":"github.com/rclone/rclone"},"Go":"1.26.0","Require":[{"Path":m,"Version":v[0]} for m,v in TARGET.items()]}
        self.new = copy.deepcopy(self.old)
        for x in self.new["Require"]:
            x["Version"] = TARGET[x["Path"]][1]
        self.a = "github.com/rclone/rclone\n" + "".join(m+" "+v[0]+"\n" for m,v in TARGET.items())
        self.b = "github.com/rclone/rclone\n" + "".join(m+" "+v[1]+"\n" for m,v in TARGET.items())
        self.s = "".join(m+" "+v[1]+suffix+" h1:test=\n" for m,v in TARGET.items() for suffix in ("","/go.mod"))
        self.info = "\n".join("\tdep\t"+m+"\t"+v[1] for m,v in TARGET.items())
        self.report = {"ArtifactType":"container_image","Results":[{"Target":"usr/local/bin/rclone","Type":"gobinary","Packages":[{"Name":"stdlib","Version":"v1.27.5"}, {"Name":"golang.org/x/crypto","Version":"v0.60.0"}, {"Name":"golang.org/x/net","Version":"v0.64.0"}]}]}
        self.sbom = {"components":[{"purl":"pkg:golang/"+m+"@"+TARGET[m][1]} for m in ("golang.org/x/crypto","golang.org/x/net")]}
    def test_allowed(self):
        mod_delta(self.old,self.new)
        sum_delta("",self.s)
        graph_delta(self.a,self.b)
        binary(self.info)
        scan(self.report,{},self.sbom)
    def test_unrelated_mod(self):
        self.new["Go"]="1.27.0"
        with self.assertRaises(ValueError): mod_delta(self.old,self.new)
    def test_unrelated_sum(self):
        with self.assertRaises(ValueError): sum_delta("",self.s+"bad.example v1.0.0 h1:test=\n")
    def test_removed_sum(self):
        with self.assertRaises(ValueError): sum_delta("bad.example v1.0.0 h1:test=\n",self.s)
    def test_missing_sum(self):
        with self.assertRaises(ValueError): sum_delta("","\n".join(self.s.splitlines()[1:]))
    def test_graph_legacy(self):
        with self.assertRaises(ValueError): graph_delta(self.a,self.b+LEGACY+" v1.0.0\n")
    def test_graph_unrelated(self):
        with self.assertRaises(ValueError): graph_delta(self.a,self.b+"bad.example v1.0.0\n")
    def test_old_binary(self):
        with self.assertRaises(ValueError): binary(self.info.replace("v0.60.0","v0.59.0"))
    def test_old_net(self):
        with self.assertRaises(ValueError): binary(self.info.replace("v0.64.0","v0.62.0"))
    def test_legacy_binary(self):
        with self.assertRaises(ValueError): binary(self.info+"\n\tdep\t"+LEGACY+"\tv1.0.0")
    def test_missing_inventory(self):
        with self.assertRaises(ValueError): scan({"ArtifactType":"container_image","Results":[]},{},self.sbom)
    def test_missing_sbom(self):
        with self.assertRaises(ValueError): scan(self.report,{}, {})
    def test_raw_blocker(self):
        for v in ({"VulnerabilityID":"GO-2026-5932","Severity":"MEDIUM"},{"VulnerabilityID":"CVE-2026-97044","Severity":"LOW"},{"VulnerabilityID":"other","Severity":"UNKNOWN"},{"VulnerabilityID":"other","Severity":"HIGH"}):
            self.report["Results"][0]["Vulnerabilities"]=[v]
            with self.assertRaises(ValueError): scan(self.report,{},self.sbom)

if __name__ == "__main__":
    unittest.main()
