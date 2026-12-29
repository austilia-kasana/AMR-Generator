"""在独立目录构建，所有变体校验通过后一起发布。"""
from pathlib import Path
import hashlib
import json
import os
import re
import time
import uuid
from amr_policy import VERSION
from amr_script import find_blocks, is_monument, protection

def publish(doc, ready):
    """Move only generated directories. Keep the original pair as a recoverable backup."""
    root = Path(doc) / 'mod'
    backup = Path(doc) / 'AMR_backups' / (time.strftime('%Y%m%d-%H%M%S-')+uuid.uuid4().hex[:8])
    moves = []
    for stage in ready:
        stage = Path(stage)
        if not stage.name.startswith('!AMR_all_monuments_relocatable'):
            raise ValueError('未知输出名称')
        target = root / stage.name
        desc = target.with_name(stage.name + '.mod')
        for path in (target,desc):
            if path.is_symlink() or path.resolve().parent != root.resolve() or getattr(path,'is_junction',lambda:False)():
                raise RuntimeError('不会替换链接目录 ' + str(path))
        if target.exists():
            if not (target/'AMR_本次来源.txt').is_file() or not (target/'descriptor.mod').is_file():
                raise RuntimeError('同名目录缺少 AMR 标识，已保留 ' + str(target))
        if desc.exists() and (not target.exists() or '!AMR' not in desc.read_text(encoding='utf-8-sig',errors='replace')):
            raise RuntimeError('发现未知描述文件，已保留 ' + str(desc))
        for path in (target,desc):
            if path.exists():
                moves.append((path, backup/path.name))
        moves.extend([(stage,target),(stage.with_name(stage.name+'.mod'),desc)])
    done = []
    try:
        for src,dst in moves:
            if dst.parent==backup:
                backup.mkdir(parents=True,exist_ok=True)
            if dst.exists():
                raise FileExistsError(str(dst))
            os.rename(src,dst)
            done.append((dst,src))
    except BaseException as exc:
        failures=[]
        for src,dst in reversed(done):
            try:
                os.rename(src,dst)
            except OSError as err:
                failures.append(str(err))
        if failures:
            raise RuntimeError('回滚不完整，请先核对备份 '+str(backup)+'\n'+'\n'.join(failures)) from exc
        raise RuntimeError('未替换成品，请退出游戏和启动器再试。\n'+str(exc)) from exc
    return backup if backup.exists() else None

def check_playset(doc, enabled):
    import sqlite3
    db = Path(doc)/'launcher-v2.sqlite'
    if not db.is_file():
        return
    try:
        con=sqlite3.connect(db.as_uri()+'?mode=ro',uri=True)
        try:
            active=con.execute("select id from playsets where isActive=1").fetchone()
            if not active:
                return
            current=[r[0] for r in con.execute(
                'select m.gameRegistryId from mods m join playsets_mods p on p.modId=m.id '
                'where p.playsetId=? and p.enabled=1 order by p.position',active)]
        finally:
            con.close()
    except sqlite3.Error:
        return
    if all(current) and current != enabled:
        raise RuntimeError('启动器与上次运行的 mod 清单或顺序不同。请用当前播放集进入主菜单一次，再退出游戏和启动器。')

def prepare(v, work, maps, use_map, dedup, log):
    """Stage only the selected source files. Never modify the source roots."""
    work = Path(work)
    work.mkdir()
    seen={}
    info={'version':VERSION,'sources':{},'protected':{},'map':[], 'duplicates':[], 'keys':[]}
    conflicts=[]
    # Only resolve conflicts across files; a duplicate inside one file is ambiguous.
    for filename in sorted(v['files'],key=lambda k:(k.casefold(),k)):
        path,origin=v['sources'][filename]
        data=Path(path).read_bytes()
        info['sources'][filename]=[origin,hashlib.sha256(data).hexdigest()]
        text=data.decode('latin1')
        edits=[]
        local_seen=set()
        try:
            blocks=find_blocks(text)
        except ValueError as err:
            raise ValueError(f'{filename} / {err}') from err
        for name,start,bo,bc in blocks:
            if bc<bo:
                raise ValueError('括号不完整 '+filename+' / '+name)
            block=text[bo:bc+1]
            if not is_monument(block):
                continue
            same_file=name in local_seen
            local_seen.add(name)
            if name in seen:
                previous=filename if same_file else seen[name]
                msg=f"{name}  ·  {previous} / {filename}"
                info['duplicates'].append(msg)
                if dedup and not same_file:
                    edits.append((start,bc+1,''))
                    log('去重，保留前者  '+msg)
                    continue
                conflicts.append(msg)
                log('!! 重复定义  '+msg)
            seen.setdefault(name,filename)
            if re.search(r'\btime\s*=\s*{[^}]*\bmonths\s*=\s*\d+\.\d+\.',block):
                log('注意  '+name+' 的月份格式异常，保留来源原值。')
            why=protection(name,block)
            if why:
                info['protected'][name]=why
            location=re.search(r'(?m)^[ \t]*start[ \t]*=[ \t]*(\d+)\b',block)
            if location and maps:
                candidates={d[name] for _,d in maps if name in d}
                old=location[1]
                if candidates and candidates!={old}:
                    diff=f'{name}  ·  {old} → {", ".join(sorted(candidates))}'
                    applied=use_map and len(candidates)==1
                    info['map'].append(('已替换 ' if applied else '待核对 ')+diff)
                    if applied:
                        edits.append((bo+location.start(1),bo+location.end(1),next(iter(candidates))))
        for a,b,replacement in reversed(edits):
            text=text[:a]+replacement+text[b:]
        (work/filename).write_bytes(text.encode('latin1'))
    info['keys']=sorted(seen)
    for line in info['map']:
        log('地图起始省份  '+line)
    for name,why in sorted(info['protected'].items()):
        log('保护  '+name+'  ·  '+why)
    return info,conflicts

def list_conflicts(roots, lua):
    keys=set(re.findall(r'GREAT_PROJECT_DESIRE_\w+',lua))
    for name,root in roots:
        common=Path(root)/'common'
        for f in [common/'defines.lua',*(common/'defines').glob('*.lua')]:
            if not f.is_file():
                continue
            code=re.sub(r'--\[\[.*?\]\]|--[^\n]*','',f.read_text(encoding='utf-8-sig',errors='ignore'),flags=re.S)
            hits=keys.intersection(re.findall(r'GREAT_PROJECT_DESIRE_\w+',code))
            if hits or f.name.lower()=='zzzz_amr_ai_move.lua' or re.search(r'NDefines\s*\.\s*NAI\s*=\s*\{',code):
                yield name+' / '+f.name+'  '+', '.join(sorted(hits))
