"""A small YAML subset parser and writer, standard library only.

Enough for Obsidian-style front matter and the vault's config files:
block mappings and sequences (nested by indentation), sequences of mappings,
flow collections ([a, b], {k: v}), plain / single-quoted / double-quoted
scalars, literal (|) and folded (>) block scalars, and # comments.
Not supported (on purpose): anchors, aliases, tags, multi-document streams.

Dates stay strings ("2026-12-17"), so ISO dates compare correctly as text.
"""
import json
import re

__all__ = ["loads", "dumps", "dump_value", "YamlError"]


class YamlError(ValueError):
    pass


_INT = re.compile(r"^[-+]?(0|[1-9][0-9_]*)$")
_FLOAT = re.compile(r"^[-+]?([0-9][0-9_]*)?\.[0-9]+([eE][-+]?[0-9]+)?$")


def _strip_comment(line):
    """Remove a trailing # comment that is not inside quotes."""
    out = []
    quote = None
    i = 0
    while i < len(line):
        c = line[i]
        if quote:
            out.append(c)
            if quote == '"' and c == "\\" and i + 1 < len(line):
                out.append(line[i + 1])
                i += 2
                continue
            if c == quote:
                if quote == "'" and i + 1 < len(line) and line[i + 1] == "'":
                    out.append("'")
                    i += 2
                    continue
                quote = None
        else:
            if c in ("'", '"') and (i == 0 or line[i - 1] in " \t[{,:-"):
                quote = c
            elif c == "#" and (i == 0 or line[i - 1] in " \t"):
                break
            out.append(c)
        i += 1
    return "".join(out).rstrip()


def _scalar(text):
    t = text.strip()
    if t == "" or t == "~" or t.lower() == "null":
        return None
    low = t.lower()
    if low == "true":
        return True
    if low == "false":
        return False
    if t[0] == '"':
        return _parse_double(t, 0)[0]
    if t[0] == "'":
        return _parse_single(t, 0)[0]
    if _INT.match(t):
        try:
            return int(t.replace("_", ""))
        except ValueError:
            return t
    if _FLOAT.match(t):
        try:
            return float(t.replace("_", ""))
        except ValueError:
            return t
    return t


def _parse_double(s, i):
    assert s[i] == '"'
    i += 1
    out = []
    while i < len(s):
        c = s[i]
        if c == "\\":
            i += 1
            if i >= len(s):
                break
            e = s[i]
            if e == "n":
                out.append("\n")
            elif e == "t":
                out.append("\t")
            elif e == "r":
                out.append("\r")
            elif e == "u" and i + 4 < len(s):
                out.append(chr(int(s[i + 1:i + 5], 16)))
                i += 4
            elif e == "0":
                out.append("\0")
            else:
                out.append(e)
            i += 1
            continue
        if c == '"':
            return "".join(out), i + 1
        out.append(c)
        i += 1
    raise YamlError("unterminated double-quoted string: %s" % s)


def _parse_single(s, i):
    assert s[i] == "'"
    i += 1
    out = []
    while i < len(s):
        c = s[i]
        if c == "'":
            if i + 1 < len(s) and s[i + 1] == "'":
                out.append("'")
                i += 2
                continue
            return "".join(out), i + 1
        out.append(c)
        i += 1
    raise YamlError("unterminated single-quoted string: %s" % s)


class _Flow(object):
    """Recursive-descent parser for flow collections."""

    def __init__(self, s):
        self.s = s
        self.i = 0

    def ws(self):
        while self.i < len(self.s) and self.s[self.i] in " \t\r\n":
            self.i += 1

    def value(self, in_map_key=False):
        self.ws()
        if self.i >= len(self.s):
            return None
        c = self.s[self.i]
        if c == "[":
            return self.seq()
        if c == "{":
            return self.mapping()
        if c == '"':
            v, self.i = _parse_double(self.s, self.i)
            return v
        if c == "'":
            v, self.i = _parse_single(self.s, self.i)
            return v
        start = self.i
        stops = ",]}" + (":" if in_map_key else "")
        while self.i < len(self.s):
            ch = self.s[self.i]
            if ch in stops:
                if ch == ":" and in_map_key:
                    nxt = self.s[self.i + 1] if self.i + 1 < len(self.s) else " "
                    if nxt not in " \t,}]":
                        self.i += 1
                        continue
                break
            self.i += 1
        return _scalar(self.s[start:self.i])

    def seq(self):
        self.i += 1
        out = []
        while True:
            self.ws()
            if self.i >= len(self.s):
                raise YamlError("unterminated flow sequence: %s" % self.s)
            if self.s[self.i] == "]":
                self.i += 1
                return out
            out.append(self.value())
            self.ws()
            if self.i < len(self.s) and self.s[self.i] == ",":
                self.i += 1

    def mapping(self):
        self.i += 1
        out = {}
        while True:
            self.ws()
            if self.i >= len(self.s):
                raise YamlError("unterminated flow mapping: %s" % self.s)
            if self.s[self.i] == "}":
                self.i += 1
                return out
            k = self.value(in_map_key=True)
            self.ws()
            v = None
            if self.i < len(self.s) and self.s[self.i] == ":":
                self.i += 1
                v = self.value()
            out[str(k) if k is not None else ""] = v
            self.ws()
            if self.i < len(self.s) and self.s[self.i] == ",":
                self.i += 1


def _inline(text):
    t = text.strip()
    if t.startswith("[") or t.startswith("{"):
        f = _Flow(t)
        v = f.value()
        f.ws()
        if f.i != len(t):
            raise YamlError("unexpected text after flow collection: %s" % t)
        return v
    return _scalar(t)


def _split_key(content):
    """Split 'key: value' (outside quotes/brackets). Returns (key, rest) or None."""
    quote = None
    depth = 0
    i = 0
    if content.startswith('"'):
        _, j = _parse_double(content, 0)
        if j < len(content) and content[j] == ":" and (j + 1 == len(content) or content[j + 1] in " \t"):
            return _parse_double(content, 0)[0], content[j + 1:].strip()
        return None
    if content.startswith("'"):
        _, j = _parse_single(content, 0)
        if j < len(content) and content[j] == ":" and (j + 1 == len(content) or content[j + 1] in " \t"):
            return _parse_single(content, 0)[0], content[j + 1:].strip()
        return None
    while i < len(content):
        c = content[i]
        if quote:
            if c == quote:
                quote = None
        elif c in "'\"" and i > 0 and content[i - 1] in " ":
            quote = c
        elif c in "[{":
            depth += 1
        elif c in "]}":
            depth -= 1
        elif c == ":" and depth == 0 and (i + 1 == len(content) or content[i + 1] in " \t"):
            return content[:i].strip(), content[i + 1:].strip()
        i += 1
    return None


class _Parser(object):
    def __init__(self, text):
        self.raw = text.replace("\r\n", "\n").replace("\t", "  ").split("\n")
        self.toks = []  # [indent, content, raw_index]
        for n, line in enumerate(self.raw):
            stripped = _strip_comment(line)
            if not stripped.strip():
                continue
            indent = len(stripped) - len(stripped.lstrip(" "))
            self.toks.append([indent, stripped.strip(), n])
        self.k = 0

    def parse(self):
        if not self.toks:
            return None
        v = self.block(self.toks[0][0])
        if self.k < len(self.toks):
            raise YamlError("could not parse line %d: %s" % (self.toks[self.k][2] + 1, self.raw[self.toks[self.k][2]]))
        return v

    def is_seq(self, content):
        return content == "-" or content.startswith("- ")

    def block(self, indent):
        ind, content, _ = self.toks[self.k]
        if self.is_seq(content):
            return self.sequence(ind)
        if _split_key(content) is None:
            self.k += 1
            return _inline(content)
        return self.mapping(ind)

    def block_scalar(self, style, key_indent, raw_index):
        lines = []
        j = raw_index + 1
        block_indent = None
        while j < len(self.raw):
            line = self.raw[j].replace("\t", "  ")
            if line.strip() == "":
                lines.append("")
                j += 1
                continue
            ind = len(line) - len(line.lstrip(" "))
            if ind <= key_indent:
                break
            if block_indent is None:
                block_indent = ind
            lines.append(line[block_indent:] if ind >= block_indent else line.lstrip())
            j += 1
        while self.k < len(self.toks) and self.toks[self.k][2] < j:
            self.k += 1
        while lines and lines[-1] == "":
            lines.pop()
        keep = style.endswith("+")
        strip = style.endswith("-")
        if style.startswith(">"):
            text = ""
            for ln in lines:
                if ln == "":
                    text += "\n"
                elif text and not text.endswith("\n"):
                    text += " " + ln
                else:
                    text += ln
        else:
            text = "\n".join(lines)
        if not strip:
            text += "\n"
        if keep:
            pass
        return text

    def mapping(self, indent):
        out = {}
        while self.k < len(self.toks):
            ind, content, rawn = self.toks[self.k]
            if ind < indent:
                break
            if ind > indent:
                raise YamlError("bad indentation at line %d: %s" % (rawn + 1, self.raw[rawn]))
            if self.is_seq(content):
                break
            kv = _split_key(content)
            if kv is None:
                raise YamlError("expected 'key: value' at line %d: %s" % (rawn + 1, self.raw[rawn]))
            key, rest = kv
            self.k += 1
            if rest in ("|", "|-", "|+", ">", ">-", ">+"):
                out[key] = self.block_scalar(rest, ind, rawn)
            elif rest == "":
                if self.k < len(self.toks):
                    nind, ncontent, _ = self.toks[self.k]
                    if nind > ind:
                        out[key] = self.block(nind)
                    elif nind == ind and self.is_seq(ncontent):
                        out[key] = self.sequence(nind)
                    else:
                        out[key] = None
                else:
                    out[key] = None
            else:
                out[key] = _inline(rest)
        return out

    def sequence(self, indent):
        out = []
        while self.k < len(self.toks):
            ind, content, rawn = self.toks[self.k]
            if ind != indent or not self.is_seq(content):
                break
            item = content[1:].lstrip()
            if item == "":
                self.k += 1
                if self.k < len(self.toks) and self.toks[self.k][0] > ind:
                    out.append(self.block(self.toks[self.k][0]))
                else:
                    out.append(None)
                continue
            offset = len(content) - len(item)
            if not (item.startswith("[") or item.startswith("{") or item[0] in "'\"") and _split_key(item) is not None:
                # "- key: value" starts a mapping whose keys sit at indent + offset
                self.toks[self.k] = [ind + offset, item, rawn]
                out.append(self.mapping(ind + offset))
            elif item[0] in "'\"" and _split_key(item) is not None:
                self.toks[self.k] = [ind + offset, item, rawn]
                out.append(self.mapping(ind + offset))
            elif self.is_seq(item):
                self.toks[self.k] = [ind + offset, item, rawn]
                out.append(self.sequence(ind + offset))
            else:
                self.k += 1
                out.append(_inline(item))
        return out


def loads(text):
    """Parse YAML text (subset). Returns None for an empty document."""
    return _Parser(text or "").parse()


# ---------------------------------------------------------------- writer

_NEEDS_QUOTE = re.compile(r"^[\s\-?:,\[\]{}#&*!|>'\"%@`]|[\s]$|: | #|^$")


def _quote_str(s):
    if s == "":
        return '""'
    low = s.lower()
    if (_NEEDS_QUOTE.search(s) or low in ("true", "false", "null", "yes", "no", "on", "off", "~")
            or _INT.match(s) or _FLOAT.match(s) or "\n" in s or s.endswith(":")):
        return json.dumps(s, ensure_ascii=False)
    return s


def _flow_str(s):
    if s == "" or re.search(r"[,\[\]{}:#'\"]", s) or s != s.strip():
        return json.dumps(s, ensure_ascii=False)
    return _quote_str(s)


def dump_value(v, flow=False):
    """One value on one line (flow style for collections)."""
    if v is None:
        return ""  if not flow else "null"
    if v is True:
        return "true"
    if v is False:
        return "false"
    if isinstance(v, (int, float)):
        return repr(v) if isinstance(v, float) else str(v)
    if isinstance(v, str):
        return _flow_str(v) if flow else _quote_str(v)
    if isinstance(v, (list, tuple)):
        return "[" + ", ".join(dump_value(x, True) for x in v) + "]"
    if isinstance(v, dict):
        return "{" + ", ".join("%s: %s" % (_flow_str(str(k)), dump_value(x, True)) for k, x in v.items()) + "}"
    return _quote_str(str(v))


def _is_scalar(v):
    return v is None or isinstance(v, (str, int, float, bool))


def _dump(obj, indent, lines, width=100):
    pad = " " * indent
    for k, v in obj.items():
        key = _quote_str(str(k))
        if isinstance(v, str) and "\n" in v:
            lines.append("%s%s: |-" % (pad, key) if not v.endswith("\n") else "%s%s: |" % (pad, key))
            for ln in v.rstrip("\n").split("\n"):
                lines.append(pad + "  " + ln if ln else "")
        elif _is_scalar(v):
            val = dump_value(v)
            lines.append(("%s%s: %s" % (pad, key, val)).rstrip())
        elif isinstance(v, (list, tuple)):
            flat = dump_value(v)
            if not v:
                lines.append("%s%s: []" % (pad, key))
            elif all(_is_scalar(x) for x in v) and len(flat) + indent + len(key) < width:
                lines.append("%s%s: %s" % (pad, key, flat))
            else:
                lines.append("%s%s:" % (pad, key))
                for item in v:
                    if isinstance(item, dict) and item:
                        sub = []
                        _dump(item, indent + 4, sub, width)
                        first = sub[0][indent + 4:]
                        lines.append("%s  - %s" % (pad, first))
                        lines.extend(sub[1:])
                    else:
                        lines.append("%s  - %s" % (pad, dump_value(item, flow=not _is_scalar(item))))
        elif isinstance(v, dict):
            flat = dump_value(v)
            if not v:
                lines.append("%s%s: {}" % (pad, key))
            elif all(_is_scalar(x) for x in v.values()) and len(flat) + indent + len(key) < width:
                lines.append("%s%s: %s" % (pad, key, flat))
            else:
                lines.append("%s%s:" % (pad, key))
                _dump(v, indent + 2, lines, width)
        else:
            lines.append("%s%s: %s" % (pad, key, _quote_str(str(v))))


def dumps(obj):
    """Write a mapping as block YAML (short collections stay on one line)."""
    if not isinstance(obj, dict):
        return dump_value(obj) + "\n"
    lines = []
    _dump(obj, 0, lines)
    return "\n".join(lines) + "\n"
