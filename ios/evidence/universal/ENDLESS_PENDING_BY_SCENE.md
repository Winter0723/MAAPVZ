# 无尽挑战待校准节点按游戏场景归类清单

> 审计工具：`ios/tools/audit_ios_nodes.py`（已修复按任务作用域隔离 Anchor，消除原跨任务泄漏导致的 236 个伪可达节点）。
> 真实无尽可达节点总数：**154**（静态可达 110 + Agent 动态 44）。

## 一、已完成批量校准的无尽关联场景

| 场景 | 关联节点数 | 已有真实截图证据 | 共享语义坐标 / ROI | 状态 |
|---|---:|---|---|---|
| 暂停与重开确认弹窗 | 10 | `35-通用_重开.png`、`error.png` | `pause_continue_roi` / `pause_restart_roi` / `pause_restart_confirm_roi` / `保存并退出 [450,522,195,56]` | `verified-offline` |
| 局内战斗（网格/卡槽/工具/Boss/收尾） | 20+ | `ranked_lv85_boss_start.png`、`ranked_lv86_last_wave.png` | `battle.json` 9×5 网格、8 卡槽、`last_wave_roi [877,18,54,54]` | `verified-live` / `verified-offline` |
| 选卡与编队切换 | 12 | `13-无尽挑战_识别开始战斗.png`、`18-无尽_选择编队.png` | `squad_col_roi [220,125,85,566]`、`iOS_配队_暗色模板` | `verified-live` / `adapted` |
| 神器选择与核对 | 8 | `22-无尽挑战_核对神器.png` | `endless.json` 神器列表/详情/装备 | `verified-live` / `adapted` |
| 无尽外围入口/正赛/训练/重置/结算 | 16 | `191956/before.png`、`192049/before.png`、`ranked_lv85_boss_clear.png` | `开始挑战 [920,520,260,110]`、`自动计数 [890,390,260,80]`、`继续挑战 [855,621,179,50]` | `verified-live` / `verified-offline` |

## 二、剩余 7 个无尽 `pending-calibration` 节点（缺真实 iOS 截图，严禁虚构）

| 场景 | 节点名 | 来源文件 | 待校准字段 | 所需用户提供的游戏状态 / 截图 |
|---|---|---|---|---|
| 无尽 149 关通关 | `无尽挑战_完成` | `0300Endless_fight.json` | `roi`（「最后一关」） | 打通第 149 关后的「最后一关」结算/提示截图 |
| 无尽补给金币查看 | `无尽补给_使用金币查看` | `04_Endless_Supply.json` | `roi` | 局内触发补给弹窗且「使用金币查看」开启时的真实截图 |
| 80 植物局外选卡 | `无尽选卡_80个植物_一键选择`、`无尽选卡_80个植物_确定` | `0601_80plant_choose_2/3.json` | `roi` | 触发「选择80个植物」界面时的真实截图（含一键选择与确定按钮） |
| 星系世界选择界面 | `定位_特殊界面_星系` | `back_extra.json` | `roi`（世界名称标签） | 进入星系转盘页面时的真实截图 |
| 通用返回误入界面兜底 | `定位_特殊界面_双人对决局内`、`定位_特殊界面_回忆之旅` | `back_extra.json` | `roi` | 进入双人对决局内 / 回忆之旅界面时的真实截图（仅全局 `定位_不在主界面` 回退兜底用到） |
