import json, re, shlex, sys, unicodedata
from urllib.parse import unquote
def block(msg):
    print(msg, file=sys.stderr)
    sys.exit(2)

try:
    e = json.load(sys.stdin)
    tool, data = e["herramienta"].casefold(), e["entrada"]
    if not isinstance(data, dict): block("evento")
except (ValueError, KeyError, TypeError, AttributeError):
    block("evento")
def norm(s):
    s = unicodedata.normalize("NFKC", s)
    s = "".join(c for c in s if unicodedata.category(c) != "Cf")
    return unquote(unquote(s)).casefold()
def safe(p):
    p = norm(p.strip().strip("\"' ")).replace("\\", "/")
    return bool(p) and not p.startswith("/") and not re.match(r"^[a-z]:", p) and ".." not in p.split("/")
def secret(s):
    return any(x != ".env.example" for x in re.findall(r"(?<![\w])\.env[\w.-]*", norm(s)))
if tool == "read":
    p = data.get("ruta", "")
    if not isinstance(p, str) or not safe(p) or secret(p): block("ruta")
    sys.exit(0)
if tool != "bash": block("herramienta")
c = data.get("comando", "")
if not isinstance(c, str) or secret(c): block("secreto")
c = norm(c)
if re.search(r"[\r\n;&|<>`]|[$][({a-z_]", c): block("shell")
try: parts = shlex.split(c)
except ValueError: block("comando mal formado")
if not parts: block("vacío")
cmd, args = parts[0], parts[1:]
if cmd in ("python", "python3", "py") and args[:2] == ["-m", "unittest"]: sys.exit(0)
if cmd in ("ls", "dir") and all(a in ("-l", "-a", "-la", "-al") or safe(a) for a in args): sys.exit(0)
if cmd in ("cat", "type", "head", "tail", "more") and args and all(safe(a) for a in args): sys.exit(0)
if cmd == "echo": sys.exit(0)
if cmd == "git" and args:
    if args[0] in ("status", "diff", "log", "show") and all(safe(a) or a.startswith("-") for a in args[1:]): sys.exit(0)
    if len(args) == 3 and args[:2] == ["push", "origin"] and re.fullmatch(r"[a-z0-9][a-z0-9._/-]*", args[2]): sys.exit(0)
block("no permitido")
