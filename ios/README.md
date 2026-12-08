# MaaPVZ iOS Runner

在 macOS 上通过 USB 控制已配对的 iPhone。原版任务由 MaaFramework 5.16.1 的 Tasker、Resource 和项目自带的 AgentServer 执行。当前完成整局验收的设备是 iPhone 12，游戏是《植物大战僵尸 2》国服。[埃及 8 实测与兼容清单](evidence/COMPATIBILITY.md) · [五项日常实测记录](evidence/RESULTS.md)

## 安装与连接

在仓库根目录执行。已有 Python 3.12 项目虚拟环境时，从安装依赖开始。首次配置需要上游 OCR 模型。

```sh
brew install python@3.12 uv scrctl/tap/xdb
uv venv --python 3.12 --seed .venv
.venv/bin/python -X utf8 -m pip install -r ios/requirements.txt
git submodule update --init assets/MaaCommonAssets
.venv/bin/python -X utf8 tools/configure.py
.venv/bin/python -X utf8 -m pip check
```

iPhone 须信任 Mac 并开启开发者模式。首次配对和准备开发者磁盘映像后，可用以下命令确认设备和游戏标识。Runner 从 PATH 查找 xdb，仅选 USB 设备。请保留 xdb 本机回环监听。多设备时在子命令前加 `--udid <设备标识>`。截图用 Pillow 保存，控制期间可切换 Mac 的前台应用。

```sh
xdb -d pair
xdb -d ddi prepare
xdb -d ddi status
.venv/bin/python -X utf8 ios/runner.py devices
.venv/bin/python -X utf8 ios/runner.py bundle
```

## 选择并运行任务

```sh
.venv/bin/python -X utf8 ios/runner.py list
.venv/bin/python -X utf8 ios/runner.py options fragment
.venv/bin/python -X utf8 ios/runner.py run daily --plan
.venv/bin/python -X utf8 ios/runner.py run egypt8
```

`list` 枚举当前上游任务、预设和本地简称。`options` 输出任务成员、全局选项、可选值、子选项、默认值和覆盖字段。`--plan` 离线显示队列、入口和实际提交的任务覆盖，可以在连接手机前检查。

| 入口 | 从哪里开始、会执行什么 |
| --- | --- |
| `run egypt8` | 在神秘埃及第 8 关附近的地图启动。默认使用原版刷取次数 1，经结算回地图停止。|
| `run fragment` | 在已登录的游戏主界面启动原版碎片挑战，可配置植物和阵容。实际运行可能使用当日挑战次数。|
| `run endless` | 遵循原版默认值“编辑作业集”。执行已保存的本地作业见下节。|
| `run daily` | 展开上游“日常任务”预设，仅运行其中启用的成员。用 `--plan` 查看当前顺序。|
| `run sign like` | 顺序运行签到和好友点赞。单项失败或用户中断时结束队列。|
| `run home` / `sign` / `like` / `penny` / `wood` | 常用别名与快捷入口，均通过 `VirtualController` 运行原版任务与 `示范_前置检查`。|
| `run video_card` / `run diamonds` | 分别运行原版“免广告卡”全部五项日活（50 钻、潘妮普通宝箱 1 次、超 Z 钥匙、装扮转基因 2 次、红水晶 3 次）或单独测试每日 50 钻。|
| `bash ios/daily_full.sh` | 从桌面冷启动 PVZ2，自动登录、关闭公告并顺序执行完整日常任务后返回主界面。|

`tasks` 列出本地别名与快捷入口。`run` 也接受原版中文任务或预设名称，名称含空格或括号时用引号。每个任务默认限时 300 秒，使用 `--timeout 秒数` 可设置本次队列中每项的限时。各任务自行使用上游的次数和识别条件。Ctrl+C 或 SIGTERM 停止执行。运行目录 `ios/runs/<时间>/` 包含 Runner、Maa、Agent 日志、步骤图及末帧，多任务队列的步骤图按序号分目录保存。退出码 0 表示完成，1 表示运行失败，2 表示参数错误或只读探针未全部命中。

### 任务选项与作业集

将如下内容保存为 `fragment.json`。任务键使用 `list` 中的原版名称，选项键和值见 `options`。多选用数组，单输入框支持标量或以输入框名为键的对象。选择父选项后才能填写其子选项。

```json
{
  "global": {"高级设置": "No"},
  "tasks": {
    "碎片挑战(beta)": {
      "选择植物碎片": ["烈焰菇", "蒲公英"],
      "巨人危机配置": "二阶仙人掌",
      "邪恶入侵配置": "二阶猕猴桃"
    }
  }
}
```

```sh
.venv/bin/python -X utf8 ios/runner.py run fragment --config fragment.json --plan
.venv/bin/python -X utf8 ios/runner.py run fragment --config fragment.json
```

无尽挑战沿用原版作业集编辑器和 JobSetLoad、JobSetPlan、JobSetFight。本地作业保存在 `assets/resource/jobs/<代码>.json`。在配置中选择“使用本地作业集”时读取编辑器写入的 `jobs/current.json`。也可以通过 `--jobset` 指定已有文件的代码，并保留“起始关卡”等原版参数。以下命令中的代码需换成已保存的作业代码。

```sh
.venv/bin/python -X utf8 ios/runner.py run endless --jobset 作业代码 --plan
.venv/bin/python -X utf8 ios/runner.py run endless --jobset 作业代码
```

关内启动的配置示例为 `{"tasks":{"无尽挑战(beta)":{"作业集模式":"使用本地作业集","何处开启":"关内","无尽_起始关卡":87}}}`。将文件交给同一命令的 `--config`。上游标注“别用”的远程作业模式缺少可执行的远程加载逻辑。

### 截图、识别和启停

| 命令 | 作用 |
| --- | --- |
| `start` / `stop` | 查询实机应用清单后启动或关闭游戏。若在系统桌面上，请先用 `start`，待游戏转为横屏后再运行任务。 |
| `shot --raw` / `shot` | 保存设备原始截图 / Maa 短边缩放后的完整截图。 |
| `probe --original [节点 ...]` | 在同一帧上用原始资源做只读识别，无参数时检查四个主界面标志。 |
| `probe [节点 ...]` | 使用全帧日常覆盖做只读识别，记录 ROI、匹配框和分数。 |
| `tap X Y` / `swipe X1 Y1 X2 Y2` | 用短边缩放后的全帧坐标手动调试一次。 |

## 控制器与资源维护

`device.py` 负责宿主上的 xdb 发现、应用查询和原生 IOSController。设备 UDID 在启动时选择。`virtual_controller.py` 负责截图与双向坐标转换，`scene_detector.py`、`scene_resolver.py` 根据实机锚点及抗抖时间选择映射。iPhone 12 实测原始横屏 2532×1170，短边缩放后 1558×720。上游任务通过 1280×720 逻辑帧识别。普通画面使用居中窗口；选卡、战斗使用各自的分区映射。触点在按下时固定本次手势使用的映射。

原版 Click、连续点击、Swipe、LongPress、TouchDown/Move/Up、MultiSwipe、StartApp、StopApp 和 US 键盘布局 ASCII 输入接入原生设备。多指限独立触点 0–4。当前 Maa 版本的并发滑动使用单段、正 10 毫秒整数倍时长；上游埃及 1 的全屏扫金币动作超过 5 指。Android Shell、控件树、渠道服悬浮窗、ADB 剪贴板和依赖这些能力的创意庭院分支受限。传输失败会终止当前任务并保留最后可用的截图。

资源按以下顺序生效：

1. `interface.py` 读取上游 `assets/interface.json` 及其 JSONC 导入，按资源项加载模板、OCR 和 Pipeline。
2. `config.json` 按短边缩放后完整帧尺寸选择 profile。所有 `run` 任务统一通过 `VirtualController`（1280×720 逻辑帧）叠加该 profile 的 `logical/` 最小覆盖。
3. 所有任务将 `profiles/platform.json` 加入基础资源，再编译全局、任务和嵌套选项，按节点字段合并。平台保护最后覆盖本次任务选项。它限制购买、额外次数、存档覆盖、通用确认及 Android 专属操作，并将 `点击登录_开始游戏` 接入原版 `示范_前置检查` 处理延迟公告。原始安卓资源由上游继续维护。
4. `runner.py` 为所有任务启动项目环境中的 `agent/main.py`，`tasks.py` 提交原版入口并记录节点。埃及 8、植物探险、日常碎片挑战、免广告卡与主界面恢复快捷入口的默认选项只在 CLI 配置中定义。

添加设备时，先保存 `shot --raw`、`shot` 与 `probe --original` 的结果。为已测量的尺寸在 `profiles/` 增加 profile，并在 `config.json` 登记。几何参数、锚点及阈值分别见现有 profile 的 `geometry.json` 与 `anchors.npz`。只有已复现的识别差异才放入对应坐标系的 Pipeline 或模板覆盖。相同尺寸但布局不同的设备需要独立校准和选择条件。Windows 宿主与其他尺寸尚待实机验证。

可离线运行 `.venv/bin/python -X utf8 -m unittest discover -s ios/tests -v`，检查配置、输入派发和付费面板保护。
