# Changelog — Volvo On Call CN（ZJC 维护版）

本 fork 基于 `idreamshen/hass-volvooncall-cn` v2.5.0（MIT，Copyright © 2023 ChenHsingYu），
在原作者工作之上做定点修复。保留原 LICENSE 与原作者署名，遵守 MIT 许可证。

独立维护原因：上游自 2026-01-31 起无代码提交（10 个月停更），我们现网两车
（小老头 / 小白 / 朋友小沃宝）依赖的几个真实 bug 上游未修，故自行接棒。

---

## 2.5.9-zjc（2026-12-23）

- **暴露车机远程启动拒绝原因（`engineError`）**：`proto/engineremotestart.proto` 的 `EngineErrorType` 定义了 16 种车端拒绝码（含 `ExceededMaxAttempt=1` 连续 2 次上限、`ChargerPlugged=12`、`LowFuel=9` 等），但旧版 `_parse_engine_status` 只解析 `engineRunningStatus` 与起止时间戳，把 `engineError` 直接丢弃，导致车端静默拒绝时 HA 和日志里完全看不到原因。
  - `_parse_engine_status` 新增解析 `engineError`，并附中文原因映射 `ENGINE_ERROR_TEXT`（0~16 共 17 态）。
  - `switch.*_engine_remote_control` 的 `extra_state_attributes` 新增 `engine_error`（整数拒绝码）与 `engine_error_reason`（中文原因），与原有 `remote_start_at`/`remote_end_at` 并存，不改任何现有实体 ID 与属性语义。
  - 纯只读诊断，**零控制入口变化**，车实体仍全部 `hidden_by=user` + `device_info=None`。
  - 消费端可用它把"车端没执行"细化为具体原因（如"已连续远程启动 2 次，需进车正常发动一次复位"）。
- `verify.py` 新增 2 项防回退断言并更新 md5 基线。

## 2.5.8-zjc（2026-12-02）

- **插枪状态补数据新鲜度属性**：`charger_connected`（`charger_connected_bat`）此前是唯一没有 `data_updated_at`/`data_source_ok` 的电池实体，下游无法判断插枪状态是否为缓存旧值。本次与 6 个 battery sensor 对齐，同样从 `_cache_timestamp["battery"]` 取时间戳（只在真实拉取成功时刷新，缓存回退不刷新），仅对插枪实体返回，车门/窗/警告等其他 binary_sensor 不受影响。
- `is_on` 加边界保护：coordinator 数据为空或索引越界时返回 `None`（unknown），不再抛 IndexError。
- `verify.py` 新增防回退断言，锁定插枪新鲜度补丁。

## 2.5.7-zjc（2026-12-02）

- **修正 `chargingStatus` 中文映射错误**：旧版把 `2` 写成"已充满"，真机上出现"电量 15% 却报已充满"的错误播报。
  - 正确映射来自社区 fork `Annincikee/hass-volvooncall-cn` 的 `BATTERY_CHARGING_STATUS`，12-01 已用小老头真机 + App 截图实测吻合：`0=未知 1=充电中 2=未充电(idle) 3=已充满(completed) 4=充电故障 5=预约充电 6=智能充电 7=放电中`。
  - 本次补全为完整 8 态，杜绝"未充电被误报为已充满"。
  - `verify.py` 新增防回退断言，防止 `2=已充满` 再被写回。
- 无控制入口变化，车实体仍全部 `hidden_by=user` + `device_info=None`。

## 2.5.6-zjc（2026-12-02）

- **电池实体新增数据新鲜度诊断属性**：`data_updated_at` / `data_source_ok`。
  - 背景：电池拉取失败时会回退最多 1 小时前的缓存值，实体看似正常更新、实际是旧值；本次把"最后一次真正从车端读到的时刻"暴露出来，供下游识别陈旧数据，避免把缓存旧值当实时播报。
  - `data_updated_at` 取自 `_cache_timestamp["battery"]`，只在真实拉取成功时经 `_save_to_cache` 刷新；缓存回退 `_restore_from_cache` 不刷新它——时间戳变旧即代表数据来自缓存。
  - 仅电池类实体（含 `charging_status`）返回这两个属性；油量/里程/连接状态等非电池实体不受影响。纯只读诊断，零控制入口。
  - 消费端示例：微信车况在年龄超过 3 分钟时附「（数据更新于 HH:MM，可能非实时）」。
- 无新增控制入口，车实体仍全部 `hidden_by=user` + `device_info=None`，车只在微信控。

## 2.5.5-zjc（2026-12-02）

- **根据 T8 车型新增 7 个电池只读实体**（全只读、零控制入口）：电量 / 续航 / 充满剩余时间 / 充电功率 / 平均能耗 / 插枪状态 / 充电状态，后缀 `_bat`。
  - 依据：T8 为插电混动、带高压动力电池（官方手册确认插枪即充为车端行为），数据来自 `BatteryService.GetLatestBattery` 并在 XC90 T8 真机实测读到；燃油 T 系列与 48V 轻混 B 系列无此外接充电电池，不产生这些实体。
- 数据来源 `BatteryService.GetLatestBattery`；仅读取，不下发任何充电/车控指令。「立即充电」不在本集成范围：官方手册确认插枪锁车后车端即自动充电（即插即充为车端默认行为），无需 App 按钮、无需手机蓝牙在场、无需 HA 自动化；本集成不提供也无需提供远程启动充电命令。
- 车实体仍全部 `hidden_by=user` + `device_info=None`（HA 不显不控，车只在微信控）；新增电池实体遵循同一红线。
- 标识符统一：仓库 slug、版本号、文档署名全部 `zjc`（张建仓），不再出现旧标识。

## 2.5.4-zjc（2026-11-29）

- 显示名统一为 `(ZJC 维护版)`（ZJC = 张建仓，主人名字缩写）。
- 无功能变化，与 2.5.3 完全一致。本地 19/19、CI 19/19 全绿。

## 2.5.3-zjc（2026-11-29）

- **车实体不挂 HA 设备**：`VolvoEntity.device_info` 返回 `None`。HA 设备详情页会列出该设备下所有实体（含隐藏的）并暴露解锁/开关入口，仅靠 `hidden_by` 挡不住；不挂设备后设备页无车卡、无车控入口（防家里控制面板误操作）。
- **微信/网关控车不受影响**：走 `entity_id + /api/services` 直控，与设备归属无关。
- 显示名统一为 ZJC 维护版（张建仓缩写）。
- `deploy_haos.sh` 备份目录移到 `custom_components/` 之外（`_integration_backups/`），避免 HA 把备份当集成扫描报 setup failed。
- `verify.py` 新增 2 项"不挂设备"断言，防回退。

## 2.5.2-zjc（2026-11-29）

- **entity_id 小写化**：`VolvoEntity.__init__` 用 `slugify(vin)` 生成 entity_id（原为裸大写 VIN 直拼）。HA `helpers.frame` 明确警告大写 entity_id 在 2027.2 起拒绝；当前靠 HA 自动转小写维持，本版彻底根治。
- 实测 `slugify(VIN)` 与 registry 中现有小写 entity_id 完全一致（如 `YV1LFH5F5R1180083` → `yv1lfh5f5r1180083`），**entity_id 值不变、不破坏任何自动化/脚本/微信引用**。
- `verify.py` 新增 3 项小写补丁断言；本地 17/17、CI 17/17 全绿。

## 2.5.1-zjc（2026-11-28）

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
