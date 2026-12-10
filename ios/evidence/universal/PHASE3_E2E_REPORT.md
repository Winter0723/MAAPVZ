# MAAPVZ iOS 通用适配第三阶段：全流程迁移与端到端实机验证报告

- **分支**：`ios-universal`（旧版 `ios-support` 已备份至 `ios-support-legacy @ c5997b4`）
- **实机设备**：iPhone 12（UDID `00008101-000A09283A09001E`，原始横屏 `2532×1170`，短边归一化 `FrameSpace = 1558×720`，竖屏桌面 `720×1558`）
- **作业集（零修改）**：`assets/resource/jobs/pvz_20261210_090646_squad.json`（`林中童话-编队`）
- **状态口径**：严格区分 `verified-live`（真机真实动作通过）、`verified-offline`（真实离线截图验证）、`simulated`（模拟/跨尺寸数学映射）、`unverified`（尚未验证）

---

## 1. 游戏冷启动测试结果（`verified-live`）

- **测试路径**：`runner.py stop`（确认回至 iOS SpringBoard 竖屏 `720×1558`）→ `runner.py run 开始登录 --timeout 120`（运行记录 `ios/runs/20261210-165451-367614`）。
- **结果**：**通过（总耗时 44s，exit code 0）**，全程零人工点击。
- **验证流程**：
  1. `before.png` 捕获竖屏桌面 `720×1558`（证据：`ios/evidence/universal/phase3/stageA_springboard.png`）。
  2. `runner.py` 检测到冷启动任务且当前为竖屏，自动调用 `post_start_app("com.popcap.ios.chs.PVZ2")` 并通过 `_wait_for_landscape(..., timeout_seconds=25.0)` 等待横屏帧 `1558×720` 就绪。
  3. 竖屏期间允许 `IOSPlatformController.screencap()` 获取过渡帧，但 `_validate_xy` 仍强制 `validate_landscape`，禁止任何竖屏触控。

## 2. 自动登录及主界面恢复结果（`verified-live`）

- **自动登录**：冷启动进入横屏后，节点链路依次走通 `启动游戏_选择渠道服` → `点击登录_开始游戏`（中心锚定 ROI `[687, 550, 177, 60]`）→ `示范_前置检查` → `定位_不在主界面` → `定位_特殊界面_公告类` → `返回主界面_关闭按钮` → `定位_全局_服务器通讯中` → `定位_在主界面`。
- **主界面校准**：
  - 新建 `ios/profiles/phone-wide/scenes/home.json`（裁剪真实锚点 `home_shop.png`、`home_arena.png`），`SceneResolver` 实机主界面置信度 `1.0`（`verified-live`）。
  - 在 `ios/resources/pipeline/home.json` 为 `定位_主界面_ui_商店/日常/竞技/植物` 配置 `_ios_strategy: "right"`，`roi: [790, 610, 560, 108]`，`runner.py probe` 四项全命中（score `0.979 ~ 0.990`）。
  - 新增 `ios/resources/image/ios/close_x.png` 与 `close_red_x.png`，修复原版 `叉叉.png` 在 `1558×720` 下仅得 `0.7347` 无法关闭弹窗的问题。
- **子界面恢复验证**：从「图鉴」子界面运行 `runner.py run home --timeout 45`（运行记录 `ios/runs/20261210-170042-373995`），28s 内自动经 `返回主界面_关闭按钮` → `定位_全局_服务器通讯中` 回到 `定位_在主界面`（exit code 0）。

## 3. 各项日常任务的真实验证状态

| 任务 | 入口/别名 | 状态 | 实机运行记录 / 说明 |
|---|---|---|---|
| 每日签到 | `sign` | **verified-live** | `20261210-170124-410401`（21s，exit 0），含「服务器通讯中」等待与回主界面 |
| 好友点赞 | `like` | **verified-live** | `20261210-170234-718275`（实机点出 `+10` 点赞）及 `20261210-170430-380757`（44s，exit 0，含已完成状态关闭返回） |
| 潘妮秘宝 | `penny` | **verified-live** | `20261210-170851-278232`（49s，exit 0），校准普通/稀有/装扮宝箱与关闭按钮；安全跳过非免费宝箱、零付费 |
| 旅行原木 | `wood` | **verified-live** | `20261210-170957-425594`（23s，exit 0），经 `导航_点击日常` → `旅行原木` → 返回主界面 |
| 串联多日常 | `sign like penny wood` | **verified-live** | `20261210-172322-246628`（1m49s，exit 0），4 任务连续执行、Agent 启停清理与回主界面全通 |
| 植物探险 | `explore` | **verified-live（部分）** | `20261210-171814-514052`：成功进入探险界面、识别 `空闲小队: 0/4` 并遍历前 7/9 组世界（`210s` 超时未完最后 2 组），经 `home` 安全退出；禁用钻石/免广告卡 |
| 免广告卡日常 | `diamonds` / `video_card` | **blocked（账号无权益）** | 商店实机截图（`165857/task-before.png`）确认「免广告卡」呈灰态不可用，安全不执行 |
| 碎片挑战 / 埃及8 | `fragment_daily` / `egypt8` | **unverified** | 本阶段优先投入实机时间验证无尽外围与多关闭环，未单测此两项 |

## 4. 无尽外围场景适配清单（仅训练模式）

全部外围配置位于 `ios/resources/pipeline/endless.json` 与 `ios/profiles/phone-wide/scenes/selection.json`，统一使用 `ReferenceSpace` + `_ios_strategy`：

- `主界面 -> 竞技 -> 无尽挑战`：`无尽挑战_点击竞技`（score `0.975`）、`无尽挑战_点击无尽挑战`、`无尽挑战_点击开始挑战`（`center`）—— **verified-live**
- `无尽挑战_自动计数`（`center`, `[880, 360, 260, 70]`）—— **verified-live**
- `无尽挑战_无尽训练`（`center`, `[850, 265, 310, 80]`，严禁正赛）—— **verified-live**
- 世界滑动与选择（`童话世界`、`无尽挑战_点击内部的开始训练`）—— **verified-live**
- 战前选卡与编队（`清空卡牌`、`无尽挑战_切换编队` / `ios/squad_dark.png`、`SelectPlants` 编队选择 `squad_col_roi: [220, 125, 85, 566]`、选定编队 3 与编队 5、`开始战斗`）—— **verified-live**
- 胜利结算与继续训练（`无尽局内_恭喜过关`、`无尽局内_继续挑战`、`无尽训练_继续训练`）—— **verified-live**
- 失败退出（`无尽挑战_失败`、`无尽挑战_提示_返回地图`、`无尽挑战_方案1_失败后重置`）—— 失败界面真实触发并截屏留证（`stageD_defeat_lv5.png`），ROI 已按实机校准，节点恢复动作 **unverified**
- 神器选择与核对（`无尽挑战_选取神器`、`神器界面`、`核对神器`、`装备神器`、`关闭神器界面`）—— ROI 已转换，因当前作业集编队模式未触发外围换神器，**unverified**
- 局内补给（`无尽局内_补给`、`无尽补给_*`、`神器补给_确定`）—— ROI 已转换，训练模式第 1~5 关未弹出补给界面，**unverified**

## 5. 神器及特殊动作验证结果

| 项目 | 状态 | 说明 |
|---|---|---|
| 局内主神器按钮触发（`神器_初始化_神器位置`） | **verified-live** | 第 2~4 关 `once_chain` 实际执行 |
| 葫芦神器大小体型（`神器_初始化_葫芦小/中/大体型`） | **verified-offline（坐标） / unverified（实机弹窗）** | 第 1~4 关清场较快，葫芦充能未满 `50/50`，未在局内弹出体型选择窗口；`artifact_popup.json` 仍保持 `verified-offline` |
| 相机神器（复制 / 粘贴） | **unverified** | 当前训练阵容未装备相机神器 |
| 卡槽形态切换按钮 | **unverified** | 当前编队 3/5 未使用需要局内切换形态的植物 |
| 暂停弹窗与重开入口 | **verified-live（暂停/继续） / unverified（重开点击）** | 第二阶段已实机验证暂停与继续；重开入口已完成可视化与 Dry Run，未在正赛/高关实机点击 |

## 6. 完整无尽单关测试结果（`verified-live`）

- 在训练模式第 1 关（`task-797`，`20261210-174318-721296`）与第 2 关（`task-896`，`20261210-181454-095709`）完整走通：
  `JobSetLoad -> JobSetPlan -> 清空卡牌 -> 切换编队(编队3) -> 开始战斗 -> 进入到局内 -> 重开计数 -> once_chain -> loop_chain -> 恭喜过关 -> 继续挑战 -> 继续训练`。
- 其中暴露并修复了一个关键跨层问题：`BatchSwipe` 在战斗中途画面切至 `settlement` 时，因坐标表已动态切换而缺少战斗坐标键；修复后 `BatchSwipe` 在检测到 `scene` 切至 `settlement`/`home`/`selection`/`supply` 等非战斗安全场景时自动结束动作链返回 `True`，无缝交由 Pipeline 结算节点接管。

## 7. 多关连续运行结果（`verified-live`）

- 运行记录：`ios/runs/20261210-181454-095709`（`--timeout 600`，实际持续 `5m36s`），从训练模式第 2 关起连续自动运行至第 5 关：
  - **第 2 关（普通关）**：自动选编队 3 → 开战通关 → `恭喜过关` → `继续挑战` → `继续训练` → 计数 `2 -> 3`。
  - **第 3 关（普通关）**：自动选编队 3 → 开战通关 → `恭喜过关` → `继续挑战` → `继续训练` → 计数 `3 -> 4`。
  - **第 4 关（普通关）**：自动选编队 3 → 开战通关 → `恭喜过关` → `继续挑战` → `继续训练` → 计数 `4 -> 5`。
  - **第 5 关（Boss 关）**：自动识别为 Boss 关，触发换阵逻辑，向下滑动列表并核对选中 **编队 5**（`第1轮 [1,2,3] -> 下滑 -> 第2轮 [3,4,5] -> 编队5 核对通过 ✓`），进入 Boss 关战斗后因植物练度不足被僵尸进家触发失败弹窗（`stageD_defeat_lv5.png`）。
- **未覆盖情形（如实标注）**：跨表切换（表 2 覆盖 `1~11` 关，第 5 关未到第 12 关换表点）、局内补给界面、重开计数阈值切换。

## 8. 最后一波及收尾链实际触发记录

- 所测未修改作业集 `pvz_20261210_090646_squad.json` 的表 2（`关卡 1~11`）中，普通关与 Boss 关的收尾链均配置为 **0 步**（`agent.log`: `收尾链：普通关 0 步（未配）；boss 关 0 步（未配）`），因此第 2~4 关未执行收尾链。
- `魔音甜菜 + 2×飓风甘蓝` `noint` 0ms 间隔语义及运行时热重载在 `ios/tests/test_provider_and_jobset.py`（`test_ios_runtime_config_reload_and_noint_end_chain_in_agent_subprocess`）与第二阶段实测中继续通过验证。

## 9. 动作时序及性能变化

- **Phase 2 实机基线**：`post_click` 平均 `62.36 ms`，`post_swipe(80ms)` 平均 `145.60 ms`，`魔音甜菜 + 2×飓风甘蓝` `noint` 调度间隔 `0.94 ms` / `0.72 ms`（应用层零额外 sleep）。
- **Phase 3 性能影响评估**：
  - `BatchSwipe` 的 `_non_battle_scene_exited()` 仅在动作失败或 `_watch_check()` 后复查已缓存的 `_RUNTIME_SCENE`（文件 `mtime_ns` 未变时直接 `return`），**未对普通连续点击/种植增加任何额外截图或全局等待**。
  - `SceneResolver` 增加 `unknown` 诊断图保存节流（连续同尺寸最多保存前 3 张或每 10 秒 1 张），消除了登录/日常界面数十次重复 PNG 落盘造成的 I/O 拖慢。

## 10. 本轮新增的布局配置及 Pipeline 覆盖

- **布局与图像资源**：
  - `ios/profiles/phone-wide/scenes/home.json`（`verified-live`）+ `anchors/home_shop.png`、`anchors/home_arena.png`
  - `ios/profiles/phone-wide/scenes/selection.json`（补充 `squad_col_roi`、`squad_swipe_begin/end`、`select_*` 并升级关键点为 `verified-live`）
  - `ios/resources/image/ios/close_x.png`、`close_red_x.png`、`squad_dark.png`（实机重新裁剪）
- **Pipeline 最小覆盖（全部使用 `ReferenceSpace` + `_ios_strategy`）**：
  - `ios/resources/pipeline/home.json`
  - `ios/resources/pipeline/daily.json`
  - `ios/resources/pipeline/endless.json`（扩展外围入口、训练模式、选卡/神器、补给、失败节点）
  - `ios/profiles/platform.json`（补全 `点击登录_开始游戏` 重试链）
- **几何审计结果**（`audit_pipeline_geometry(Path("ios/resources/pipeline"))`）：
  `roi=81, target=1, target_offset=0, roi_offset=0, swipe_begin=3, swipe_end=3`，全部 `relative`/`center`/`left`/`right`/`top`/`bottom` 策略在 `960~1800` 宽度下通过边界校验，零 `_ios_strategy` 泄漏。

## 11. 通用引擎修改情况及修改原因（按架构层归因）

1. **L1 设备控制层（`ios/controller.py`）**：新增 `allow_portrait_screencap` 与 `allow_black_frames` 构造参数（默认均 `False`），支持冷启动竖屏桌面/旋转过渡截图；`_validate_xy` 始终调用 `validate_landscape`，严格禁止任何竖屏下触控。
2. **L3 场景识别层（`ios/scenes/resolver.py`）**：为连续同尺寸 `unknown` 诊断图增加保存节流（前 3 张 / 10 秒），保持 `layout_safe=False` 安全阻断不变。
3. **L4 资源适配层（`ios/resource_adapter.py`）**：新增 `translate_override_map()` 并完善 `_translate_node()` 对 4 元矩形 `begin`/`end` 的 `rect_transform` 支持。
4. **Runner 生命周期层（`ios/runner.py`、`ios/tasks.py`）**：冷启动任务遇到竖屏桌面自动拉起游戏并等待横屏帧后再初始化布局；`PLATFORM` 覆盖先经 `translate_override_map` 翻译后再合并到任务 `override`；`tasks.py` 增加 `cached_image` 异常保护与启动黑屏标志检查。
5. **L5 原版 Agent 钩子层（env-gated，仅设 `MAAPVZ_IOS_RUNTIME_CONFIG` 时生效）**：
   - `agent/select_plant/custom_select_plant.py`：读取运行时 `squad_col_roi`、滑动起终点及槽位坐标。
   - `agent/actions/batch_swipe.py`：在战斗途中画面安全切换至 `settlement`/`home`/`selection`/`supply` 等非战斗场景时返回 `True`，交由 Pipeline 后续节点处理；`layout_safe=False` 仍阻断返回 `False`。

## 12. Android 回归测试结果

- `git diff -- agent/assets/resource/coords.json assets/resource/pipeline/ assets/resource/jobs/`：**完全为空（0 字节改动）**。
- `.\.venv\Scripts\python.exe -X utf8 check_resource.py assets\resource`：**通过（exit 0）**。
- `.\.venv\Scripts\python.exe -X utf8 agent\jobset\selfcheck.py`：**全部通过（exit 0）**。
- `.\.venv\Scripts\python.exe -X utf8 -m compileall -q ios agent`：**通过（exit 0）**。
- `.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s ios/tests -v`：**23/23 全部通过（7.400s）**。

## 13. 已完成、部分完成、阻塞及未验证事项

- **已完成（`verified-live`）**：冷启动登录、公告关闭、主界面识别与恢复、日常 `sign`/`like`/`penny`/`wood` 单项与串联、无尽训练模式外围导航、童话森林进入、编队 3/5 选择、第 1~4 关通关结算与继续训练、第 5 关 Boss 关识别与切换。
- **部分完成**：`explore`（进入与 7/9 组世界遍历 `verified-live`，完整退出因 210s 超时未收尾）；`无尽挑战_失败`（触发与截图 `verified-live`，自动点返回地图节点待独立复测）。
- **阻塞（需用户手动提供游戏状态）**：
  1. **免广告卡（`diamonds`/`video_card`）**：当前账号商店「免广告卡」呈灰态，需开通权益后才能实机验证。
  2. **葫芦神器 50/50 弹窗 / 相机神器 / 形态切换植物**：需在能量充能满或携带对应神器/植物的关卡中才能截取实机弹窗并升级为 `verified-live`。
  3. **第 12 关以后收尾链与换表 / 补给界面**：当前训练进度在第 5 关 Boss 关，需要更高植物练度或继续推进至第 12 关以后触发自然收尾链与补给界面。
- **未验证**：`fragment_daily`、`egypt8`、其他真实设备（如传统 iPhone / iPad 实机）。

## 14. 设备支持状态矩阵

| 设备 / 布局族 | 归一化分辨率 | 状态 | 说明 |
|---|---|---|---|
| `phone-wide`（iPhone 12 实机） | `1558×720` | **verified-live** | 本轮全流程主验证设备 |
| `phone-wide` 其他宽度（1559~1565） | `1559~1565×720` | **simulated** | 统一布局引擎与资源边界单测通过 |
| `phone-classic`（SE / 8 / 8 Plus） | `1280~1281×720` | **simulated** | 离线映射与资源边界单测通过，无真机 |
| `tablet-classic` / `tablet-wide` / `tablet-mini` | `960~1103×720` | **simulated** | 离线映射与资源边界单测通过，无真机 |
| 未知宽屏（如 `1800×720`） | `1800×720` | **simulated** | 通用 `relative`/锚定策略边界校验通过 |

## 15. 实机截图、日志及失败现场索引

- **Phase 3 实机证据目录**：`ios/evidence/universal/phase3/`
  - `stageA_springboard.png`（竖屏桌面 `720×1558`）、`stageA_home_after.png`（冷启动登录后主界面）
  - `stageB_home.png`、`stageB_almanac_before.png`、`stageB_home_recovered.png`
  - `stageC_sign.png`（含服务器通讯中恢复）、`stageC_like.png`、`stageC_penny_modal.png`、`stageC_wood.png`、`stageC_explore.png`
  - `stageD_settlement_lv1.png`、`stageD_endless_training_lv2.png`、`stageD_defeat_lv5.png`（第 5 关 Boss 关失败现场）
- **关键运行日志**：
  - 冷启动登录：`ios/runs/20261210-165451-367614/`
  - 日常四连：`ios/runs/20261210-172322-246628/`
  - 无尽第 2~5 关：`ios/runs/20261210-181454-095709/`

## 六、正赛无尽与后续闭环校准（2026-12-10 补充）

1. **9×5 地图网格与葫芦弹窗校准**（`ios/profiles/phone-wide/scenes/battle.json`、`artifact_popup.json`）：
   - 依据真机截图与用户核验，修正 `grid.corners` 为 `tl:[641,158], tr:[1370,158], bl:[641,594], br:[1370,594]`（45 个格点居中于草坪格子中心，`grid_overlay_fixed_1558x720.png` 核验通过）。
   - 校准葫芦神器弹窗面板 `artifact_popup_panel: [904, 540, 241, 81]` 与小/中/大体形点 `[951, 579]` / `[1027, 579]` / `[1103, 579]`（`gourd_overlay_fixed_1558x720.png` 核验，`verified-offline`；0/50 可用、≤33/50 可点开、50/50 灰显不可用）。
2. **`last_wave_roi`（`无尽挑战_收尾`）重新校准**：
   - 将 `last_wave_roi` 从 `[710, 8, 120, 72]` 修正为 `[877, 18, 54, 54]`（`strategy: "right"`），紧致覆盖进度条最左端最后一波僵尸头像，避免误匹配前方旗帜。
3. **局内 `battle` 场景 4 锚点抗遮挡加固**：
   - 新增 `battle_energy_bean`（`[731, 653, 52, 52]`, `bottom`）与 `battle_deck`（`[97, 648, 56, 58]`, `left`），与 `battle_pause`、`battle_shovel` 构成 4 选 2 判定；离线回放第 5 关 `diag_unknown_1558x720_004.png` 与第 87 关大绿叶遮挡现场 `diag_unknown_1558x720_011.png` 均恢复识别为 `battle`（`confidence=1.0`）。
4. **正赛无尽实机验证（`ios/runs/20261210-192743-788290`）**：
   - 使用未修改作业集 `pvz_20261210_090646_squad.json` 从主界面启动正赛无尽：
   - **自动计数**：`无尽挑战_自动计数` 识别「第85天」→ 计数器设为 `85`（匹配表1 关卡 61~149）。
   - **第 85 关（Boss 关）**：`编队 2` → 葫芦神器核对装备 → `无尽挑战_局内识别boss关` → `无尽挑战_组合动作_循环_boss` → **过关结算**（`147300` 分，`85 -> 86`，`ranked_lv85_boss_clear.png`）。
   - **第 86 关（普通关）**：自动切回 `编队 1` → 单次种植链 → `无尽挑战_收尾`（新 `last_wave_roi` 自然命中，第 40/43 步）→ `无尽挑战_组合动作_收尾`（魔音甜菜 + 双飓风甘蓝）→ **过关结算**（`86 -> 87`，`ranked_lv86_last_wave.png`、`ranked_lv86_clear.png`）。
   - **第 87 关**：进局后因大绿叶前景遮挡 `battle_pause` + `battle_shovel` 触发保护停止，已由 4 锚点 `battle_deck` 修复。
5. **免广告卡每日钻石（`diamonds`）实机验证**：
   - `ios/runner.py run diamonds --timeout 90`（`ios/runs/20261210-194816-351896`）执行通过，零付费点击。
   - 已在 `ios/resources/pipeline/daily.json` 补充 `执行每日50钻`、`iOS_领取钻石_模板`、`iOS_领取钻石_颜色`、`领取钻石` 覆盖（实机商店弹窗 `diamonds_shop_dialog.png` 显示今日免费钻石已领完呈灰色 `今日剩余0次`，`ColorMatch` 安全跳过）。
6. **最终门禁结果**：
   - `unittest discover -s ios/tests -v`：**23/23 通过**（`8.633s`）
   - `compileall -q ios agent`：通过（`exit=0`）
   - `check_resource.py assets\resource`：通过（`exit=0`）
   - `agent\jobset\selfcheck.py`：全部通过（`exit=0`）
   - `git diff -- agent/assets/resource/coords.json assets/resource/pipeline/ assets/resource/jobs/`：空 diff（Android 零修改）
   - `audit_pipeline_geometry('ios/resources/pipeline')`：通过（`roi: 83, target: 3, swipe_begin: 3, swipe_end: 3`）

