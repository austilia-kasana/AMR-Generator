# AMR 1.3.6.1 · 全奇观解锁并搬迁

适用于 Windows 上的 EU4 1.37 系列。生成器按当前播放集制作本地兼容模组。第一次使用请看随包的《快速上手.txt》。覆盖确认框会列出最终路径，请逐个核对。

## 常用设置

默认开放普通奇观搬迁、保护特殊项目、降低 AI 搬迁倾向，提供一键三级决议。费用与时间填写减免百分比，填 90 表示保留约一成。手动配置请参考 config.example.txt。在「高级设置」中检查特殊保护、来源和存档键名。

- 搬迁前请等升级完工。提示是静态提醒，无法识别隐藏队列。旧省可能继续施工，第三方事件或附庸增益可能绑定原省。
- 实验性 AI 异地限制与降低倾向独立，可能误锁或改变增益判定。重启工具恢复关闭，已生成的成品需关闭后重新生成。两项都无法保证杜绝重复施工。
- 存档检查只读，仅比较可识别的奇观键名。工具不修复旧订单、不退款。重复定义默认停止。动态奇观、特殊汉化和同名覆盖需自行核查。联机及数百年长局未充分验证。
- 曾在切换国家、加钱和取消搬迁后遇到局内重读超时，原版也有记录。原因未确定。请保留原档，回主菜单读取副本。

## 确认与恢复

预览后修改选项要重新预览。保存相同设置可保留预览。生成时会复核输入和目标，请在操作期间关闭游戏及启动器，避免同时更新模组。工具目录独立，输出路径仍由当前 EU4 用户目录决定。

如已显示提交成功，即使日志写入失败也请先检查成品。结果不明时核对 mod 下的成品目录、同名 .mod、AMR_manifest.json 和 AMR_backups。不要直接重试。

恢复时先退出游戏和启动器。另存现有成品目录和相邻 .mod，核对 AMR_backups 下同一时间戳备份是否完整。移开对应的两项，再将备份中的两项复制回 mod，检查启动器选择。勿替换整个 mod 文件夹。备份不包含存档。断电或外部程序同时写入时无法保证自动恢复。

## 命令行与源码

在 PowerShell 中运行以下命令，先查看预览，再将最后一行的占位文字替换为报告中的 64 位摘要。窗口程序可通过管道读取输出。

```powershell
.\AMR_Generator.exe --help | Out-Host
.\AMR_Generator.exe --preview | Out-Host
.\AMR_Generator.exe --build --confirm-output=替换为预览摘要 | Out-Host
```

摘要核对本体路径、读取的奇观文件、配置、启动记录、模组描述及生成内容和旧目标。来源记录中的生成时间不参与新成品摘要。输入改变后请重新预览。请勿公开含本机路径的原始日志。

源码包使用 Windows Python 3.14。安装 requirements-dev.txt 的依赖后运行 build.ps1，测试通过后在 dist 生成程序。

## English quick start

Back up your saves. Launch the selected playset once, then close EU4 and the launcher. Extract the archive to a writable folder and run AMR_Generator.exe. Preview the sources and check the destination before confirming. Enable only the matching !AMR entry at the top of your playset. Regenerate after changing mods.

Finish upgrades before moving monuments. The warning cannot inspect queues. Reduced AI relocation desire does not prevent all moves. The separate experimental restriction resets on restart. Regenerate with it off to remove the restriction. Save checks are read-only. For recovery, restore the matching folder and .mod together from AMR_backups with the game and launcher closed. Saves are separate.

EXE SHA-256  f9b57043ba37e3c2af2b8cba053604cd5f160fdc125209ddc466d236713f1fb1
