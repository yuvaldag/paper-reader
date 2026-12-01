#!/usr/bin/env python3
"""Watch one paper of this library for questions, revision requests and proof-analysis requests saved in the app.

A Claude Code session runs `watch --paper <slug>` in the background. The script costs no tokens
while it waits; when something on that paper is waiting for an answer it prints what and exits,
which wakes the session up. The session handles it and starts the same command again.
A session can watch several papers (one background command per paper).

No two sessions watch the same paper: `.watch/locks/<slug>.json` records who watches it:
  owner  - the id of the watching session (from `newid`)
  state  - "watching" (script running), "handling" (the session is answering), or "stopped"
  beat   - last sign of life (the script refreshes it every 20 s)
  host, pid - where the script runs, so a dead script on this computer is noticed at once
A paper counts as watched if its lock is "watching" with a beat younger than 60 s (and, on this
computer, the process still exists), or "handling" with a beat younger than 15 minutes.
Locks change only under a small mutex (a directory created atomically), so two sessions that
start at the same moment cannot both win.

Commands:
  newid                                 print a new session id (run once per session, keep it)
  status [--paper SLUG]                 who watches which paper (exit 0 if SLUG is watched, 1 if not)
  pending [--paper SLUG]                list questions / revision requests waiting for an answer
  watch --paper SLUG --owner ID         watch SLUG as ID; exits when something is waiting
  watch --paper SLUG --owner ID --takeover    take the paper over from another session
  stop --owner ID [--paper SLUG]        stop watching SLUG (or all papers of ID)

Exit codes of `watch`: 0 = something is waiting (listed on stdout), 3 = another session watches
this paper, 4 = another session took it over, 2 = no such paper, 1 = error.
"""
import argparse, json, os, re, signal, socket, sys, time, uuid

LIB = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(LIB, '.watch')
LOCKS = os.path.join(W, 'locks')
MUTEX = os.path.join(W, 'mutex')
PAPERS = os.path.join(LIB, 'papers')
BEAT, FRESH, HANDLING, POLL, SETTLE = 20, 60, 15 * 60, 3, 2

def now():
    return time.time()

def stamp(t):
    return time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(t))

def lock_path(slug):
    return os.path.join(LOCKS, slug + '.json')

def read_lock(slug):
    try:
        with open(lock_path(slug)) as f:
            return json.load(f)
    except Exception:
        return None

def write_lock(slug, s):
    os.makedirs(LOCKS, exist_ok=True)
    tmp = lock_path(slug) + '.%d.tmp' % os.getpid()
    with open(tmp, 'w') as f:
        json.dump(s, f, indent=1)
    os.replace(tmp, lock_path(slug))

def pid_alive(pid):
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except Exception:
        return True

def is_active(s, me=None):
    """True if a session other than `me` is watching (or answering for) this paper right now."""
    if not s or s.get('owner') == me or s.get('state') not in ('watching', 'handling'):
        return False
    age = now() - s.get('beat', 0)
    if s['state'] == 'handling':
        return age < HANDLING
    if s.get('host') == socket.gethostname() and s.get('pid') and not pid_alive(s['pid']):
        return False
    return age < FRESH

class Mutex:
    def __enter__(self):
        os.makedirs(W, exist_ok=True)
        for _ in range(100):
            try:
                os.mkdir(MUTEX)
                return self
            except FileExistsError:
                try:
                    if now() - os.path.getmtime(MUTEX) > 10:   # left behind by a crash
                        os.rmdir(MUTEX)
                        continue
                except FileNotFoundError:
                    continue
                time.sleep(0.1)
        raise SystemExit('could not lock ' + MUTEX)
    def __exit__(self, *a):
        try:
            os.rmdir(MUTEX)
        except FileNotFoundError:
            pass

# ---- what is waiting ----
HEAD = re.compile(r'^##[ \t]+(Question|Answer|Follow-?up)[ \t]*:?[ \t]*$', re.M | re.I)

def strip_frontmatter(t):
    m = re.match(r'---\n.*?\n---[ \t]*\n?', t, re.S)
    return t[m.end():] if m else t

def disc_open(text):
    body = strip_frontmatter(text.replace('\r', ''))
    heads = list(HEAD.finditer(body))
    if not heads:
        return bool(body.strip())
    last = heads[-1]
    if last.group(1).lower() != 'answer':
        return True                                   # a question with no "## Answer" after it
    return not body[last.end():].strip()              # the last answer is empty

def edit_open(text):
    body = strip_frontmatter(text.replace('\r', ''))
    m = re.search(r'^##[ \t]+Done[ \t]*$', body, re.M)
    return bool(re.search(r'^##[ \t]+Request', body, re.M)) and (not m or not body[m.end():].strip())

def proof_open(text):
    try:
        j = json.loads(text)
    except Exception:
        return False                                  # half-written or broken: not a request
    if not isinstance(j, dict):
        return False
    if j.get('status') != 'done':
        return True                                   # a requested analysis not written yet
    return any(isinstance(r, dict) and not str(r.get('done', '')).strip() for r in (j.get('requests') or []))

def papers():
    try:
        return sorted(n for n in os.listdir(PAPERS) if os.path.isdir(os.path.join(PAPERS, n)) and not n.startswith('.'))
    except FileNotFoundError:
        return []

def pending(slugs):
    out = []
    for slug in slugs:
        for sub, ext, test, kind in (('discussion', '.md', disc_open, 'question'), ('edits', '.md', edit_open, 'revision'),
                                     ('proofs', '.json', proof_open, 'proof')):
            d = os.path.join(PAPERS, slug, sub)
            try:
                names = sorted(n for n in os.listdir(d) if n.endswith(ext))
            except (FileNotFoundError, NotADirectoryError):
                continue
            for n in names:
                try:
                    with open(os.path.join(d, n), encoding='utf-8') as f:
                        if test(f.read()):
                            out.append((kind, 'papers/%s/%s/%s' % (slug, sub, n)))
                except Exception:
                    pass
    return out

# ---- commands ----
def describe(s):
    return 'session %s on %s, %s since %s (last sign of life %s)' % (
        s.get('owner'), s.get('host'), s.get('state'), stamp(s.get('since', 0)), stamp(s.get('beat', 0)))

def cmd_newid(a):
    print(uuid.uuid4().hex[:8])
    return 0

def cmd_status(a):
    if a.paper:
        s = read_lock(a.paper)
        if is_active(s):
            print('ACTIVE %s: watched by %s' % (a.paper, describe(s)))
            return 0
        print('NONE %s: no session is watching this paper.' % a.paper)
        return 1
    any_ = False
    for slug in papers():
        s = read_lock(slug)
        if is_active(s):
            any_ = True
            print('ACTIVE %s: watched by %s' % (slug, describe(s)))
    if not any_:
        print('NONE: no paper is being watched.')
    return 0

def cmd_pending(a):
    found = pending([a.paper] if a.paper else papers())
    for kind, path in found:
        print('%s\t%s' % (kind, path))
    if not found:
        print('NOTHING: no open questions, revision requests or proof-analysis requests.')
    return 0

def cmd_watch(a):
    slug, owner = a.paper, a.owner
    if not os.path.isdir(os.path.join(PAPERS, slug)):
        print('NO_PAPER: papers/%s does not exist.' % slug); return 2
    with Mutex():
        s = read_lock(slug)
        if is_active(s, owner) and not a.takeover:
            print('BUSY %s: another session is already watching this paper: %s' % (slug, describe(s)))
            print('Do not start a second watcher for it.')
            return 3
        since = s.get('since', now()) if s and s.get('owner') == owner else now()
        write_lock(slug, {'paper': slug, 'owner': owner, 'state': 'watching', 'host': socket.gethostname(),
                          'pid': os.getpid(), 'since': since, 'beat': now()})

    def stop(*_):
        with Mutex():
            s = read_lock(slug)
            if s and s.get('owner') == owner and s.get('pid') == os.getpid():
                s.update(state='stopped', beat=now()); write_lock(slug, s)
        sys.exit(1)
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGHUP, stop)

    last_beat = now()
    try:
        while True:
            found = pending([slug])
            if found:
                time.sleep(SETTLE)                     # let the app finish writing
                found = pending([slug]) or found
                with Mutex():
                    s = read_lock(slug)
                    if not s or s.get('owner') != owner:
                        print('LOST %s: another session took over this paper.' % slug); return 4
                    s.update(state='handling', pid=None, beat=now()); write_lock(slug, s)
                print('PENDING paper=%s owner=%s (%d item%s)' % (slug, owner, len(found), '' if len(found) == 1 else 's'))
                for kind, path in found:
                    print('%s\t%s' % (kind, path))
                print('Handle these, then run in the background: python3 .watch/watcher.py watch --paper %s --owner %s' % (slug, owner))
                return 0
            if now() - last_beat >= BEAT:
                with Mutex():
                    s = read_lock(slug)
                    if not s or s.get('owner') != owner:
                        print('LOST %s: another session took over this paper.' % slug); return 4
                    s['beat'] = last_beat = now(); write_lock(slug, s)
            time.sleep(POLL)
    except KeyboardInterrupt:
        stop()

def cmd_stop(a):
    done = []
    with Mutex():
        for slug in ([a.paper] if a.paper else papers()):
            s = read_lock(slug)
            if s and s.get('owner') == a.owner and s.get('state') != 'stopped':
                s.update(state='stopped', beat=now()); write_lock(slug, s); done.append(slug)
    print('STOPPED ' + ', '.join(done) if done else 'NOT_OWNER: this session is not watching that.')
    return 0 if done else 1

def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest='cmd', required=True)
    sub.add_parser('newid')
    for name in ('status', 'pending'):
        x = sub.add_parser(name); x.add_argument('--paper')
    w = sub.add_parser('watch')
    w.add_argument('--paper', required=True); w.add_argument('--owner', required=True); w.add_argument('--takeover', action='store_true')
    s = sub.add_parser('stop'); s.add_argument('--owner', required=True); s.add_argument('--paper')
    a = p.parse_args()
    sys.exit({'newid': cmd_newid, 'status': cmd_status, 'pending': cmd_pending, 'watch': cmd_watch, 'stop': cmd_stop}[a.cmd](a))

if __name__ == '__main__':
    main()
