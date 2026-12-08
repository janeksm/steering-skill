"""Tests for steer.py. Run: python -I test_steer.py"""
import json, os, shutil, sys, tempfile, time, unittest
from unittest import mock
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))  # -I drops the script dir
import steer

HOME = r"C:\Users\alice"


def user(text, kind="human", **kw):
    r = {"type": "user", "timestamp": "2026-11-02T10:00:00Z", "message": {"role": "user", "content": text}}
    if kind is not None:
        r["origin"] = {"kind": kind}
    r.update(kw)
    return r


def asst(*blocks, **kw):
    r = {"type": "assistant", "message": {"content": [{"type": t, ("thinking" if t == "thinking" else "text"): s} for t, s in blocks]}}
    r.update(kw)
    return r


class Fixture(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.projects = self.tmp / "projects"
        self.wiki = self.tmp / "steering"
        self.out = self.tmp / "out"
        self.red = steer.Redactor(HOME, ["alicez"])

    def session(self, records, project="C--Work-app", name="s1", sub=False):
        d = self.projects / project / (name + "/subagents" if sub else "")
        d.mkdir(parents=True, exist_ok=True)
        f = d / (("agent-" if sub else "") + name + ".jsonl")
        f.write_text("\n".join(json.dumps(r) for r in records) + "\nnot json\n", encoding="utf-8")
        return f

    def pairs(self, since=None):
        return steer.pairs(self.projects, self.out, since, self.red)


class PairsTest(Fixture):
    def test_friction_turn_with_prior_assistant_text_only(self):
        self.session([user("hi"), asst(("thinking", "secret plan"), ("text", "Here is a very long answer.")),
                      user("too long, make it shorter")])
        res = self.pairs()
        self.assertEqual(len(res["pairs"]), 1)
        p = res["pairs"][0]
        self.assertEqual(p["user"], "too long, make it shorter")
        self.assertIn("very long answer", p["assistant_before"])
        self.assertNotIn("secret plan", p["assistant_before"])
        self.assertTrue((self.out / "pairs.json").exists())

    def test_harness_wrappers_stripped_real_text_kept(self):
        t = "<command-name>/model</command-name>\n<command-message>model</command-message>\n<command-args></command-args>\n<local-command-stdout>Kept</local-command-stdout>\nno, wrong file"
        self.session([user(t)])
        self.assertEqual([p["user"] for p in self.pairs()["pairs"]], ["no, wrong file"])

    def test_pasted_and_reminders_removed_before_matching(self):
        self.session([user("<pasted_content id=\"x\">too long ??</pasted_content> fine"),
                      user("<pasted_content id=\"y\">already told ??</pasted_content id=\"y\"> ok"),
                      user("<system-reminder>stop asking</system-reminder>ok [Image #1]")])
        self.assertEqual(self.pairs()["pairs"], [])

    def test_non_human_records_skipped_and_counted(self):
        self.session([
            user("too long", isMeta=True),
            user("too long", isSidechain=True),
            user("too long", isCompactSummary=True),
            user("<task-notification>too long</task-notification>", kind="task-notification"),
            user("too long /loop", kind=None, turnOrigin="scheduled"),
            user("Another Claude session sent a message: too long", kind="human"),
            user("Implement the following plan: shorter", kind="human"),
        ])
        res = self.pairs()
        self.assertEqual(res["pairs"], [])
        self.assertEqual(res["stats"]["origin:task-notification"], 1)
        self.assertEqual(res["stats"]["origin:missing"], 1)

    def test_word_start_rules(self):
        self.session([user("no, use the other one"), user("nothing to add"), user("stop. revert that"), user("wrong")])
        got = [p["user"] for p in self.pairs()["pairs"]]
        self.assertEqual(got, ["no, use the other one", "stop. revert that", "wrong"])

    def test_generic_wording(self):
        hits = ["i don't understand this", "i already said that", "what? what is that", "too long"]
        self.session([user(t) for t in hits] + [user("go next"), user("what is the index now"), user("any spare ones?")])
        self.assertEqual(len(self.pairs()["pairs"]), len(hits))

    def test_extra_phrases_from_wiki_file(self):
        self.wiki.mkdir(parents=True)
        (self.wiki / "friction.txt").write_text("# my own words\nspare ones\n\n", encoding="utf-8")
        self.session([user("any spare ones?"), user("go next")])
        self.assertEqual(self.pairs()["pairs"], [])
        extra = steer.load_friction(self.wiki)
        res = steer.pairs(self.projects, self.out, None, self.red, friction=extra)
        self.assertEqual([p["user"] for p in res["pairs"]], ["any spare ones?"])

    def test_no_friction_file(self):
        self.assertIsNone(steer.load_friction(self.wiki))

    def test_repeated_prompt_dropped(self):
        self.session([user("?? again")] * steer.REPEAT_LIMIT)
        self.assertEqual(self.pairs()["pairs"], [])

    def test_duplicates_merged(self):
        self.session([user("Too long"), asst(("text", "a")), user("too  long")])
        self.assertEqual(len(self.pairs()["pairs"]), 1)

    def test_sdk_sessions_skipped(self):
        self.session([user("too long", entrypoint="sdk-cli")])
        res = self.pairs()
        self.assertEqual(res["pairs"], [])
        self.assertEqual(res["stats"]["files_automated"], 1)

    def test_subagent_files_not_read(self):
        self.session([user("too long")], sub=True)
        self.assertEqual(self.pairs()["pairs"], [])

    def test_since_skips_unchanged_files(self):
        f = self.session([user("too long")])
        old = time.time() - 3600
        os.utime(f, (old, old))
        steer.commit(self.wiki)
        since = steer.load_since(self.wiki)
        self.assertEqual(steer.pairs(self.projects, self.out, since, self.red)["pairs"], [])
        self.assertEqual(len(self.pairs()["pairs"]), 1)
        self.assertEqual(list(json.loads((self.wiki / ".state.json").read_text(encoding="utf-8"))), ["last_run"])

    def test_secret_redacted_before_cut(self):
        secret = "sk-" + "A" * 40
        self.session([asst(("text", secret + " " + "y" * (steer.MAX_ASST - 20))), user("too long")])
        self.assertNotIn("A" * 10, self.pairs()["pairs"][0]["assistant_before"])

    def test_output_redacted(self):
        self.session([user("too long, see C:\\Users\\alice\\x and bob@corp.example")], project="C--Users-alice-repo")
        p = self.pairs()["pairs"][0]
        self.assertNotIn("alice", json.dumps(p))
        self.assertNotIn("bob@", p["user"])


def cx(type_, **payload):
    return {"timestamp": "2026-12-05T21:32:16Z", "type": type_, "payload": payload}


def cx_session(source="vscode", trigger="composer", text="too long, shorter please"):
    return [cx("session_meta", source=source, cwd="C:\\Users\\alice\\repo"),
            cx("response_item", type="message", role="user", content=[{"type": "input_text", "text": "<environment_context>x</environment_context>"}]),
            cx("response_item", type="message", role="assistant", content=[{"type": "output_text", "text": "Long answer."}]),
            cx("event_msg", type="task_started", turn_id="t1", turn_attribution={"turn_trigger": trigger}),
            cx("event_msg", type="item_completed", turn_id="t1", item={"type": "UserMessage", "content": [{"type": "text", "text": text}]}),
            cx("response_item", type="function_call", name="exec_command",
               arguments=json.dumps({"cmd": "cat ~/.claude/steering/patterns/git-flow.md"}))]


class CodexTest(Fixture):
    def codex(self, records, rel="sessions/2026/12/05/rollout-a.jsonl"):
        f = self.tmp / "codex" / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text("\n".join(json.dumps(r) for r in records) + "\n", encoding="utf-8")
        return f

    def cpairs(self):
        return steer.pairs(self.projects, self.out, None, self.red, codex=self.tmp / "codex", source="codex")

    def test_composer_turn_is_human(self):
        self.codex(cx_session())
        res = self.cpairs()
        self.assertEqual(len(res["pairs"]), 1)
        p = res["pairs"][0]
        self.assertEqual(p["user"], "too long, shorter please")
        self.assertIn("Long answer", p["assistant_before"])
        self.assertEqual(p["project"], "repo")
        self.assertEqual(p["source"], "codex")

    def test_automated_and_subagent_sessions_skipped(self):
        self.codex(cx_session(source="exec"), "sessions/a/rollout-1.jsonl")
        self.codex(cx_session(source={"subagent": {"other": "guardian"}}), "sessions/a/rollout-2.jsonl")
        self.codex(cx_session(trigger="guardian_review"), "sessions/a/rollout-3.jsonl")
        (self.tmp / "codex" / "archived_sessions").mkdir(parents=True)
        (self.tmp / "codex" / "archived_sessions" / "rollout-4.jsonl.zst").write_bytes(b"\x28\xb5")
        res = self.cpairs()
        self.assertEqual(res["pairs"], [])
        self.assertEqual(res["stats"]["codex_files_automated"], 2)
        self.assertEqual(res["stats"]["codex_files_compressed_skipped"], 1)

    def test_archived_sessions_read(self):
        self.codex(cx_session(), "archived_sessions/rollout-5.jsonl")
        self.assertEqual(len(self.cpairs()["pairs"]), 1)

    def test_source_all_reads_both(self):
        self.codex(cx_session())
        self.session([user("too long here too")])
        res = steer.pairs(self.projects, self.out, None, self.red, codex=self.tmp / "codex", source="all")
        self.assertEqual(sorted(p["source"] for p in res["pairs"]), ["claude", "codex"])

    def test_codex_page_reads(self):
        self.codex(cx_session())
        self.codex(cx_session(source={"subagent": {}}), "sessions/a/rollout-fork.jsonl")
        res = steer.reads(self.projects, self.out, None, codex=self.tmp / "codex", source="codex")
        self.assertEqual(res["page_reads"], {"git-flow": 1})
        self.assertEqual(res["plain_rate"]["2026-12"]["human"], 1)


class RedactTest(unittest.TestCase):
    def setUp(self):
        self.r = steer.Redactor(HOME, ["alicez"]).redact

    def test_cases(self):
        cases = {
            r"C:\Users\alice\work": "<home>\\work",
            "C:/Users/alice/work": "<home>/work",
            r"C:\\Users\\alice\\w": "<home>\\\\w",
            "/c/Users/alice/w": "<home>/w",
            "/home/alice/w": "<home>/w",
            "C--Users-alice-repo": "<home>-repo",
            "mail me at a.b+c@mail.example.eu": "mail me at <email>",
            "id 123e4567-e89b-12d3-a456-426614174000": "id <uuid>",
            "key ghp_abcdefghijklmnopqrstuvwxyz12": "key <token>",
            "glpat-abcdefghij123 sk-ant-abcdefghijklmnop12": "<token> <token>",
            "jwt eyJhbGc.eyJzdWIi.sig_part": "jwt <token>",
            "acct 123456789012": "acct <account>",
            "ticket UI-009 and ABC-1234": "ticket <ticket> and <ticket>",
            "UTF-8 and SHA-256": "UTF-8 and SHA-256",
            "github.com/alicezm/repo by Alicez": "github.com/<user>/repo by <user>",
            "alice said": "<user> said",
            "host build.corp and 10.1.2.3": "host <host> and <host>",
        }
        for src, want in cases.items():
            with self.subTest(src=src):
                self.assertEqual(self.r(src), want)


class ScanTest(Fixture):
    def test_scan_lists_lines_redaction_would_change(self):
        f = self.tmp / "sub" / "page.md"
        f.parent.mkdir()
        f.write_text("clean line\nmail bob@x.example now\n", encoding="utf-8")
        self.assertEqual(steer.scan([f], self.red), ["%s:2: mail <email> now" % f])


class MemoriesTest(Fixture):
    def test_feedback_and_user_only(self):
        m = self.projects / "C--Work-app" / "memory"
        m.mkdir(parents=True)
        (m / "MEMORY.md").write_text("- [x](x.md)", encoding="utf-8")
        (m / "a.md").write_text("---\nname: a\ndescription: keep short\nmetadata:\n  type: feedback\n---\nAlways short.\n", encoding="utf-8")
        (m / "b.md").write_text("---\nname: b\ndescription: who\ntype: user\n---\nalice likes tests\n", encoding="utf-8")
        (m / "c.md").write_text("---\nname: c\ndescription: p\nmetadata:\n  type: project\n---\nx\n", encoding="utf-8")
        got = steer.memories(self.projects, self.out, self.red)
        self.assertEqual(sorted((g["name"], g["type"]) for g in got), [("a", "feedback"), ("b", "user")])
        self.assertIn("<user> likes", [g for g in got if g["name"] == "b"][0]["body"])

    def test_name_redacted(self):
        m = self.projects / "C--Work-app" / "memory"
        m.mkdir(parents=True)
        (m / "a.md").write_text("---\nname: alicez-notes\ndescription: d\ntype: user\n---\nx\n", encoding="utf-8")
        self.assertNotIn("alicez", json.dumps(steer.memories(self.projects, self.out, self.red)))


class ReadsTest(Fixture):
    def test_page_reads_and_plain_rate(self):
        read = {"type": "tool_use", "name": "Read", "input": {"file_path": "C:\\Users\\alice\\.claude\\steering\\patterns\\short-answers.md"}}
        bash = {"type": "tool_use", "name": "Bash", "input": {"command": "cat ~/.claude/steering/patterns/git-work.md"}}
        wr = {"type": "tool_use", "name": "Write", "input": {"file_path": "/x/steering/patterns/short-answers.md"}}
        self.session([user("?? plain words please"), user("thanks"),
                      {"type": "assistant", "message": {"content": [read, bash, wr]}}])
        self.session([{"type": "assistant", "message": {"content": [read]}}], name="s2", sub=True)
        res = steer.reads(self.projects, self.out, None)
        self.assertEqual(res["page_reads"], {"short-answers": 2, "git-work": 1})
        self.assertEqual(res["plain_rate"]["2026-11"], {"plain": 1, "human": 2, "rate": 0.5})


class WikiTest(Fixture):
    def test_size_missing_wiki_ok(self):
        self.assertEqual(steer.size(self.wiki, self.tmp / "rules.md"), 0)

    def test_size_over_budget(self):
        (self.wiki / "patterns").mkdir(parents=True)
        (self.wiki / "patterns" / "p.md").write_text("x\n" * 46, encoding="utf-8")
        (self.wiki / "index.md").write_text("x\n" * 30, encoding="utf-8")
        self.assertEqual(steer.size(self.wiki, self.tmp / "rules.md"), 1)

    def test_insights_missing_dir(self):
        self.assertEqual(steer.insights(self.tmp / "usage-data", self.wiki, False), [])

    def test_activity_from_log(self):
        (self.wiki / "patterns").mkdir(parents=True)
        (self.wiki / "patterns" / "a.md").write_text("# A\n", encoding="utf-8")
        (self.wiki / "log.md").write_text(
            "- 2026-11-01 ingest: a.md, hits: a.md 3, b.md 1\n- 2026-11-20 lint: hits: a.md 2\n", encoding="utf-8")
        rows = steer.activity(self.wiki, self.projects)
        self.assertEqual(rows["a"], {"hits": 5, "last_hit": "2026-11-20", "reads": 0})


class CliTest(Fixture):
    def test_pairs_cli(self):
        (self.tmp / "projects").mkdir()
        self.session([user("why did you do that")])
        code = steer.main(["--home", str(self.tmp), "--codex-home", str(self.tmp / "codex"), "--wiki", str(self.wiki),
                           "pairs", str(self.out), "--all"])
        self.assertEqual(code, 0)
        self.assertEqual(len(json.loads((self.out / "pairs.json").read_text(encoding="utf-8"))["pairs"]), 1)

    def test_commit_saves_extraction_time(self):
        self.session([user("too long")])
        steer.main(["--home", str(self.tmp), "--codex-home", str(self.tmp / "codex"), "--wiki", str(self.wiki),
                    "pairs", str(self.out)])
        later = self.session([user("why did you do that")], name="s2")
        mid = time.time()
        os.utime(later, (mid, mid))   # a session that ends while the user reviews the proposals
        time.sleep(0.05)
        steer.main(["--home", str(self.tmp), "--wiki", str(self.wiki), "commit"])
        since = steer.load_since(self.wiki)
        self.assertEqual([p["user"] for p in steer.pairs(self.projects, self.out, since, self.red)["pairs"]],
                         ["why did you do that"])

    def test_homes_from_environment(self):
        self.session([user("why did you do that")])
        with mock.patch.dict(os.environ, {"CLAUDE_HOME": str(self.tmp), "CODEX_HOME": str(self.tmp / "codex")}):
            code = steer.main(["--wiki", str(self.wiki), "pairs", str(self.out), "--all"])
        self.assertEqual(code, 0)
        self.assertEqual(len(json.loads((self.out / "pairs.json").read_text(encoding="utf-8"))["pairs"]), 1)


if __name__ == "__main__":
    unittest.main()
