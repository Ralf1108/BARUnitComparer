"""lua_tables.py: a small reader of the Lua tables of the game's unit files, for exporter/check_sources.py (no Lua needed).

It reads what most unit files are: `local x = ...` lines and `return { ... }` with literals, tables, + - * / % ^ .. and math.*.
A file with more Lua (a loop, a function, Spring.GetModOptions, VFS.Include) raises Fail: its values exist only in the running game."""
import re, math
TOK = re.compile(r'''
 (?P<ws>\s+) | (?P<lcom>--\[(?P<eq>=*)\[.*?\](?P=eq)\]) | (?P<com>--[^\n]*) |
 (?P<lstr>\[(?P<eq2>=*)\[.*?\](?P=eq2)\]) | (?P<str>"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*') |
 (?P<num>0[xX][0-9a-fA-F]+|(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?) |
 (?P<name>[A-Za-z_][A-Za-z_0-9]*) | (?P<op>\.\.|==|~=|<=|>=|[{}\[\]()=,;.+\-*/^%\#<>:])''', re.S | re.X)
class Fail(Exception): pass
def tokens(s):
    out, i = [], 0
    while i < len(s):
        m = TOK.match(s, i)
        if not m: raise Fail(f'char {s[i]!r} at {i}')
        i = m.end(); k = m.lastgroup
        if m.group('ws') is not None or m.group('com') is not None or m.group('lcom') is not None: continue
        if m.group('lstr') is not None: out.append(('str', re.sub(r'^\[=*\[\n?|\]=*\]$', '', m.group('lstr')))); continue
        if m.group('str') is not None: out.append(('str', bytes(m.group('str')[1:-1], 'utf-8').decode('unicode_escape', 'ignore'))); continue
        if m.group('num') is not None:
            t = m.group('num'); out.append(('num', int(t, 16) if t[:2].lower() == '0x' else float(t))); continue
        if m.group('name') is not None: out.append(('name', m.group('name'))); continue
        out.append(('op', m.group('op')))
    out.append(('eof', None)); return out
MATH = {'floor': math.floor, 'ceil': math.ceil, 'max': max, 'min': min, 'sqrt': math.sqrt, 'abs': abs, 'pi': math.pi, 'huge': math.inf}
class P:
    def __init__(s, src): s.t = tokens(src); s.i = 0; s.env = {}
    def peek(s, k=0): return s.t[s.i + k]
    def take(s, v=None):
        t = s.t[s.i]
        if v is not None and t[1] != v: raise Fail(f'expected {v} got {t}')
        s.i += 1; return t
    def chunk(s):
        while s.peek()[0] != 'eof':
            t = s.peek()
            if t == ('name', 'local'):
                s.take(); names = [s.take()[1]]
                while s.peek() == ('op', ','): s.take(); names.append(s.take()[1])
                if s.peek() == ('op', '='):
                    s.take(); vals = [s.expr()]
                    while s.peek() == ('op', ','): s.take(); vals.append(s.expr())
                    for n, v in zip(names, vals): s.env[n] = v
                if s.peek() == ('op', ';'): s.take()
            elif t == ('name', 'return'):
                s.take(); return s.expr()
            else: raise Fail(f'statement {t}')
        raise Fail('no return')
    BIN = {'+': 1, '-': 1, '*': 2, '/': 2, '%': 2, '^': 4, '..': 0}
    def expr(s, prec=0):
        left = s.unary()
        while True:
            t = s.peek()
            if t[0] != 'op' or t[1] not in s.BIN or s.BIN[t[1]] < prec: return left
            op = s.take()[1]; right = s.expr(s.BIN[op] + (0 if op == '^' else 1))
            try:
                left = {'+': lambda a, b: a + b, '-': lambda a, b: a - b, '*': lambda a, b: a * b, '/': lambda a, b: a / b,
                        '%': lambda a, b: a % b, '^': lambda a, b: a ** b, '..': lambda a, b: f'{a}{b}'}[op](left, right)
            except Exception as e: raise Fail(f'op {op}: {e}')
    def unary(s):
        if s.peek() == ('op', '-'): s.take(); v = s.unary(); return -v
        if s.peek() == ('name', 'not'): s.take(); return not s.unary()
        return s.postfix(s.atom())
    def postfix(s, v):
        while True:
            t = s.peek()
            if t == ('op', '.'): s.take(); k = s.take()[1]; v = v[k] if isinstance(v, dict) and k in v else (_ for _ in ()).throw(Fail(f'field {k}'))
            elif t == ('op', '(') and callable(v):
                s.take(); args = []
                while s.peek() != ('op', ')'):
                    args.append(s.expr())
                    if s.peek() == ('op', ','): s.take()
                s.take(')'); v = v(*args)
            else: return v
    def atom(s):
        k, v = s.take()
        if k in ('num', 'str'): return v
        if k == 'name':
            if v == 'true': return True
            if v == 'false': return False
            if v == 'nil': return None
            if v == 'math': return MATH
            if v in s.env: return s.env[v]
            raise Fail(f'name {v}')
        if v == '(': e = s.expr(); s.take(')'); return e
        if v == '{': return s.table()
        raise Fail(f'atom {v}')
    def table(s):
        d, n = {}, 1
        while s.peek() != ('op', '}'):
            if s.peek() == ('op', '['):
                s.take(); key = s.expr(); s.take(']'); s.take('='); d[key] = s.expr()
            elif s.peek()[0] == 'name' and s.peek(1) == ('op', '='):
                key = s.take()[1]; s.take('='); d[key] = s.expr()
            else: d[n] = s.expr(); n += 1
            if s.peek()[1] in (',', ';'): s.take()
        s.take('}'); return d
def parse(src): return P(src).chunk()
