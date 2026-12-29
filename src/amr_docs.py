"""生成成品的说明和搬迁状态。"""
README_TPL = '''%(name)s
（本 mod 文件夹里的说明 · readme inside this mod folder）

这份成品放宽了玩家的奇观使用条件。特殊规则见下方。
This build relaxes player requirements for Great Projects. See exceptions below.

【怎么用】 How to use
1) 启动器里勾选名字以「!AMR」开头的这一条，拖到已启用列表【最前面】。
   Enable the entry whose name starts with "!AMR" and drag it to the top of your playset.
2) 重启游戏。
   Restart the game.
3) %(move_cn)s
   %(move_en)s

【这一份覆盖什么】 What this build covers
本版本：%(total)d 件奇观 / %(files)d 个文件。
This build: %(total)d Great Projects in %(files)d files.
%(notes)s

【注意】 Notes
- 搬迁规则对玩家和 AI 都有效。
  Movement rules apply to players and AI.
- %(tune_cn)s
  %(tune_en)s
- 一个播放集里只勾【一份】本 mod。
  Enable only ONE build of this mod per playset.
- 以后新装了加奇观的 mod，要重跑一次生成器。
  After adding a new monument mod, re-run the generator.
'''



WS_TPL = README_TPL
def options(move, ai, cost, time, discount, maximum, count):
    cn,en = {
        'raw': ('开放普通奇观的移动按钮。','Enable relocation of ordinary monuments.'),
        'keep': ('沿用普通奇观原来的搬迁限制。','Preserve original relocation rules for ordinary monuments.'),
        'ai': ('关闭玩家和 AI 的移动按钮。','Disable relocation for both players and AI.')
    }[move]
    cn += f' 本次额外保护 {count} 件。'
    en += f' {count} protected monuments.'
    if ai:
        cn+=' 已降低 AI 搬迁倾向，仍可能发生搬迁。'
        en+=' AI relocation desire is reduced, with no guarantee.'
    else:
        cn+=' 未修改 AI 倾向。'
        en+=' AI desire settings unchanged.'
    return dict(move_cn=cn,move_en=en,
                tune_cn=f'建造花费减免 {cost}%，时间减免 {time}%。一键三级{"已开启" if maximum else "已关闭"}，升级折扣决议{"已开启" if discount else "已关闭"}。',
                tune_en=f'Construction cost reduced by {cost}%, time by {time}%. Max tier decision {"on" if maximum else "off"}. Discount decision {"on" if discount else "off"}.')
