#!/usr/bin/env python3
"""Helper for the steer skill. Python stdlib only; run with: python -I steer.py ...

Reads Claude Code and Codex transcripts and Claude memory files (read only) and
writes JSON into a scratch dir. Only "commit" writes into the wiki (its .state.json).
"""
import argparse
import collections
import datetime as dt
import json
import os
import re
import subprocess
import sys
from pathlib import Path

BUDGETS = {"summary": 60, "index": 30, "page": 45}
# Generic pushback phrases. A user's own wording (other languages, typos) goes in
# <wiki>/friction.txt, one regex per line, so the public code holds nothing personal.
FRICTION = re.compile(r"\?\?|don'?t understand|too long|shorter|already (?:told|said)|stop asking|why did you"
                      r"|\brevert|overkill|^\W*what\?", re.I)
FRICTION_START = re.compile(r"^\W*(no|wrong|stop)\b", re.I)
PLAIN = re.compile(r"\?\?|don'?t understand|simple words|\bplain\b|simpler|what do you mean|/bro\b|^\W*what\?", re.I)
HARNESS_TAGS = ("system-reminder", "command-name", "command-message", "command-args", "local-command-stdout",
                "local-command-stderr", "local-command-caveat", "bash-input", "bash-stdout", "bash-stderr",
                "pasted_content", "task-notification")
HARNESS_RE = re.compile(r"<(%s)\b[^>]*>.*?</\1\b[^>]*>" % "|".join(HARNESS_TAGS), re.S)  # closing tags may carry an id
NOISE_RE = re.compile(r"\[Request interrupted by user[^\]]*\]|\[Image #\d+\]")
DROP_PREFIX = ("Implement the following plan", "Another Claude session sent a message",
               "This session is being continued")
NON_HUMAN_TURNS = {"scheduled", "task_notification", "peer"}
NO_READ_TOOLS = {"Write", "Edit", "MultiEdit", "NotebookEdit"}
PAGE_REF = re.compile(r"steering[/\\]+patterns[/\\]+([\w.-]+?)\.md")
KEEP_KEYS = ("UTF", "SHA", "ISO", "RFC", "TLS", "ES")
MAX_USER, MAX_ASST = 1000, 1500   # chars kept per turn: enough to judge the friction
REPEAT_LIMIT = 5                  # same prompt this often = automated, not a person


class Redactor:
    """Replaces private details with <placeholders> before anything is written."""

    def __init__(self, home, names=()):
        user = re.split(r"[\\/]", str(home).rstrip("\\/"))[-1]
        toks = sorted({user.lower(), *(n.lower() for n in names if len(n) >= 4)}, key=len, reverse=True)
        sep = r"(?:\\{1,2}|/)"
        self.rules = [
            (r"\beyJ[\w-]+\.[\w-]+\.[\w-]+", "<token>"),
            (r"\b(?:glpat-[\w-]{10,}|gh[pousr]_\w{20,}|github_pat_\w{20,}|sk-[\w-]{16,}|xox[abp]-[\w-]{10,}|AKIA[0-9A-Z]{16})", "<token>"),
            (r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", "<email>"),
            (r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", "<uuid>"),
            (r"[A-Za-z]:%sUsers%s[^\\/\s\"'<>]+" % (sep, sep), "<home>"),
            (r"/(?:mnt/)?[a-z]/Users/[^/\s\"'<>]+", "<home>"),
            (r"/home/[^/\s\"'<>]+", "<home>"),
            (r"\b[A-Za-z]--Users-" + re.escape(user), "<home>"),
            (r"\b(?:(?:10|127)\.\d{1,3}|192\.168|172\.(?:1[6-9]|2\d|3[01]))\.\d{1,3}\.\d{1,3}\b", "<host>"),
            (r"\b(?:[\w-]+\.)+(?:local|internal|corp|lan|intra|localdomain)\b", "<host>"),
            (r"\b(?:%s)\w*" % "|".join(map(re.escape, toks)), "<user>"),
            (r"\b(?!(?:%s)-)[A-Z][A-Z0-9]{1,9}-\d+\b" % "|".join(KEEP_KEYS), "<ticket>"),
            (r"\b\d{12}\b", "<account>"),
        ]
        self.rules = [(re.compile(p, re.I if "<ticket>" != r else 0), r) for p, r in self.rules]

    def redact(self, text):
        for pat, rep in self.rules:
            text = pat.sub(rep, text)
        return text


def git_names():
    """Name parts from the global git identity, to redact alongside the username."""
    parts = []
    for key in ("user.name", "user.email"):
        try:
            out = subprocess.run(["git", "config", "--global", "--get", key], capture_output=True, text=True, timeout=5).stdout
        except (OSError, subprocess.SubprocessError):
            continue
        parts += re.split(r"[\s._@-]+", out.split("@")[0])
    return [p for p in parts if len(p) >= 4]


def load(path):
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            try:
                yield json.loads(line)
            except ValueError:
                continue


def record_text(r, kind="text"):
    c = (r.get("message") or {}).get("content")
    if isinstance(c, str):
        return c if kind == "text" else ""
    if isinstance(c, list):
        return "\n".join(b.get("text", "") for b in c if isinstance(b, dict) and b.get("type") == kind)
    return ""


def origin_kind(r):
    o = r.get("origin")
    return (o.get("kind") or "unknown") if isinstance(o, dict) else "missing"


def human_text(r):
    """The text a person typed, with harness wrappers removed; None for anything else."""
    if r.get("type") != "user" or r.get("isSidechain") or r.get("isMeta") or r.get("isCompactSummary"):
        return None
    if origin_kind(r) not in ("human", "missing") or r.get("turnOrigin") in NON_HUMAN_TURNS:
        return None
    t = NOISE_RE.sub("", HARNESS_RE.sub("", record_text(r))).strip()
    return None if not t or t.startswith(DROP_PREFIX) else t


def load_friction(wiki):
    """Extra pushback phrases from <wiki>/friction.txt (one regex per line, # comments), or None."""
    p = Path(wiki) / "friction.txt"
    if not p.exists():
        return None
    lines = [l.strip() for l in p.read_text(encoding="utf-8").splitlines()]
    pats = [l for l in lines if l and not l.startswith("#")]
    return re.compile("|".join("(?:%s)" % x for x in pats), re.I) if pats else None


def is_friction(t, extra=None):
    return bool(FRICTION.search(t) or FRICTION_START.match(t) or (extra and extra.search(t)))


def norm(t):
    return re.sub(r"\s+", " ", t.lower()).strip()


def session_files(projects, since=None, subagents=False):
    files = sorted(Path(projects).glob("**/*.jsonl" if subagents else "*/*.jsonl"))
    return [f for f in files if since is None or f.stat().st_mtime > since]


def human_turns(projects, since, stats, codex=None, source="claude"):
    """Yields (source, project, timestamp, text, assistant texts since the previous human turn)."""
    if source in ("claude", "all"):
        for f, r, t, before in claude_turns(projects, since, stats):
            yield "claude", f.parent.name, r.get("timestamp", ""), t, before
    if source in ("codex", "all") and codex:
        yield from codex_turns(codex, since, stats)


def claude_turns(projects, since, stats):
    for f in session_files(projects, since):
        recs = list(load(f))
        if any(str(r.get("entrypoint", "")).startswith("sdk") for r in recs):
            stats["files_automated"] += 1
            continue
        stats["files"] += 1
        before = []
        for r in recs:
            if r.get("type") == "assistant" and not r.get("isSidechain"):
                t = record_text(r).strip()
                if t:
                    before.append(t)
                continue
            if r.get("type") == "user" and record_text(r).strip():
                stats["origin:" + origin_kind(r)] += 1   # drift guard: a schema change shows as a zero here
            t = human_text(r)
            if t is not None:
                stats["human_turns"] += 1
                yield f, r, t, before
                before = []


def codex_files(codex, since=None, stats=None):
    """Codex rollout logs, live and archived. Compressed (.zst) logs need a non-stdlib reader: counted, skipped."""
    codex = Path(codex)
    files = sorted(codex.glob("sessions/**/rollout-*.jsonl")) + sorted(codex.glob("archived_sessions/rollout-*.jsonl"))
    if stats is not None:
        stats["codex_files_compressed_skipped"] += len(list(codex.glob("archived_sessions/*.zst")))
    return [f for f in files if since is None or f.stat().st_mtime > since]


def codex_message_text(p, kind):
    return "\n".join(b.get("text", "") for b in p.get("content") or [] if isinstance(b, dict) and b.get("type") == kind)


def codex_automated(recs):
    """True for sessions no person typed in: `codex exec`, subagents and safety reviewers."""
    meta = next((r.get("payload") or {} for r in recs if r.get("type") == "session_meta"), {})
    src = meta.get("source")
    return not isinstance(src, str) or src == "exec"


def codex_turns(codex, since, stats):
    """Turns a person typed into the Codex composer. Sessions started by `codex exec`, subagents
    and safety reviewers (source not a plain string, or "exec") are automated and skipped."""
    for f in codex_files(codex, since, stats):
        recs = list(load(f))
        meta = next((r.get("payload") or {} for r in recs if r.get("type") == "session_meta"), {})
        if codex_automated(recs):
            stats["codex_files_automated"] += 1
            continue
        stats["codex_files"] += 1
        project = re.split(r"[\\/]", str(meta.get("cwd", "")).rstrip("\\/"))[-1]
        triggers, before = {}, []
        for r in recs:
            p = r.get("payload") or {}
            if r.get("type") == "response_item" and p.get("type") == "message" and p.get("role") == "assistant":
                t = codex_message_text(p, "output_text").strip()
                if t:
                    before.append(t)
            elif p.get("type") == "task_started":
                triggers[p.get("turn_id")] = (p.get("turn_attribution") or {}).get("turn_trigger")
            elif p.get("type") == "item_completed" and (p.get("item") or {}).get("type") == "UserMessage":
                trig = triggers.get(p.get("turn_id"))
                stats["codex_trigger:%s" % trig] += 1   # drift guard, like origin:<kind> for Claude
                if trig != "composer":
                    continue
                t = NOISE_RE.sub("", HARNESS_RE.sub("", codex_message_text(p["item"], "text"))).strip()
                if t:
                    stats["human_turns"] += 1
                    yield "codex", project, r.get("timestamp", ""), t, before
                    before = []


def pairs(projects, out, since, red, codex=None, source="claude", friction=None):
    stats = collections.Counter()
    turns = list(human_turns(projects, since, stats, codex, source))
    counts = collections.Counter(norm(t) for _, _, _, t, _ in turns)
    seen, result = set(), []
    for src, project, ts, t, before in turns:
        key = norm(t)
        if not is_friction(t, friction) or key in seen:
            continue
        if counts[key] >= REPEAT_LIMIT:
            stats["repeated_dropped"] += 1
            continue
        seen.add(key)
        result.append({"ts": ts, "source": src, "project": red.redact(project),
                       "user": red.redact(t)[:MAX_USER],   # redact first: a cut token loses the prefix its rule needs
                       "assistant_before": red.redact("\n\n".join(before))[-MAX_ASST:]})
    stats["friction_pairs"] = len(result)
    res = {"stats": dict(stats), "pairs": result}
    write_json(out, "pairs.json", res)
    return res


def frontmatter(text):
    if not text.startswith("---"):
        return "", text
    end = text.find("\n---", 3)
    return (text[3:end], text[end + 4:]) if end > 0 else ("", text)


def memories(projects, out, red):
    result = []
    for p in sorted(Path(projects).glob("*/memory/*.md")):
        if p.name == "MEMORY.md":
            continue
        fm, body = frontmatter(p.read_text(encoding="utf-8", errors="replace"))
        field = lambda k: (re.search(r"^\s*%s:\s*(.+)$" % k, fm, re.M) or [None, ""])[1].strip()
        if field("type") not in ("feedback", "user"):
            continue
        result.append({"project": red.redact(p.parent.parent.name), "name": red.redact(field("name")), "type": field("type"),
                       "description": red.redact(field("description")), "body": red.redact(body.strip())})
    write_json(out, "memories.json", result)
    return result


CODEX_CALLS = {"function_call": "arguments", "custom_tool_call": "input"}


def page_reads(projects, since=None, codex=None, source="claude"):
    reads = collections.Counter()
    if source in ("codex", "all") and codex:
        for f in codex_files(codex, since):
            recs = list(load(f))
            if codex_automated(recs):   # forked subagents copy the parent's history
                continue
            for r in recs:
                p = r.get("payload") or {}
                if r.get("type") == "response_item" and p.get("type") in CODEX_CALLS:
                    reads.update(set(PAGE_REF.findall(str(p.get(CODEX_CALLS[p["type"]], "")))))
    if source not in ("claude", "all"):
        return dict(reads)
    for f in session_files(projects, since, subagents=True):
        for r in load(f):
            if r.get("type") != "assistant":
                continue
            for b in (r.get("message") or {}).get("content") or []:
                if isinstance(b, dict) and b.get("type") == "tool_use" and b.get("name") not in NO_READ_TOOLS:
                    reads.update(set(PAGE_REF.findall(json.dumps(b.get("input")))))
    return dict(reads)


def reads(projects, out, since, codex=None, source="claude"):
    months = collections.defaultdict(collections.Counter)
    for _, _, ts, t, _ in human_turns(projects, since, collections.Counter(), codex, source):
        m = months[ts[:7] or "unknown"]
        m["human"] += 1
        m["plain"] += bool(PLAIN.search(t))
    rate = {k: {"plain": v["plain"], "human": v["human"], "rate": round(v["plain"] / v["human"], 3)}
            for k, v in sorted(months.items())}
    res = {"page_reads": page_reads(projects, since, codex, source), "plain_rate": rate}
    write_json(out, "reads.json", res)
    return res


def log_lines(wiki):
    p = Path(wiki) / "log.md"
    return p.read_text(encoding="utf-8").splitlines() if p.exists() else []


def activity(wiki, projects, codex=None, source="claude"):
    rows = {p.stem: {"hits": 0, "last_hit": "", "reads": 0} for p in sorted((Path(wiki) / "patterns").glob("*.md"))}
    for line in log_lines(wiki):
        m = re.match(r"- (\d{4}-\d{2}-\d{2}) .*?hits:\s*(.*)$", line)
        for page, n in re.findall(r"([\w.-]+)\.md\s+(\d+)", m[2]) if m else []:
            row = rows.setdefault(page, {"hits": 0, "last_hit": "", "reads": 0})
            row["hits"] += int(n)
            row["last_hit"] = max(row["last_hit"], m[1])
    for page, n in page_reads(projects, None, codex, source).items():
        if page in rows:
            rows[page]["reads"] = n
    return rows


def insights(usage, wiki, everything):
    if not Path(usage).is_dir():
        return []
    dates = [m[1] for m in (re.match(r"- (\d{4}-\d{2}-\d{2})", l) for l in log_lines(wiki)) if m]
    cutoff = None if everything or not dates else max(dates)
    files = [p for p in sorted(Path(usage).rglob("*")) if p.is_file()]
    day = lambda p: dt.date.fromtimestamp(p.stat().st_mtime).isoformat()
    return [str(p) for p in files if cutoff is None or day(p) > cutoff]


def size(wiki, summary):
    checks = [(Path(summary), BUDGETS["summary"]), (Path(wiki) / "index.md", BUDGETS["index"])]
    checks += [(p, BUDGETS["page"]) for p in sorted((Path(wiki) / "patterns").glob("*.md"))]
    over = 0
    for path, limit in checks:
        if path.exists():
            n = len(path.read_text(encoding="utf-8").splitlines())
            over += n > limit
            print("%-4s %3d/%d  %s" % ("OVER" if n > limit else "ok", n, limit, path))
    return 1 if over else 0


def scan(paths, red):
    """Lines a page draft would lose to redaction: names, hosts or secrets to paraphrase away."""
    hits = []
    for p in map(Path, paths):
        for i, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            if red.redact(line) != line:
                hits.append("%s:%d: %s" % (p, i, red.redact(line)))
    return hits


def state_file(wiki):
    return Path(wiki) / ".state.json"


def load_since(wiki):
    p = state_file(wiki)
    return json.loads(p.read_text(encoding="utf-8")).get("last_run") if p.exists() else None


def load_state(wiki):
    p = state_file(wiki)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def save_state(wiki, state):
    p = state_file(wiki)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(state), encoding="utf-8")


def mark_read(wiki, start):
    """pairs and reads note when they started; commit saves that time, so a session that
    changes while the user reviews the proposals is read again next run."""
    state = load_state(wiki)
    state["pending"] = min(start, state.get("pending", start))
    save_state(wiki, state)


def commit(wiki):
    state = load_state(wiki)
    save_state(wiki, {"last_run": state.get("pending", dt.datetime.now(dt.timezone.utc).timestamp())})


def write_json(out, name, data):
    Path(out).mkdir(parents=True, exist_ok=True)
    (Path(out) / name).write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")   # -I ignores PYTHONIOENCODING; Windows consoles default to cp1252
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--home", default=os.environ.get("CLAUDE_HOME") or str(Path.home() / ".claude"),
                    help="Claude config dir (default $CLAUDE_HOME, then ~/.claude)")
    ap.add_argument("--wiki", help="wiki dir (default HOME/steering)")
    ap.add_argument("--summary", help="always-loaded summary (default HOME/rules/steering.md)")
    ap.add_argument("--name", action="append", default=[], help="extra name to redact")
    ap.add_argument("--codex-home", default=os.environ.get("CODEX_HOME") or str(Path.home() / ".codex"),
                    help="Codex config dir (default $CODEX_HOME, then ~/.codex)")
    ap.add_argument("--source", choices=("claude", "codex", "all"), default="all", help="whose transcripts to read")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for cmd in ("pairs", "reads"):
        s = sub.add_parser(cmd)
        s.add_argument("out")
        s.add_argument("--all", action="store_true", help="every transcript, not only those changed since commit")
    sub.add_parser("memories").add_argument("out")
    sub.add_parser("insights").add_argument("--all", action="store_true")
    sub.add_parser("scan").add_argument("files", nargs="+")
    for cmd in ("activity", "size", "commit"):
        sub.add_parser(cmd)
    a = ap.parse_args(argv)
    home = Path(a.home)
    wiki = Path(a.wiki) if a.wiki else home / "steering"
    projects = home / "projects"
    since = None if getattr(a, "all", True) else load_since(wiki)
    red = Redactor(Path.home(), git_names() + a.name)
    cx = Path(a.codex_home)
    if a.cmd in ("pairs", "reads"):
        mark_read(wiki, dt.datetime.now(dt.timezone.utc).timestamp())
    if a.cmd == "pairs":
        print(json.dumps(pairs(projects, a.out, since, red, cx, a.source, load_friction(wiki))["stats"], indent=1))
    elif a.cmd == "memories":
        print(len(memories(projects, a.out, red)), "feedback/user memories")
    elif a.cmd == "reads":
        res = reads(projects, a.out, since, cx, a.source)
        print(json.dumps({"page_reads": res["page_reads"], "plain_rate": res["plain_rate"]}, indent=1))
    elif a.cmd == "activity":
        for page, row in activity(wiki, projects, cx, a.source).items():
            print("%-28s hits %3d  last %-10s  reads %d" % (page, row["hits"], row["last_hit"] or "-", row["reads"]))
    elif a.cmd == "insights":
        print("\n".join(insights(home / "usage-data", wiki, a.all)) or "no new /insights reports")
    elif a.cmd == "size":
        return size(wiki, Path(a.summary) if a.summary else home / "rules" / "steering.md")
    elif a.cmd == "scan":
        hits = scan(a.files, red)
        print("\n".join(hits) or "nothing to redact")
        return 1 if hits else 0
    elif a.cmd == "commit":
        commit(wiki)
    return 0


if __name__ == "__main__":
    sys.exit(main())
