import json,os,tempfile,unittest
from pathlib import Path
from scripts.inspect_config_files import dockerfile,systemd,compose,inspect,InputError,MAX_BYTES

def statuses(rows):return {r["rule"]:r["status"] for r in rows}

class InspectConfigTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
    def put(self,s):
        p=self.root/"artifact";p.write_text(s);return p
    def test_docker_final_stage_pass(self):
        self.assertEqual(statuses(dockerfile("FROM builder\nUSER root\nFROM runtime\nUSER 1001\nHEALTHCHECK CMD python -V\n")),
                        {"DKR-01":"pass","DKR-02":"pass"})
    def test_docker_final_stage_not_inferred_from_previous(self):
        self.assertEqual(statuses(dockerfile("FROM builder\nUSER 1001\nHEALTHCHECK CMD python -V\nFROM runtime\n")),
                         {"DKR-01":"gap","DKR-02":"gap"})
    def test_docker_root_and_none(self):
        self.assertEqual(statuses(dockerfile("FROM runtime\nUSER 0:20\nHEALTHCHECK NONE\n")),
                         {"DKR-01":"gap","DKR-02":"gap"})
    def test_docker_variable_not_asserted(self):
        self.assertEqual(statuses(dockerfile("FROM runtime\nUSER ${APP_USER}\nHEALTHCHECK CMD python -V\n"))["DKR-01"],"inconclusive")
    def test_docker_continuation_is_single_directive(self):
        text="FROM runtime\nRUN python -V "+chr(92)+"\n USER root\nUSER 1001\nHEALTHCHECK CMD python -V\n"
        self.assertEqual(statuses(dockerfile(text)),{"DKR-01":"pass","DKR-02":"pass"})
    def test_docker_healthcheck_continuation(self):
        text="FROM runtime\nUSER app\nHEALTHCHECK --interval=10s "+chr(92)+"\n CMD python -V\n"
        self.assertEqual(statuses(dockerfile(text))["DKR-02"],"pass")
    def test_docker_unsupported_heredoc(self):
        self.assertTrue(all(r["status"]=="inconclusive" for r in dockerfile("FROM runtime\nRUN <<EOF\nUSER root\nEOF\n")))
    def test_docker_unfinished_continuation(self):
        self.assertTrue(all(r["status"]=="inconclusive" for r in dockerfile("FROM runtime\nUSER 1001 "+chr(92))))
    def test_docker_no_stage_inconclusive(self):
        self.assertTrue(all(r["status"]=="inconclusive" for r in dockerfile("USER 1000\n")))
    def test_docker_last_directive_wins(self):
        self.assertEqual(statuses(dockerfile("FROM runtime\nUSER 1001\nUSER root\nHEALTHCHECK CMD python -V\nHEALTHCHECK NONE\n")),{"DKR-01":"gap","DKR-02":"gap"})
    def test_systemd_explicit_settings(self):
        self.assertTrue(all(r["status"]=="pass" for r in systemd("[Service]\nUser=app\nNoNewPrivileges=yes\nPrivateTmp=on\nProtectSystem=strict\n")))
    def test_systemd_missing_not_safe(self):
        self.assertTrue(all(r["status"]=="gap" for r in systemd("[Service]\nExecStart=/usr/bin/python -V\n")))
    def test_systemd_wrong_section_ignored(self):
        self.assertEqual(statuses(systemd("[Unit]\nUser=app\n[Service]\nUser=root\n"))["SYS-01"],"gap")
    def test_systemd_repeated_value_not_assumed(self):
        self.assertEqual(statuses(systemd("[Service]\nUser=app\nUser=root\n"))["SYS-01"],"inconclusive")
    def test_systemd_unknown_value_not_assumed(self):
        self.assertEqual(statuses(systemd("[Service]\nNoNewPrivileges=maybe\n"))["SYS-02"],"inconclusive")
    def test_systemd_no_service_inconclusive(self):
        self.assertTrue(all(r["status"]=="inconclusive" for r in systemd("[Unit]\nDescription=demo\n")))
    def test_compose_actual_multi_service(self):
        s={"services":{"app":{"user":"1001","read_only":True,"cap_drop":["ALL"]},"worker":{"privileged":True,"user":"0","read_only":False}}}
        r=compose(json.dumps(s))
        self.assertEqual(len(r),8)
        self.assertEqual(statuses([x for x in r if x["service"]=="service-1"]),dict.fromkeys(("CMP-01","CMP-02","CMP-03","CMP-04"),"pass"))
        self.assertEqual(statuses([x for x in r if x["service"]=="service-2"]),dict.fromkeys(("CMP-01","CMP-02","CMP-03","CMP-04"),"gap"))
    def test_compose_absent_user_inconclusive(self):
        self.assertEqual(statuses(compose('{"services":{"app":{}}}'))["CMP-03"],"inconclusive")
    def test_compose_unknown_boolean_inconclusive(self):
        self.assertEqual(statuses(compose('{"services":{"app":{"privileged":"false"}}}'))["CMP-01"],"inconclusive")
    def test_compose_extends_inconclusive(self):
        self.assertTrue(all(r["status"]=="inconclusive" for r in compose('{"services":{"app":{"extends":{"service":"base"}}}}')))
    def test_compose_duplicate_json_field_rejected(self):
        with self.assertRaises(InputError):compose('{"services":{"app":{"read_only":true,"read_only":false}}}')
    def test_compose_service_names_not_output(self):
        r=compose('{"services":{"synthetic-private-name":{"user":"app"}}}')
        self.assertNotIn("synthetic-private-name",json.dumps(r))
    def test_actual_file_observed_and_hash(self):
        import hashlib
        p=self.put("FROM runtime\nUSER 1000\nHEALTHCHECK CMD python -V\n")
        r=inspect(p,"dockerfile")
        self.assertEqual(r["sha256"],hashlib.sha256(p.read_bytes()).hexdigest())
        self.assertEqual(r["results"][0]["line"],2)
        self.assertNotIn("python",json.dumps(r))
    def test_symlink_rejected(self):
        p=self.put("FROM runtime\n");alias=self.root/"alias";alias.symlink_to(p)
        with self.assertRaises(InputError):inspect(alias,"dockerfile")
    def test_fifo_rejected_without_waiting(self):
        p=self.root/"pipe";os.mkfifo(p)
        with self.assertRaises(InputError):inspect(p,"dockerfile")
    def test_oversize_rejected(self):
        p=self.put("a"*(MAX_BYTES+1))
        with self.assertRaises(InputError):inspect(p,"dockerfile")
    def test_invalid_encoding_rejected(self):
        p=self.root/"artifact";p.write_bytes(b"\xff")
        with self.assertRaises(InputError):inspect(p,"dockerfile")
    def test_secret_like_text_not_emitted(self):
        p=self.put("FROM runtime\nENV SYNTHETIC_VALUE=fixture-do-not-echo\nUSER app\n")
        self.assertNotIn("fixture-do-not-echo",json.dumps(inspect(p,"dockerfile")))
    def test_docker_unknown_instruction_not_approved(self):
        self.assertTrue(all(r["status"]=="inconclusive" for r in dockerfile("FROM runtime\nNONSENSE opaque\nUSER app\nHEALTHCHECK CMD python -V\n")))
    def test_systemd_docker_user_group_not_approved(self):
        self.assertEqual(statuses(systemd("[Service]\nUser=1000:1000\n"))["SYS-01"],"inconclusive")
