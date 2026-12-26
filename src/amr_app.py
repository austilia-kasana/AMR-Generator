"""桌面入口。工作进程每次重新读配置，防止不同构建之间共享状态。"""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import traceback

import amr_policy as policy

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
            data=dict(details=generate._details,issues=generate._issues,log=generate.txt)
            code=2 if generate._issues else 0
    except SystemExit as err:
        if not status:
            return err.code
        code=err.code or 0
        data=dict(details=[],issues=['检查未通过'] if code else [],log=str(err))
    except Exception as err:
        log=traceback.format_exc()
        if sys.stderr:
            print(log,file=sys.stderr)
        data=dict(details=[],issues=[str(err)],log=log)
        code=1
    if status:
        Path(status).write_text(json.dumps(data,ensure_ascii=False),encoding='utf-8')
    elif code==1:
        from amr_env import CFGDIR
        Path(CFGDIR,'生成日志.txt').write_text(data['log'],encoding='utf-8')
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
    root.title('AMR  ·  全奇观解锁并搬迁')
    root.configure(bg='#f2f5f5')
    root.option_add('*Font', ('Microsoft YaHei UI',10))
    root.option_add('*tearOff', False)
    style=ttk.Style()
    style.theme_use('clam')
    bg='#f2f5f5'
    ink='#18323b'
    teal='#0c706a'
    grey='#526773'
    font='Microsoft YaHei UI'
    style.configure('.',font=(font,10),background=bg,foreground=ink)
    style.configure('TNotebook',borderwidth=0)
    style.configure('TNotebook.Tab',padding=(18,7),foreground=grey,background='#e3eaeb')
    style.map('TNotebook.Tab',background=[('selected','white')],foreground=[('selected',teal)])
    for cls in ('TFrame','TLabel','TRadiobutton','TCheckbutton'):
        style.configure('Card.'+cls,background='white')
        style.map('Card.'+cls,background=[('active','#e8f6f3')])
    style.configure('Head.TLabel',font=(font,11,'bold'),foreground=teal,background='white')
    style.configure('Hint.TLabel',font=(font,9),foreground=grey,background='white')
    style.configure('TButton',padding=(13,6),background='white',borderwidth=1)
    style.map('TButton',background=[('active','#e2efef')])
    style.configure('Main.TButton',font=(font,10,'bold'),background=teal,foreground='white',borderwidth=0,padding=(21,8))
    style.map('Main.TButton',background=[('disabled','#829b9a'),('active','#065d58')],foreground=[('disabled','white')])
    style.configure('Treeview',rowheight=27,background='white',fieldbackground='white')
    style.map('Treeview',background=[('selected',teal)])
    style.configure('TEntry',padding=5)
    config=Path(CFGDIR)/'config.txt'
    mode=tk.StringVar(value=cfg.MAKE_MOVE)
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
    top=tk.Frame(root,bg=ink,padx=22,pady=13)
    top.pack(fill='x')
    tk.Label(top,text='AMR',font=('Segoe UI',17,'bold'),bg=ink,fg='#ecc47d').pack(side='left')
    tk.Label(top,text='   全奇观解锁并搬迁',font=(font,14,'bold'),bg=ink,fg='white').pack(side='left')
    tk.Label(top,text='  '+policy.VERSION,font=('Segoe UI',10),bg=ink,fg='#bad1d4').pack(side='left')
    tk.Label(top,textvariable=current,bg=ink,fg='white').pack(side='right')
    bottom=ttk.Frame(root,padding=(20,10,20,16))
    bottom.pack(side='bottom',fill='x')
    tabs=ttk.Notebook(root)
    tabs.pack(fill='both',expand=True,padx=20,pady=(14,0))
    def page(name):
        p=ttk.Frame(tabs,style='Card.TFrame',padding=(21,15))
        tabs.add(p,text=name)
        return p
    basic=page('搬迁与升级')
    special=page('特殊奇观')
    advanced=page('来源与兼容')
    results=page('检查结果')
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
    heading(basic,'搬迁规则')
    for val,title,desc in [('raw','开放搬迁','玩家和 AI 都可移动普通奇观，保护名单优先。'),
                           ('keep','保留作者限制','沿用原来的移动按钮与耗时，仍放宽玩家使用条件。'),
                           ('ai','全部禁止','同时关闭玩家和 AI 的奇观移动按钮。')]:
        r=row(basic)
        ttk.Radiobutton(r,variable=mode,value=val,text=title,width=15,style='Card.TRadiobutton').pack(side='left')
        ttk.Label(r,text=desc,style='Hint.TLabel').pack(side='left')
    line(basic)
    heading(basic,'AI 搬迁倾向')
    check(basic,'降低 AI 主动搬运奇观的倾向',ai)
    hint(basic,'默认开启。将四项搬迁参数归零，保留玩家搬迁和 AI 建造、升级。仍可能发生搬迁。')
    line(basic)
    heading(basic,'决议与建造')
    check(basic,'一键升到三级    免费，可重复使用。原模组的升级奖励可能触发。',tier)
    check(basic,'升级打折决议    每次切换扣 50 杜卡特，可与一键三级同时启用。',discount)
    r=row(basic)
    for name,var in [('建造费用减免',cost),('建造时间减免',days)]:
        ttk.Label(r,text=name,style='Card.TLabel').pack(side='left')
        ttk.Entry(r,textvariable=var,width=6).pack(side='left',padx=7)
        ttk.Label(r,text='%       ',style='Card.TLabel').pack(side='left')
    hint(basic,'填写 0 至 100。填 0 保持原值，填 90 表示只需原来的约一成。')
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
    def add_selected(var):
        selected=table.selection()
        if not selected:
            status.set('请先预览，再选一项奇观。')
            return
        keys=[table.item(i,'values')[0] for i in selected]
        try:
            var.set(', '.join(sorted(policy.keys(var.get())|set(keys))))
            status.set('已添加，请重新预览。')
        except ValueError as err:
            status.set(str(err))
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
    logbox=tk.Text(results,wrap='word',height=12,bg='#f4f8f8',relief='flat',fg=ink,padx=12,pady=9,font=(font,9),state='disabled')
    scroll(results,logbox)
    def show(s):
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
    def finish():
        nonlocal busy
        busy=False
        for b in buttons:
            b.state(['!disabled'])
    def run(action):
        nonlocal busy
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
            if not preview and not checking:
                policy.save_settings(config,values)
            if action=='save':
                status.set('已保存设置，尚未生成。')
                return
            playset()
            tmp=tempfile.TemporaryDirectory(prefix='AMR-ui-')
            result=Path(tmp.name)/'result.json'
            env=dict(os.environ,AMR_UI_RESULT=str(result),PYTHONUTF8='1')
            if preview:
                testconfig=Path(tmp.name)/'preview.txt'
                if config.exists():
                    shutil.copyfile(config,testconfig)
                policy.save_settings(testconfig,values)
                env['AMR_PREVIEW_CONFIG']=str(testconfig)
            args=command(preview)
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
        tabs.select(results)
        summary.set('正在检查存档…' if checking else '正在预览…' if preview else '正在生成…')
        show('正在检查来源和搬迁规则。')
        def poll():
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
                status.set(state)
                summary.set(state+'    '+ '    '.join(f"{len(d['keys'])} 个奇观  ·  保护 {len(d['protected'])}  ·  重复 {len(d['duplicates'])}  ·  省份差异 {len(d['map'])}" for d in details))
                focus=[ln for ln in obj['log'].splitlines() if ln.startswith(('!!','保护  ','去重','地图起始','未在','旧成品','来源变化','注意  ','成品 ','新增来源'))]
                show('\n'.join(errors+focus)+'\n\n完整记录\n\n'+obj['log'])
            except Exception as err:
                summary.set('无法读取生成结果')
                status.set('请检查生成日志。')
                show(str(err))
            finally:
                tmp.cleanup()
                finish()
        root.after(150,poll)
    ttk.Label(bottom,textvariable=status,wraplength=310).pack(side='left')
    for label,key,sty in [('生成模组','build','Main.TButton'),('预览检查','preview','TButton'),('保存设置','save','TButton')]:
        b=ttk.Button(bottom,text=label,style=sty,command=lambda k=key:run(k))
        b.pack(side='right',padx=(7,0))
        buttons.append(b)
    root.protocol('WM_DELETE_WINDOW',lambda:status.set('请等待本次操作完成。') if busy else root.destroy())
    root.update_idletasks()
    w=max(795,root.winfo_reqwidth()+4)
    h=max(590,root.winfo_reqheight()+6)
    root.minsize(w,h)
    root.geometry(f'{w}x{h}')
    root.mainloop()

if __name__=='__main__':
    if len(sys.argv)>1:
        sys.exit(worker())
    try:
        run_window()
    except Exception as err:
        from tkinter import messagebox
        messagebox.showerror('AMR 启动失败',str(err))
        raise
