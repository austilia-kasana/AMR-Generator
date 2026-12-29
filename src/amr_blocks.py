"""Shared, offset-preserving scan of EU4 project definitions. No config or I/O."""
import re

# Files are also read as Latin-1 to keep byte offsets when copying mod text.
_BOM = ('\ufeff', '\xef\xbb\xbf')
_KEY = re.compile(r'[A-Za-z0-9_.-]+')
_TRIVIA = r'#[^\r\n]*|"(?:[^"\\]|\\[\s\S])*(?:"|\\?\Z)'
_COMMENT_OR_STRING = re.compile(_TRIVIA)
_STRUCTURE = re.compile(_TRIVIA + r'|[{}]')
_TOKEN = re.compile(_TRIVIA + r'|[{}=]|[^\s#{}="]+')


def strip_comment_braces(text):
    """Neutralize braces in comments without modifying quoted text."""
    count = 0

    def replace(match):
        nonlocal count
        token = match[0]
        if token.startswith('#'):
            count += token.count('{') + token.count('}')
            return token.replace('{', '(').replace('}', ')')
        return token

    return _COMMENT_OR_STRING.sub(replace, text), count


def _braces(text, start=0):
    for match in _STRUCTURE.finditer(text, start):
        if text[match.start()] in '{}':
            yield match.start(), text[match.start()]


def brace_close(text, i):
    """Return the inclusive end of the block at i or -1 for an incomplete block."""
    if not 0 <= i < len(text) or text[i] != '{':
        return -1
    depth = 0
    for pos, ch in _braces(text, i):
        depth += 1 if ch == '{' else -1
        if depth == 0:
            return pos
    return -1


def depth_profile(text):
    """Check structure in token order, even when a stray } and { share a line."""
    depth = minimum = 0
    for _, ch in _braces(text):
        depth += 1 if ch == '{' else -1
        minimum = min(minimum, depth)
    return depth, minimum


def _fields(text, pos=0):
    """Yield direct key, key offset, value start and inclusive end. Skip nested bodies."""
    if pos == 0:
        for bom in _BOM:
            if text.startswith(bom):
                pos = len(bom)
                break
    key = None
    assignment = False
    while (token := _TOKEN.search(text, pos)):
        start, pos = token.span()
        ch = text[start]
        if ch == '#':
            continue
        if ch == '}':
            raise ValueError('多余的右花括号，第 %d 行' % (text.count('\n', 0, start) + 1))
        if ch == '{':
            close = brace_close(text, start)
            if assignment and key:
                yield key[0], key.start(), start, close
            if close < 0:
                if not (assignment and key):
                    raise ValueError('未闭合的花括号，第 %d 行' % (text.count('\n', 0, start) + 1))
                return
            pos = close + 1
        elif ch == '=':
            assignment = key is not None
            continue
        elif assignment:
            yield key[0], key.start(), start, pos - 1
        else:
            key = token if _KEY.fullmatch(token[0]) else None
            continue
        key = None
        assignment = False


def find_blocks(text):
    """Enumerate disjoint root blocks independently of indent or line breaks."""
    return [(key, start, bo, bc) for key, start, bo, bc in _fields(text)
            if text[bo] == '{']


def is_monument(block):
    """Only a project's own type counts. Accept a body, a named block or a field list."""
    if 'monument' not in block:
        return False
    # Production callers supply the outer braces. Helpers may include the key.
    head = re.match(r'\s*(?:[A-Za-z0-9_.-]+\s*=\s*)?\{', block)
    if head:
        # Slice off the outer closing brace only, keeping nested blocks intact.
        block = block[head.end():block.rfind('}')]
    for key, _, start, end in _fields(block):
        if key == 'type':
            return block[start:end + 1] == 'monument'
    return False
