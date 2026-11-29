# Changelog — Volvo On Call CN（ZJC 维护版）

本 fork 基于 `idreamshen/hass-volvooncall-cn` v2.5.0（MIT，Copyright © 2023 ChenHsingYu），
在原作者工作之上做定点修复。保留原 LICENSE 与原作者署名，遵守 MIT 许可证。

独立维护原因：上游自 2026-01-31 起无代码提交（10 个月停更），我们现网两车
（小老头 / 小白 / 朋友小沃宝）依赖的几个真实 bug 上游未修，故自行接棒。

---

## 2.5.4-zjx（2026-11-29）

- 显示名 `Volvo On Call CN (ZJXY 维护版)` → `(ZJC 维护版)`（ZJC = 张建仓，主人名字缩写）。
- 无功能变化，与 2.5.3 完全一致。本地 19/19、CI 19/19 全绿。

## 2.5.3-zjx（2026-11-29）

- **车实体不挂 HA 设备**：`VolvoEntity.device_info` 返回 `None`。HA 设备详情页会列出该设备下所有实体（含隐藏的）并暴露解锁/开关入口，仅靠 `hidden_by` 挡不住；不挂设备后设备页无车卡、无车控入口（防家里控制面板误操作）。
- **微信/网关控车不受影响**：走 `entity_id + /api/services` 直控，与设备归属无关。
- 显示名 ZJX → ZJXY（张家小院拼音首字母）。
- `deploy_haos.sh` 备份目录移到 `custom_components/` 之外（`_integration_backups/`），避免 HA 把备份当集成扫描报 setup failed。
- `verify.py` 新增 2 项"不挂设备"断言，防回退。

## 2.5.2-zjx（2026-11-29）

- **entity_id 小写化**：`VolvoEntity.__init__` 用 `slugify(vin)` 生成 entity_id（原为裸大写 VIN 直拼）。HA `helpers.frame` 明确警告大写 entity_id 在 2027.2 起拒绝；当前靠 HA 自动转小写维持，本版彻底根治。
- 实测 `slugify(VIN)` 与 registry 中现有小写 entity_id 完全一致（如 `YV1LFH5F5R1180083` → `yv1lfh5f5r1180083`），**entity_id 值不变、不破坏任何自动化/脚本/微信引用**。
- `verify.py` 新增 3 项小写补丁断言；本地 17/17、CI 17/17 全绿。

## 2.5.1-zjx（2026-11-28）

首个自维护版本，把张家小院现网已在跑、并经真机验证的 3 类补丁固化进发行版，
以后 HA/HACS 升级不再冲掉补丁。基线 md5 `b26ce635cd58cb6f2f8ca1cd342e77a1`。

### 修复
- **远程锁车 500（关键）**：`volvooncall_cn.py:235` 的 `LockReq` 由
  `lockType=LockType.LOCK_REDUCED_GUARD` 改为 `LockType.LOCK`。
  原参数导致部分中国区车机（朋友 XC60 `lyvuel1d8pb280771`）返回
  `Car does not support remote lock type: LOCK_REDUCED_GUARD` → 锁车必失败。
  真机实测：修复前 `lock.lock` 必返 500，修复后实测 2.6~4.6s，典型 4.6s（HTTP 200）。
  上游 v2.5.0 与第三方活跃 fork v3.2.2 **均未修此项**。
- **远程启动时间属性异常**：`volvooncall_cn.py:670` 的
  `engine_remote_start_time/end_time` 由 `engine_status.engineStartTimestamp /
  engineStopTimestamp` 改为 `engineStartTime.seconds / engineEndTime.seconds`，
  修复远程启动开始/结束时间显示错误。
- **启动时 gRPC 空 stream / 线程问题**：`_grpc_first()`（约 :50）等待首个有效响应，
  规避集成刚加载时短暂 `not_loaded` / 空 stream 报错。

### 保留
- 全部上游功能、实体命名规律（`{vin}_{entity}`）、config flow、翻译文件不变。
- entity_id 命名未改：3 台车的 VIN 均为小写字母数字，slugify 前后一致，
  与第三方 v3.2.2 引入的 `slugify(vin)` 命名兼容。

### 未采纳（明确）
- 第三方 fork `Annincikee/hass-volvooncall-cn` v3.2.2 的大重构（动态轮询默认开启、
  多车并发、frontend 卡片等）：改动量大（核心代码 2~3 倍）、默认行为变化会影响
  关窗三层自动化与车况回执实时性，且仍带锁车 bug。列为 beta 观察，不进主线。

### MIT 合规
保留原 `LICENSE`（Copyright © 2023 ChenHsingYu）与 `codeowners` 中的
`@idreamshen`、`@chliny`；追加本 fork 维护者 `@yeelighttslnd`。
