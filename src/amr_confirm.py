from pathlib import Path
import json,hashlib

def check(path):
    if path.is_symlink() or path.is_junction():
        raise RuntimeError('拒绝链接路径 '+str(path))

def fingerprint(path):
    check(path)
    if not path.exists():return None
    h=hashlib.sha256()
    def visit(f):
        check(f)
        h.update(json.dumps([f.relative_to(path).as_posix(),f.is_dir()]).encode())
        if f.is_dir():
            for child in sorted(f.iterdir()):visit(child)
        else:
            with f.open('rb') as stream:h.update(hashlib.file_digest(stream,'sha256').digest())
    visit(path)
    return h.hexdigest()

def fingerprint_file(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def binding(doc,ready,config,enabled,game,ws,sources,guard):
    def digest(p):
        return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None
    doc=Path(doc)
    return dict(sources=sorted(sources.items()),game=str(game),workshop=str(ws),guard=guard,config=digest(Path(config)) if config else None,
                launch=digest(doc/'dlc_load.json'),descriptors=[(n,digest(doc/n)) for n in enabled],
                artifacts=[(f.name,[(child.name,fingerprint(child)) for child in sorted(f.iterdir()) if child.name!='AMR_本次来源.txt'],fingerprint(f.with_name(f.name+'.mod'))) for f in ready])

def publish(doc,ready,confirmed,commit,inputs):
    import msvcrt
    lock=Path(doc)/'.amr-publish.lock'
    check(lock)
    with lock.open('a+b') as f:
        f.seek(0)
        msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
        if token(plan(doc,ready),inputs())!=confirmed:raise RuntimeError('成品已变动，请重新预览')
        return commit(doc,ready)

def plan(doc,stages):
    root=Path(doc)/'mod'
    for f in [Path(doc),root,Path(doc)/'AMR_backups']:check(f)
    items=[]
    for stage in stages:
        for suffix in ('','.mod'):
            path=root/(stage.name+suffix)
            items.append([str(path.resolve()),fingerprint(path)])
    if not items:raise RuntimeError('没有可生成的目标')
    return items

def token(items,inputs):
    return hashlib.sha256(json.dumps([items,inputs],ensure_ascii=True).encode()).hexdigest()

def ask(box,doc,items):
    if not items or plan(doc,[Path(row[0]) for row in items[::2]])!=items:
        raise RuntimeError('输出路径或覆盖状态有变化，请重新预览')
    lines=['以下目标将写入 EU4 用户目录。独立工具目录不能隔离生成结果。','']
    lines.extend(('替换已有  ' if exists else '新建  ')+name for name,exists in items)
    lines.extend(['','旧成品与描述文件将移至 '+str(Path(doc)/'AMR_backups'),'不备份存档。确认写入并保存设置吗？'])
    return box.askyesno('确认生成与覆盖',chr(10).join(lines),default='no',icon='warning')
