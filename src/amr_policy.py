"""保护名单与配置写入。GUI 及生成器共用同一套规则。"""
import os
from pathlib import Path
import re
import tempfile

VERSION = '1.3.6.1'
PASS_NAMES = dict(zip("mng_shanhaiguan me_mng_jiayuguan me_mng_tongguan me_mng_juyongpass me_mng_yanmenpass me_mng_zijingguan me_mng_niangzipass me_mng_jianmenpass me_mng_wuyangpass me_mng_meiguan".split(),
                       "山海关 嘉峪关 潼关 居庸关 雁门关 紫荆关 娘子关 剑门关 武阳关 梅关".split()))
PASSES = frozenset(PASS_NAMES)

# Do not match generic 'gate', 'fort', 'canal' or arbitrary substrings.
SPECIAL = re.compile(r'(?:^|[_.-])(tunnel|portal|dungeon|mountain_pass|pass|fey_gate|passage|underground_lift)(?:[_.-]|$)', re.I)
LINK = re.compile(r'\b(add_canal|remove_canal|add_province_adjacency|remove_province_adjacency)\s*=')
KEY = re.compile(r'[A-Za-z0-9_.-]+')

def keys(value):
    items = set(filter(None, re.split(r'[\s,，、;；]+', value)))
    for k in items:
        if not KEY.fullmatch(k):
            raise ValueError('请输入奇观英文键名，多个键名用逗号隔开。无法识别 ' + k)
    return frozenset(items)

def reason(name, block, builtin, enabled, auto, manual, exclude):
    if name in manual:
        return '手动指定'
    if not enabled:
        return ''
    if name in builtin:
        return '内置名单' + (' · ' + PASS_NAMES[name] if name in PASS_NAMES else '')
    if not auto or name in exclude:
        return ''
    action = LINK.search(re.sub(r'"[^"\n]*"|#[^\n]*', '', block))
    if action:
        return '通路脚本 · ' + action[1]
    match = SPECIAL.search(name)
    if match:
        return '特殊键名 · ' + match[1]
    return ''

def save_settings(path, updates):
    """Keep comments, unrelated keys and the original BOM. Replace managed keys once."""
    path = Path(path)
    raw = path.read_bytes() if path.exists() else b''
    lines = raw.decode('utf-8-sig').splitlines()
    remaining = dict(updates)
    out = []
    for line in lines:
        key, eq, value = line.partition('=')
        key = key.strip().lower()
        if not eq or key not in updates:
            out.append(line)
        elif key in remaining:
            out.append(key + '=' + remaining.pop(key))
    out.extend(k+'='+v for k,v in remaining.items())
    encoding = 'utf-8-sig' if raw.startswith(b'\xef\xbb\xbf') else 'utf-8'
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
        f.write(('\r\n'.join(out)+'\r\n').encode(encoding))
    try:
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)
