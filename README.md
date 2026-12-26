# AMR 1.3.6 · 全奇观解锁并搬迁

Windows 图形界面及命令行生成器。以 1.3.5 为基础。本地测试版本，适配 EU4 1.37.x。

先阅读[快速上手](快速上手.txt)。使用成品包时双击 AMR_Generator.exe。源码版需要 Python 3.10+ 和 Tk。Pillow 用于生成封面，缺少它时跳过封面。

```powershell
python -B src/amr_app.py
python -B src/generate.py --preview
python -B src/generate.py check "你的存档.eu4"
python -B -m unittest discover -s src/tests -q
```

执行 `python -B src/generate.py --build` 会真正生成。预览只在临时目录构建，并在工具目录记录预览日志。检查存档只比较键名。另有显式 rescue 命令会改动生成的成品，请先备份。

## 规则

- 默认 move=raw、aimove=yes。旧配置中的显式 aimove=no 仍然有效。后者独立于三种搬迁模式。启用后写入 common/defines/zzzz_amr_ai_move.lua，并扫描同名文件及相同参数。冲突检测不能判断游戏中最终取值。
- 默认启用内置名单及自动识别，手动保护始终优先。自动规则关注通路脚本与具有明确分隔符的特殊键名，无法穷尽所有模组。原版运河文件原样保留。
- 重复定义默认阻止替换。开启去重后跨文件按文件名排序保留首份，同一文件内部重复仍然阻止替换。地图省份替换仅处理 start，不会迁移存档和改写任务脚本。
- 配置详见 [config.example.txt](config.example.txt)。源码优先使用 src/config.txt，通常配置放在工具根目录。首次使用建议在新目录运行。沿用旧 config.txt 时已有显式开关会保留。
- 每次生成记录 AMR_manifest.json，包含版本、来源哈希、保护原因、冲突和主要设置。每次成功替换保留旧成品与 .mod 文件，位于 EU4 用户目录的 AMR_backups。恢复时退出游戏及启动器，另存当前成品后将匹配的目录与同名 .mod 一起放回 mod 目录。
- 老版 package=yes 打包路径已经停用。安装 requirements-dev.txt 后，在 PowerShell 运行 ./build.ps1 生成 dist/AMR_Generator.exe。请勿在运行目录上直接打包。

## 验证范围

132 项自动化测试，另在隔离目录用本机素材检查了原版、风云世纪两千年 v18、安本纳尔和组合播放集。没有通过实际游戏验证 AI 行为、地图通行、决议升级回调与全部中文显示。docs 目录是此前版本的历史记录，1.3.3 的一次性决议已由 1.3.5 的可重复决议替代。

## English

Select your playset, launch EU4 once to the main menu, then exit the game and launcher. Run AMR_Generator.exe, preview and generate. Enable only the matching !AMR build alongside its source mods. Back up saves separately. AI relocation tuning is optional and does not guarantee a complete ban. Do not redistribute generated builds containing third-party assets.
