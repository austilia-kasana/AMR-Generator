"""桌面入口。工作进程每次重新读配置，防止不同构建之间共享状态。"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import traceback

import amr_policy as policy

def cli():
    if not os.getenv('AMR_UI_RESULT') and sys.stdout is None:
        import ctypes,io,msvcrt
        k=ctypes.windll.kernel32
        k.GetStdHandle.restype=ctypes.c_void_p
        k.AttachConsole(-1)
        for name,num in [('stdout',-11),('stderr',-12)]:
            try:
                fd=msvcrt.open_osfhandle(k.GetStdHandle(num),os.O_WRONLY|os.O_BINARY)
                stream=os.fdopen(fd,'w',encoding='utf8',errors='replace',buffering=1)
            except (OSError,TypeError,OverflowError):
                stream=io.StringIO()
            setattr(sys,name,stream)
    if sys.argv[1:] in (['--help'],['-h'],[]):
        print('AMR '+policy.VERSION+'\n--preview  预览并列出确认摘要\n--build --confirm-output=摘要  生成已核对的内容\ncheck 存档路径  只读检查奇观键名\n无参数启动桌面窗口。')
        return 0
    return worker()

def worker():
    """Run the existing CLI in a fresh process, including when frozen without a console."""
    status = os.getenv('AMR_UI_RESULT')
    try:
        if len(sys.argv)==3 and sys.argv[1]=='check':
            from contextlib import redirect_stdout
            import io
            from amr_saves import save_check
            output=io.StringIO()
            with redirect_stdout(output):
                code=save_check('check',sys.argv[2])
            data=dict(details=[],issues=['请核对存档报告'] if code else [],log=output.getvalue())
        else:
            import generate
            data=dict(watched=generate._watched,approval=generate._approval,committed=generate.committed,backup=generate.backup_path,warnings=generate.warnings,targets=generate._targets,details=generate._details,issues=generate._issues,log=generate.txt)
            code=2 if generate._issues else 0
    except (SystemExit,Exception) as err:
        code=1
        log='操作未完成：'+str(err)
        data=dict(details=[],issues=[log],log=log)
    if not status and (code or sys.argv[1:2]==['check']):
        print(data['log'],file=sys.stderr if code else sys.stdout)
    if status:
        try:
            Path(status).write_text(json.dumps(data,ensure_ascii=False),encoding='utf-8')
        except (OSError,UnicodeError):
            return 21 if data.get('committed') else 22
    elif code==1:
        from amr_env import CFGDIR
        try:Path(CFGDIR,'生成日志.txt').write_text(data['log'],encoding='utf-8')
        except OSError:pass
    return code

def command(preview):
    args=[sys.executable]
    if not getattr(sys,'frozen',False):
        args.extend(['-B',str(Path(__file__).resolve())])
    return args+['--preview' if preview else '--build']

def run_window():
    import tkinter as tk
    from tkinter import ttk,messagebox,filedialog
    from amr_env import CFGDIR, DOC
    from amr_scan import active_playset
    import amr_config as cfg
    root=tk.Tk()
    root.title('AMR 1.3.6.1  ·  全奇观解锁并搬迁')
    root.configure(bg='#edf2f3')
    root.option_add('*Font', ('Microsoft YaHei UI',10))
    root.option_add('*tearOff', False)
    style=ttk.Style()
    style.theme_use('clam')
    bg='#edf2f3'
    ink='#18323b'
    teal='#0c706a'
    grey='#526773'
    font='Microsoft YaHei UI'
    style.configure('.',font=(font,10),background=bg,foreground=ink)
    style.configure('TNotebook',borderwidth=0)
    style.configure('TNotebook.Tab',padding=(24,11),font=(font,10,'bold'),foreground=grey,background='#dfe8e9')
    style.map('TNotebook.Tab',background=[('selected','white')],foreground=[('selected',teal)])
    for cls in ('TFrame','TLabel','TRadiobutton','TCheckbutton'):
        style.configure('Card.'+cls,background='white')
        style.map('Card.'+cls,background=[('active','#e8f6f3')])
    style.configure('Head.TLabel',font=(font,11,'bold'),foreground=teal,background='white')
    style.configure('Hint.TLabel',font=(font,9),foreground=grey,background='white')
    style.configure('TButton',padding=(13,6),background='white',borderwidth=1)
    style.map('TButton',background=[('active','#e2efef')])
    style.configure('Main.TButton',font=(font,11,'bold'),background=teal,foreground='white',borderwidth=0,padding=(27,12))
    style.map('Main.TButton',background=[('disabled','#829b9a'),('active','#065d58')],foreground=[('disabled','white')])
    style.configure('Treeview',rowheight=27,background='white',fieldbackground='white')
    style.map('Treeview',background=[('selected',teal)])
    style.configure('TEntry',padding=6)
    style.configure('Choice.TButton',font=(font,11,'bold'),background='#f0f5f5',foreground=ink,borderwidth=1,padding=(11,12))
    style.map('Choice.TButton',background=[('active','#e0eeeb')])
    style.configure('Selected.TButton',font=(font,11,'bold'),background=teal,foreground='white',borderwidth=0,padding=(11,12))
    style.map('Selected.TButton',background=[('active','#065d58')],foreground=[('active','white')])
    style.configure('Preview.TButton',font=(font,11,'bold'),background='#dcece9',foreground=teal,borderwidth=1,padding=(24,12))
    style.map('Preview.TButton',background=[('active','#cee3de')])
    config=Path(CFGDIR)/'config.txt'
    mode=tk.StringVar(value=cfg.MAKE_MOVE)
    guard=tk.BooleanVar(value=False)
    ai=tk.BooleanVar(value=cfg.MAKE_AI_MOVE)
    builtin=tk.BooleanVar(value=cfg.MAKE_KEEP_UNMOVABLE)
    auto=tk.BooleanVar(value=cfg.AUTO_PROTECT)
    manual=tk.StringVar(value=', '.join(sorted(cfg.MANUAL_PROTECT)))
    exclude=tk.StringVar(value=', '.join(sorted(cfg.AUTO_EXCLUDE)))
    tier=tk.BooleanVar(value=cfg.MAKE_MAX_TIER_DEC)
    discount=tk.BooleanVar(value=cfg.MAKE_UPGRADE_DEC)
    dedup=tk.BooleanVar(value=cfg.DEDUPLICATE)
    mapstarts=tk.BooleanVar(value=cfg.MAP_STARTS)
    cost=tk.StringVar(value=cfg.MAKE_BUILDCOST)
    days=tk.StringVar(value=cfg.MAKE_BUILDTIME)
    query=tk.StringVar()
    status=tk.StringVar(value='先预览，确认后再生成。')
    current=tk.StringVar(value='上次启动记录')
    def playset():
        try:
            n=len(json.loads(Path(DOC,'dlc_load.json').read_text(encoding='utf-8-sig'))['enabled_mods'])
            current.set((active_playset() or '上次启动记录')+'    ·    '+str(n)+' 个模组')
        except (OSError,KeyError,ValueError):
            current.set('请先启动一次 EU4')
    playset()
    top=tk.Frame(root,bg=ink,padx=24,pady=17)
    top.pack(fill='x')
    tk.Label(top,text='AMR',font=('Segoe UI',22,'bold'),bg=ink,fg='#80d4c5').pack(side='left')
    tk.Label(top,text='   全奇观解锁并搬迁',font=(font,15,'bold'),bg=ink,fg='white').pack(side='left')
    tk.Label(top,text='  '+policy.VERSION,font=('Segoe UI',10),bg=ink,fg='#bad1d4').pack(side='left')
    tk.Label(top,textvariable=current,bg=ink,fg='white').pack(side='right')
    bottom=ttk.Frame(root,padding=(20,10,20,16))
    bottom.pack(side='bottom',fill='x')
    tabs=ttk.Notebook(root)
    tabs.pack(fill='both',expand=True,padx=20,pady=(14,0))
    def page(name):
        shell=ttk.Frame(tabs,style='Card.TFrame')
        tabs.add(shell,text=name)
        canvas=tk.Canvas(shell,bg='white',highlightthickness=0,width=1,height=1)
        bar=ttk.Scrollbar(shell,command=canvas.yview)
        bar.pack(side='right',fill='y')
        canvas.configure(yscrollcommand=bar.set)
        canvas.pack(fill='both',expand=True)
        p=ttk.Frame(canvas,style='Card.TFrame',padding=(16,12))
        p.shell=shell
        item=canvas.create_window(0,0,window=p,anchor='nw')
        def adjust(*_):
            canvas.itemconfigure(item,width=canvas.winfo_width(),height=max(p.winfo_reqheight(),canvas.winfo_height()))
            canvas.config(scrollregion=canvas.bbox('all'))
        canvas.bind('<Configure>',adjust)
        p.bind('<Configure>',adjust)
        def wheel(e):
            if str(e.widget).startswith(str(canvas)) and not isinstance(e.widget,(tk.Text,ttk.Treeview)) and canvas.yview()!=(0.,1.):
                canvas.yview_scroll(-int(e.delta/120),'units')
        root.bind('<MouseWheel>',wheel,add='+')
        return p
    basic=page('常用设置')
    advanced_home=page('高级设置')
    advanced_tabs=ttk.Notebook(advanced_home)
    advanced_tabs.pack(fill='both',expand=True)
    special=ttk.Frame(advanced_tabs,style='Card.TFrame',padding=(12,14))
    advanced_tabs.add(special,text='特殊奇观')
    advanced=ttk.Frame(advanced_tabs,style='Card.TFrame',padding=(12,14))
    advanced_tabs.add(advanced,text='来源与兼容')
    results=page('检查结果')
    guide=page('使用指引')
    def line(parent):
        ttk.Separator(parent).pack(fill='x',pady=10)
    def heading(parent,text):
        ttk.Label(parent,text=text,style='Head.TLabel').pack(anchor='w',pady=(0,5))
    def hint(parent,text):
        ttk.Label(parent,text=text,style='Hint.TLabel',justify='left').pack(anchor='w',pady=(2,5))
    def check(parent,text,var):
        w=ttk.Checkbutton(parent,variable=var,text=text,style='Card.TCheckbutton')
        w.pack(anchor='w',pady=3)
        return w
    def row(parent):
        w=ttk.Frame(parent,style='Card.TFrame')
        w.pack(fill='x',pady=3)
        return w
    # Common settings: real buttons bound to the existing Tk variables.
    def card(parent):
        w=tk.Frame(parent,bg='white',highlightbackground='#d5e1e2',highlightthickness=1,padx=14,pady=11)
        w.pack(fill='x',pady=(0,9))
        return w
    def card_label(parent,text,small=False):
        return tk.Label(parent,text=text,bg='white',fg=grey if small else ink,
                        font=(font,9 if small else 11,'normal' if small else 'bold'),anchor='w',justify='left')
    intro=ttk.Frame(basic,style='Card.TFrame')
    intro.pack(fill='x',pady=(0,9))
    ttk.Button(intro,text='第一次使用？查看指引',command=lambda:(set_slide(0),tabs.select(guide.shell)),style='Preview.TButton').pack(side='right',padx=(10,0))
    ttk.Label(intro,text='开始配置你的奇观规则',style='Head.TLabel',font=(font,15,'bold')).pack(anchor='w')
    hint(intro,'选择常用设置，再预览当前播放集。特殊保护、冲突与存档检查在高级设置。')
    moves=card(basic)
    card_label(moves,'01  搬迁规则').pack(anchor='w')
    choices=tk.Frame(moves,bg='white')
    choices.pack(fill='x',pady=(9,0))
    move_specs=[('raw','开放搬迁','玩家与 AI 可搬迁普通奇观'),
                ('keep','保留作者限制','沿用原 MOD 的搬迁条件'),
                ('ai','全部禁止','玩家与 AI 均不可搬迁')]
    choice_buttons={}
    for i,(key,title,desc) in enumerate(move_specs):
        col=tk.Frame(choices,bg='white',padx=4)
        col.grid(row=0,column=i,sticky='nsew')
        choices.grid_columnconfigure(i,weight=1,uniform='move')
        b=ttk.Button(col,text=title,command=lambda k=key:mode.set(k),style='Choice.TButton')
        b.pack(fill='x')
        choice_buttons[key]=b
        card_label(col,desc,small=True).pack(anchor='center',pady=(5,0))
    def update_mode(*_):
        for key,b in choice_buttons.items():
            b.configure(style='Selected.TButton' if mode.get()==key else 'Choice.TButton')
    mode.trace_add('write',update_mode)
    update_mode()
    toggles=card(basic)
    card_label(toggles,'02  决议与 AI 倾向').pack(anchor='w')
    grid=tk.Frame(toggles,bg='white')
    grid.pack(fill='x',pady=(7,0))
    def toggle_cell(parent,col,title,desc,var):
        box=tk.Frame(parent,bg='white',padx=4)
        box.grid(row=0,column=col,sticky='nsew')
        parent.grid_columnconfigure(col,weight=1,uniform='toggle')
        card_label(box,title).pack(anchor='w')
        b=ttk.Button(box,command=lambda:var.set(not var.get()),style='Choice.TButton')
        b.pack(fill='x',pady=(5,4))
        # Use a second-line caption to distinguish AI willingness, not a ban.
        caption=card_label(box,desc,small=True)
        caption.configure(wraplength=244,justify='left')
        caption.pack(anchor='w')
        def sync_toggle(*_):
            b.configure(text='已开启  ·  点击关闭' if var.get() else '已关闭  ·  点击开启',
                        style='Selected.TButton' if var.get() else 'Choice.TButton')
        var.trace_add('write',sync_toggle)
        sync_toggle()
    toggle_cell(grid,0,'降低 AI 搬迁倾向','降低主动搬迁意愿；并非禁止 AI 搬迁。',ai)
    toggle_cell(grid,1,'一键升到三级','免费、可重复；保留原 MOD 升级奖励。',tier)
    toggle_cell(grid,2,'升级打折决议','切换支付 50 杜卡特；可与三级决议共用。',discount)
    ttk.Checkbutton(toggles,text='实验：限制 AI 异地搬迁（重启工具后恢复关闭）',variable=guard,style='Card.TCheckbutton').pack(anchor='w',pady=(8,2))
    hint(toggles,'独立于搬迁倾向，可能影响其他模组的增益判定。搬迁提示不检查施工状态，请先完工。')
    costs=card(basic)
    card_label(costs,'03  建造减免').pack(anchor='w')
    costrow=tk.Frame(costs,bg='white')
    costrow.pack(fill='x',pady=(6,0))
    for i,(name,var) in enumerate([('费用减免',cost),('时间减免',days)]):
        box=tk.Frame(costrow,bg='white')
        box.grid(row=0,column=i,sticky='ew',padx=(0,12))
        costrow.grid_columnconfigure(i,weight=1,uniform='discount')
        card_label(box,name).pack(side='left',padx=(0,8))
        ttk.Entry(box,textvariable=var,width=6).pack(side='left')
        card_label(box,'%',small=True).pack(side='left',padx=(4,6))
        for pct in ('0','50','90'):
            ttk.Button(box,text=pct+'%',command=lambda v=var,n=pct:v.set(n),width=4).pack(side='left',padx=2)
    card_label(costs,'0% 保持原值；90% 表示只需原来的约一成。可直接输入 0–100 的数字。',small=True).pack(anchor='w',pady=(6,0))
    # Optional screenshot walk-through; real controls on other pages remain unchanged.
    guide_intro=ttk.Frame(guide,style='Card.TFrame')
    guide_intro.pack(fill='x',pady=(0,8))
    ttk.Label(guide_intro,text='第一次使用 AMR？  ·  五步完成配置，图片仅作示意',style='Head.TLabel',font=(font,12,'bold')).pack(anchor='w')
    steps=[
        ('准备播放集','在启动器选好本次 MOD，启动 EU4 到主菜单，退出游戏和启动器。'),
        ('选择常用规则','选择搬迁方式、AI 倾向、升级决议与减免。保护规则在高级设置。'),
        ('先预览检查','核对播放集、奇观数量、保护和冲突。设置或播放集变更后请重新预览。'),
        ('生成 MOD','预览通过再生成，看到生成成功才继续。旧成品有备份；存档请另备份。'),
        ('启用对应成品','重新打开启动器，保留来源 MOD，只启用本次对应的一份 !AMR 成品。'),
    ]
    art_dir=Path(__file__).resolve().parent/'tutorial'
    slide_images=[]
    for i in range(1,len(steps)+1):
        try:
            slide_images.append(tk.PhotoImage(file=str(art_dir/f'step_{i}.png')))
        except tk.TclError:
            slide_images.append(None)
    slide_frame=tk.Frame(guide,bg='#edf2f3',highlightbackground='#d5e1e2',highlightthickness=1,padx=4,pady=4)
    slide_frame.pack(fill='x')
    slide=tk.Label(slide_frame,bg='#edf2f3',fg=ink,font=(font,12,'bold'),
                   justify='left',wraplength=730)
    slide.pack(anchor='center',padx=5)
    guide_nav=ttk.Frame(guide,style='Card.TFrame')
    guide_nav.pack(fill='x',pady=(10,3))
    page_progress=tk.StringVar()
    ttk.Label(guide_nav,textvariable=page_progress,style='Head.TLabel').pack(side='left',padx=(0,8))
    slide_index=0
    jump=[]
    for i in range(len(steps)):
        button=ttk.Button(guide_nav,text=str(i+1),width=3,style='Choice.TButton',
                          command=lambda index=i:set_slide(index))
        button.pack(side='left',padx=2)
        jump.append(button)
    next_button=ttk.Button(guide_nav,text='下一步 ›',style='Preview.TButton',
                           command=lambda:set_slide(slide_index+1))
    next_button.pack(side='right',padx=(7,0))
    prev_button=ttk.Button(guide_nav,text='‹ 上一步',style='TButton',
                           command=lambda:set_slide(slide_index-1))
    prev_button.pack(side='right')
    def set_slide(index):
        nonlocal slide_index
        slide_index=max(0,min(index,len(steps)-1))
        title,desc=steps[slide_index]
        page_progress.set(f'{slide_index+1} / {len(steps)}')
        art=slide_images[slide_index]
        if slide_index==1:
            art=None
            desc=('降低 AI 搬迁倾向：'+('开启' if ai.get() else '关闭')+
                  '\n实验位置限制：'+('开启' if guard.get() else '关闭')+
                  '（独立开关，重启后关闭）\n\n建议保留实验项关闭。\n保护特定奇观请到「高级设置」。')
        if art is not None:
            slide.art=art.subsample(2) if art.width()>max(600,root.winfo_width()-110) or root.winfo_height()<735 else art
            slide.configure(image=slide.art,text='',height=0,width=0)
        else:
            slide.configure(image='',text=title+'\n\n'+desc,height=12,width=58)
        for i,b in enumerate(jump):
            b.configure(style='Selected.TButton' if i==slide_index else 'Choice.TButton')
        prev_button.state(['disabled'] if slide_index==0 else ['!disabled'])
        next_button.state(['disabled'] if slide_index==len(steps)-1 else ['!disabled'])
    set_slide(0)
    slide_frame.bind('<Configure>',lambda e:set_slide(slide_index))
    actions=ttk.Frame(guide,style='Card.TFrame')
    actions.pack(fill='x',pady=(12,0))
    ttk.Button(actions,text='开始配置',style='Main.TButton',command=lambda:tabs.select(basic.shell)).pack(side='right')
    ttk.Button(actions,text='高级设置',command=lambda:tabs.select(advanced_home.shell)).pack(side='right',padx=7)
    tk.Label(actions,text='出现重复定义？先核对来源，再去高级设置 → 来源与兼容。去重作用于整个播放集。',
             font=(font,9),fg='#835918',bg='white',wraplength=440,justify='left',anchor='w').pack(side='left',fill='x',expand=True)
    heading(special,'搬迁保护')
    check(special,'保护内置名单，含两千年的 10 座关隘和安本纳尔的特殊通路',builtin)
    auto_check=check(special,'自动识别通路脚本及隧道、传送门、地下城等特殊键名',auto)
    def sync(*_):
        auto_check.state(['!disabled'] if builtin.get() else ['disabled'])
    builtin.trace_add('write',sync)
    sync()
    hint(special,'可从下方预览列表选择，也可填写英文键名，使用逗号分隔。手动保护优先，排除仅影响自动识别。')
    for title,var in [('手动保护',manual),('排除误判',exclude)]:
        r=row(special)
        ttk.Label(r,text=title,width=10,style='Card.TLabel').pack(side='left')
        ttk.Entry(r,textvariable=var).pack(side='left',fill='x',expand=True)
    line(special)
    r=row(special)
    ttk.Label(r,text='上次预览   ',style='Head.TLabel').pack(side='left')
    ttk.Entry(r,textvariable=query,width=23).pack(side='left',padx=(0,7))
    data=[]
    def add_selected(var,remove=False):
        selected=table.selection()
        if not selected:
            status.set('请先预览，再选一项奇观。')
            return
        keys=[table.item(i,'values')[0] for i in selected]
        try:
            var.set(', '.join(sorted(policy.keys(var.get())-set(keys) if remove else policy.keys(var.get())|set(keys))))
            status.set('已更新，请重新预览。')
        except ValueError as err:
            status.set(str(err))
    ttk.Button(r,text='移除保护',command=lambda:add_selected(manual,True)).pack(side='right')
    for name,var in [('加入保护',manual),('排除误判',exclude)]:
        ttk.Button(r,text=name,command=lambda v=var:add_selected(v)).pack(side='right',padx=3)
    hint(special,'搜索键名或保护原因。修改后重新预览即可刷新。')
    area=row(special)
    area.pack_configure(expand=True,fill='both')
    table=ttk.Treeview(area,columns=('key','why'),show='headings',height=5)
    table.heading('key',text='奇观键名')
    table.heading('why',text='保护原因')
    table.column('key',width=325)
    table.column('why',width=240)
    def scroll(parent,widget):
        bar=ttk.Scrollbar(parent,orient='vertical',command=widget.yview)
        widget.configure(yscrollcommand=bar.set)
        bar.pack(side='right',fill='y')
        widget.pack(fill='both',expand=True)
    scroll(area,table)
    def refresh(*_):
        table.delete(*table.get_children())
        for k,why in data:
            if query.get().casefold() in (k+' '+why).casefold():
                table.insert('','end',values=(k,why or '按搬迁规则处理'))
    query.trace_add('write',refresh)
    heading(advanced,'来源冲突')
    check(advanced,'合并跨文件的重复奇观，保留文件名排序靠前的定义',dedup)
    hint(advanced,'默认遇到重复键停止生成。建议先预览两个文件的来源，再决定是否启用。')
    check(advanced,'优先采用地图模组中的起始省份',mapstarts)
    hint(advanced,'仅在地图模组给出的省份号一致时替换 start。默认只在检查结果中列出差异。')
    line(advanced)
    heading(advanced,'生成前准备')
    for text in ['1   切换播放集后先启动一次 EU4 到主菜单，然后退出游戏和启动器。',
                 '2   预览会读取上次启动的清单，不会替换现用成品。请核对来源与冲突。',
                 '3   生成会保存设置。校验通过后旧成品移至 EU4 用户目录下的 AMR_backups。',
                 '4   在启动器中只启用对应播放集的一份 !AMR 成品，旧存档请先备份。']:
        hint(advanced,text)
    line(advanced)
    saver=ttk.Button(advanced,text='检查存档奇观键名…',command=lambda:run('check'))
    saver.pack(anchor='w',pady=(0,6))
    heading(advanced,'文件位置')
    for text,path in [('配置文件',config),('游戏用户目录',DOC)]:
        ttk.Label(advanced,text=text+'   '+str(path),style='Hint.TLabel',wraplength=660).pack(anchor='w',pady=3)
    summary=tk.StringVar(value='点击「预览检查」查看本次生成范围。')
    ttk.Label(results,textvariable=summary,style='Head.TLabel',wraplength=660).pack(anchor='w',pady=(0,8))
    def copy(value):
        root.clipboard_clear()
        root.clipboard_append(value)
        status.set('已复制。')
    tools=row(advanced)
    def open_folder(path):
        if Path(path).is_dir():os.startfile(str(path))
        else:status.set('目录尚未创建：'+str(path))
    for label,folder in [('工具目录',config.parent),('用户目录',DOC),('打开备份',Path(DOC)/'AMR_backups')]:
        ttk.Button(tools,text=label,command=lambda v=folder:open_folder(v)).pack(side='left',padx=3)
    ttk.Button(tools,text='复制路径',command=lambda:copy(str(DOC))).pack(side='left')
    reportbar=row(results)
    last_report=['']
    def warnings_only():
        lines=[s for s in last_report[0].splitlines() if any(k in s for k in ('!!','警告','注意','失败','错误','无法','冲突','未通过','缺少'))]
        show(chr(10).join(dict.fromkeys(lines)) or '没有匹配的警告。',False)
    ttk.Button(reportbar,text='只看警告',command=warnings_only).pack(side='left')
    ttk.Button(reportbar,text='完整报告',command=lambda:show(last_report[0])).pack(side='left')
    def open_log():
        paths=[Path(CFGDIR,n) for n in ('预览日志.txt','生成日志.txt')]
        present=[p for p in paths if p.is_file()]
        if present:os.startfile(str(max(present,key=lambda p:p.stat().st_mtime_ns)))
        else:status.set('尚无日志文件。')
    ttk.Button(reportbar,text='打开最近日志',command=open_log).pack(side='left')
    ttk.Button(reportbar,text='复制报告',command=lambda:copy(logbox.get('1.0','end-1c'))).pack(anchor='e')
    logbox=tk.Text(results,wrap='word',height=12,bg='#f4f8f8',relief='flat',fg=ink,padx=12,pady=9,font=(font,9),state='disabled')
    scroll(results,logbox)
    def show(s,save=True):
        if save:last_report[0]=s
        logbox.configure(state='normal')
        logbox.delete('1.0','end')
        logbox.insert('1.0',s)
        logbox.configure(state='disabled')
    def options():
        def pct(var):
            v=var.get().strip().rstrip('%')
            import re
            if not re.fullmatch(r'\d+(?:\.\d+)?',v) or not 0<=float(v)<=100:
                raise ValueError('减免应填写 0 至 100 的数字。')
            return v
        def yn(x):
            return 'yes' if x.get() else 'no'
        return dict(move=mode.get(),aimove=yn(ai),keepunmovable=yn(builtin),autoprotect=yn(auto),
                    protect=','.join(sorted(policy.keys(manual.get()))),
                    excludeauto=','.join(sorted(policy.keys(exclude.get()))),
                    maxtierdec=yn(tier),upgdec='force' if tier.get() and discount.get() else yn(discount),
                    buildcost=pct(cost),buildtime=pct(days),deduplicate=yn(dedup),mapstarts=yn(mapstarts))
    buttons=[saver]
    busy=False
    verified_preview=None
    targets=[]
    approvals=[]
    watched={}
    def signature():
        # Include the launch selection and non-UI config too. Do not write config on preview.
        raw_config=config.read_bytes() if config.exists() else b''
        launch_path=Path(DOC,'dlc_load.json')
        raw_launch=launch_path.read_bytes() if launch_path.exists() else b''
        return (guard.get(),tuple(sorted(options().items())),hashlib.sha256(raw_config).hexdigest(),
                hashlib.sha256(raw_launch).hexdigest(),active_playset() or '')
    def invalidate_preview(*_):
        nonlocal verified_preview
        if verified_preview is None:
            return
        try:
            if signature()==verified_preview and all(hashlib.sha256(Path(k).read_bytes()).hexdigest()==v for k,v in watched.items()):
                return
        except (ValueError,OSError):
            pass
        verified_preview=None
        build_button.state(['disabled'])
        status.set('设置或播放集已变更，请重新预览。')
        summary.set('上次预览已失效 · 下方报告仅供参考')
    for setting in (mode,guard,ai,builtin,auto,manual,exclude,tier,discount,dedup,mapstarts,cost,days):
        setting.trace_add('write',invalidate_preview)
    def watch_launch():
        if not busy:
            invalidate_preview()
        root.after(1200,watch_launch)
    root.after(1200,watch_launch)
    def finish():
        nonlocal busy
        busy=False
        for b in buttons:
            b.state(['!disabled'])
        if verified_preview is None:build_button.state(['disabled'])
    def run(action):
        nonlocal busy,verified_preview
        import shutil
        if busy:
            return
        tmp=None
        try:
            checking=action=='check'
            if checking:
                filepath=filedialog.askopenfilename(initialdir=str(Path(DOC,'save games')),
                    title='只读检查奇观键名',filetypes=[('EU4 存档','*.eu4')])
                if not filepath:
                    return
            else:
                values=options()
            preview=action=='preview'
            if preview:
                verified_preview=None
                start_signature=signature()
            elif not checking:
                invalidate_preview()
            if action=='build':
                import amr_confirm
                if verified_preview is None:
                    status.set('请先预览，核对所有写入目标。')
                    return
                if not amr_confirm.ask(messagebox,DOC,targets):
                    status.set('已取消，未写入成品或设置。')
                    return
            if action=='save':
                same=verified_preview is not None and signature()==verified_preview
                policy.save_settings(config,values)
                if same:verified_preview=signature()
                status.set('设置已保存，预览仍有效。' if same else '已保存设置，请预览。')
                return
            initial_config=config.read_bytes() if config.exists() else b''
            playset()
            tmp=tempfile.TemporaryDirectory(prefix='AMR-ui-')
            result=Path(tmp.name)/'result.json'
            env=dict(os.environ,AMR_GUARD='1' if guard.get() else '0',AMR_UI_RESULT=str(result),PYTHONUTF8='1')
            if not checking:
                testconfig=Path(tmp.name)/'preview.txt'
                if config.exists():
                    shutil.copyfile(config,testconfig)
                policy.save_settings(testconfig,values)
                env['AMR_PREVIEW_CONFIG']=str(testconfig)
            args=command(preview)
            if action=='build':
                args.append('--confirm-output='+approvals[0])
            if checking:
                args[-1:]=['check',filepath]
            proc=subprocess.Popen(args,env=env,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),
                                  stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        except Exception as err:
            if tmp:
                tmp.cleanup()
            messagebox.showerror('无法开始',str(err))
            return
        busy=True
        for b in buttons:
            b.state(['disabled'])
        status.set('正在读取奇观并校验，请稍候…')
        tabs.select(results.shell)
        summary.set('正在检查存档…' if checking else '正在预览…' if preview else '正在生成…')
        show('正在检查来源和搬迁规则。')
        def poll():
            nonlocal verified_preview
            if proc.poll() is None:
                root.after(150,poll)
                return
            try:
                obj=json.loads(result.read_text(encoding='utf8'))
                details=obj['details']
                errors=obj['issues']
                if checking:
                    summary.set('存档键名检查  ·  仅比较奇观定义，无法保证其他模组兼容')
                    status.set('请查看报告。')
                    show(obj['log'])
                    return
                data.clear()
                for info in details:
                    data.extend((k,info['protected'].get(k,'')) for k in info['keys'])
                data.sort(key=lambda p:(not p[1],p[0]))
                refresh()
                state=('请处理冲突或错误' if errors else '预览完成' if preview else '生成成功')
                if preview and not errors:
                    try:
                        unchanged=signature()==start_signature
                    except (ValueError,OSError):
                        unchanged=False
                    if unchanged:
                        targets[:]=obj['targets']
                        watched.clear()
                        watched.update(obj['watched'])
                        approvals[:]=[obj['approval']]
                        verified_preview=start_signature
                        state='当前设置已通过预览'
                    else:
                        verified_preview=None
                        state='预览期间设置已变更，请重新预览'
                elif preview:
                    verified_preview=None
                if not preview:
                    verified_preview=None
                if obj.get('committed'):
                    try:
                        if (config.read_bytes() if config.exists() else b'')!=initial_config:
                            raise ValueError('配置文件已被修改')
                        policy.save_settings(config,values)
                    except Exception as e:
                        obj['warnings'].append('设置未保存：'+str(e))
                if obj.get('warnings'):
                    state+=(' · 已提交' if obj.get('committed') else ' · 未提交')+' · '+obj['warnings'][0]
                status.set(state)
                summary.set(state+'    '+ '    '.join(f"{len(d['keys'])} 个奇观  ·  保护 {len(d['protected'])}  ·  重复 {len(d['duplicates'])}  ·  省份差异 {len(d['map'])}" for d in details))
                focus=[ln for ln in obj['log'].splitlines() if ln.startswith(('!!','保护  ','去重','地图起始','未在','旧成品','来源变化','注意  ','成品 ','新增来源'))]
                show('\n'.join(errors+focus)+'\n\n完整记录\n\n'+obj['log'])
            except Exception as err:
                verified_preview=None
                if action=='build':
                    label='成品已提交，结果报告写入失败' if proc.returncode==21 else '提交状态不确定'
                    summary.set(label)
                    status.set('请先核对成品和备份，勿重复生成。')
                    show(label+'。请检查以下目标、同名描述文件及备份，勿自动重试。'+chr(10)+chr(10).join(t[0] for t in targets)+chr(10)+str(Path(DOC)/'AMR_backups')+chr(10)+str(err))
                else:
                    summary.set('检查结果不可读，未执行生成')
                    status.set('请检查临时目录权限。')
                    show(str(err))
            finally:
                tmp.cleanup()
                finish()
        root.after(150,poll)
    ttk.Label(bottom,textvariable=status,wraplength=330,font=(font,10,'bold')).pack(side='left')
    for label,key,sty in [('生成模组','build','Main.TButton'),('预览检查','preview','Preview.TButton'),('保存设置','save','TButton')]:
        b=ttk.Button(bottom,text=label,style=sty,command=lambda k=key:run(k))
        b.pack(side='right',padx=(7,0))
        buttons.append(b)
        if key=='build':
            build_button=b
            b.state(['disabled'])
    root.protocol('WM_DELETE_WINDOW',lambda:status.set('请等待本次操作完成。') if busy else root.destroy())
    root.update_idletasks()
    w=max(920,root.winfo_reqwidth()+4)
    h=max(660,root.winfo_reqheight()+6)
    w=min(max(960,w),root.winfo_screenwidth()-30)
    h=min(850,root.winfo_screenheight()-110)
    root.minsize(min(w,820),min(h,490))
    root.geometry(f'{w}x{h}')
    root.mainloop()

if __name__=='__main__':
    if len(sys.argv)>1:
        sys.exit(cli())
    try:
        run_window()
    except Exception as err:
        from tkinter import messagebox
        messagebox.showerror('AMR 启动失败',str(err))
        raise
