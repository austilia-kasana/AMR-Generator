
from pathlib import Path
from amr_blocks import find_blocks, is_monument, _fields
def guard(folder):
    edits={}
    seen=set()
    gated=[]
    for path in sorted(Path(folder).glob('*.txt')):
        text=path.read_bytes().decode('latin1')
        positions=[]
        for key,_,a,b in find_blocks(text):
            if not is_monument(text[a:b+1]):continue
            if key in seen:raise ValueError('AI 实验限制不支持重复 ID：'+key)
            seen.add(key)
            body=text[a+1:b]
            fields=list(_fields(body))
            move=[body[i:j+1] for name,_,i,j in fields if name=='can_be_moved']
            if not move or move==['no']:continue
            if move!=['yes']:raise ValueError('搬迁定义有歧义：'+key)
            uses=[i for name,_,i,j in fields if name=='can_use_modifiers_trigger']
            if len(uses)!=1 or body[uses[0]]!='{':raise ValueError('增益触发条件不唯一：'+key)
            positions.append((a+2+uses[0],' OR = { owner = { ai = no } has_great_project = { type = '+key+' } } '))
            gated.append(key)
        if positions:
            for offset,term in reversed(positions):
                text=text[:offset]+term+text[offset:]
            edits[path]=text.encode('latin1')
    for path,raw in edits.items():path.write_bytes(raw)
    return len(gated)
