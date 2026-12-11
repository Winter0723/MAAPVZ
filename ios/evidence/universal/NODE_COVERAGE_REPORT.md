# MAAPVZ iOS 全量 Pipeline 节点覆盖率报告

## 一、总体统计

- 原版 + iOS 节点总数：**1451**（JSONC 解析错误：0）
- 未审计节点数（`unaudited`）：**0**
- 审计完成率：**100.00%**

### 按状态分布

| 状态 | 数量 | 占比 |
|---|---:|---:|
| `adapted` | 576 | 39.7% |
| `pending-calibration` | 449 | 30.9% |
| `reused` | 366 | 25.2% |
| `unsupported` | 43 | 3.0% |
| `verified-live` | 6 | 0.4% |
| `verified-offline` | 11 | 0.8% |

### 按适配类别分布

| 类别 | 数量 |
|---|---:|
| `A:reused` | 366 |
| `B:geometry` | 392 |
| `C:ios_resource` | 27 |
| `D:agent_platform` | 143 |
| `E:platform_specific` | 74 |
| `F:pending_calibration` | 449 |

## 二、无尽挑战 & 通用节点统计

- 无尽可达节点总数：**179** -> {'adapted': 103, 'pending-calibration': 9, 'reused': 42, 'unsupported': 8, 'verified-live': 6, 'verified-offline': 11}
- `General_action/` 节点总数：**113** -> {'adapted': 13, 'pending-calibration': 24, 'reused': 73, 'unsupported': 1, 'verified-offline': 2}

## 三、各任务覆盖明细

| 任务 | 可达节点 | reused | adapted | verified-offline | verified-live | pending-calibration | unsupported |
|---|---:|---:|---:|---:|---:|---:|---:|
| dbug（不要开启） | 1 | 0 | 0 | 0 | 0 | 1 | 0 |
| 免广告卡 | 98 | 30 | 60 | 1 | 0 | 0 | 7 |
| 关闭游戏 | 18 | 3 | 0 | 0 | 0 | 0 | 15 |
| 创意庭院 | 149 | 38 | 43 | 1 | 0 | 59 | 8 |
| 刷胜场/金币(beta) | 130 | 32 | 57 | 1 | 0 | 33 | 7 |
| 双人对决 | 85 | 47 | 0 | 0 | 0 | 38 | 0 |
| 好友点赞 | 59 | 14 | 37 | 1 | 0 | 0 | 7 |
| 小工具 | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| 幸运宝藏(beta) | 67 | 16 | 42 | 1 | 0 | 1 | 7 |
| 开始登录 | 82 | 21 | 35 | 1 | 0 | 1 | 24 |
| 旅行原木(beta) | 62 | 17 | 37 | 1 | 0 | 0 | 7 |
| 无尽挑战(beta) | 125 | 36 | 72 | 4 | 3 | 2 | 8 |
| 无尽挑战(beta)[Agent动态] | 54 | 6 | 31 | 7 | 3 | 7 | 0 |
| 日志清理 | 1 | 0 | 0 | 0 | 0 | 0 | 1 |
| 时空秘境(beta) | 214 | 51 | 102 | 4 | 3 | 47 | 7 |
| 植物探险(beta) | 179 | 37 | 134 | 1 | 0 | 0 | 7 |
| 活动合集 | 74 | 20 | 45 | 1 | 0 | 1 | 7 |
| 潘妮秘宝(beta) | 73 | 14 | 51 | 1 | 0 | 0 | 7 |
| 碎片挑战(beta) | 350 | 98 | 240 | 1 | 0 | 3 | 8 |
| 签到 | 57 | 15 | 34 | 1 | 0 | 0 | 7 |

## 四、无尽可达但待实机校准节点清单（共 9 个）

| 节点名 | 来源文件 | 几何字段 | 说明 |
|---|---|---|---|
| `无尽挑战_完成` | `assets/resource/pipeline/Endless_ref/03_Endless_fight/0300Endless_fight.json` | `roi` | 含 Android 固定几何字段 ['roi']，尚缺真实 iOS 截图校准 |
| `无尽补给_使用金币查看` | `assets/resource/pipeline/Endless_ref/04_Endless_Supply.json` | `roi` | 含 Android 固定几何字段 ['roi']，尚缺真实 iOS 截图校准 |
| `无尽选卡_80个植物_一键选择` | `assets/resource/pipeline/Endless_ref/06_Endless_80plant_choose/0601_80plant_choose_2.json` | `roi` | 含 Android 固定几何字段 ['roi']，尚缺真实 iOS 截图校准 |
| `无尽选卡_80个植物_确定` | `assets/resource/pipeline/Endless_ref/06_Endless_80plant_choose/0601_80plant_choose_3.json` | `roi` | 含 Android 固定几何字段 ['roi']，尚缺真实 iOS 截图校准 |
| `清空植物_80个植物已空` | `assets/resource/pipeline/Endless_ref/06_Endless_80plant_choose/0601_80plant_choose_1.json` | `roi` | 含 Android 固定几何字段 ['roi']，尚缺真实 iOS 截图校准 |
| `清空植物_一键选取` | `assets/resource/pipeline/Endless_ref/06_Endless_80plant_choose/0601_80plant_choose_1.json` | `roi` | 含 Android 固定几何字段 ['roi']，尚缺真实 iOS 截图校准 |
| `清空植物_滑动` | `assets/resource/pipeline/Endless_ref/06_Endless_80plant_choose/0601_80plant_choose_1.json` | `begin,end` | 含 Android 固定几何字段 ['begin', 'end']，尚缺真实 iOS 截图校准 |
| `清空植物_点击全部植物` | `assets/resource/pipeline/Endless_ref/06_Endless_80plant_choose/0601_80plant_choose_1.json` | `roi` | 含 Android 固定几何字段 ['roi']，尚缺真实 iOS 截图校准 |
| `清空植物_点击白色植物` | `assets/resource/pipeline/Endless_ref/06_Endless_80plant_choose/0601_80plant_choose_1.json` | `roi` | 含 Android 固定几何字段 ['roi']，尚缺真实 iOS 截图校准 |
