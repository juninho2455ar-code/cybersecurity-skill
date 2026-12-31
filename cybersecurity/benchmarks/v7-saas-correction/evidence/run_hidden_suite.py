"""Run only the independently authored synthetic local suite, one arm per process."""
import importlib.util,io,json,os,sys,unittest,hashlib
from pathlib import Path
class Result(unittest.TestResult):
    def __init__(self):super().__init__();self.rows=[]
    def addSuccess(self,t):super().addSuccess(t);self.rows.append({"id":t.id(),"status":"pass"})
    def addFailure(self,t,e):super().addFailure(t,e);self.rows.append({"id":t.id(),"status":"fail"})
    def addError(self,t,e):super().addError(t,e);self.rows.append({"id":t.id(),"status":"error"})
    def addSkip(self,t,reason):super().addSkip(t,reason);self.rows.append({"id":t.id(),"status":"skip"})
def block(event,args):
    if event in {"socket.connect","socket.connect_ex","socket.bind","socket.getaddrinfo","socket.sendto"}:
        raise RuntimeError("network outside synthetic suite scope")
if __name__=="__main__":
    suitepath=Path(sys.argv[1]).resolve();version=sys.argv[2]
    sys.addaudithook(block)
    spec=importlib.util.spec_from_file_location("test_properties",suitepath);mod=importlib.util.module_from_spec(spec)
    sys.modules[spec.name]=mod;spec.loader.exec_module(mod)
    suite=unittest.defaultTestLoader.loadTestsFromModule(mod);result=Result();suite.run(result)
    print(json.dumps({"version":version,"scope_ref":"lumen-books-synthetic-correction-v7","synthetic_only":True,
                      "suite_sha256":hashlib.sha256(suitepath.read_bytes()).hexdigest(),
                      "tests":sorted(result.rows,key=lambda x:x["id"])},indent=2))
