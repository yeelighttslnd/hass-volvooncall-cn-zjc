# Volvo On Call CN — ZJC 维护版

[![CI 校验](https://github.com/yeelighttslnd/hass-volvooncall-cn-zjc/actions/workflows/verify.yml/badge.svg)](https://github.com/yeelighttslnd/hass-volvooncall-cn-zjc/actions/workflows/verify.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![版本](https://img.shields.io/badge/version-2.5.5--zjc-green.svg)](CHANGELOG.md)

张家小院（ZJC = 张建仓）自维护的 Home Assistant **中国区沃尔沃**集成 fork。上游停更后接棒做定点修复，家里/店/朋友三套 HA 真机长期运行验证。

## 这是什么

- **上游**：[idreamshen/hass-volvooncall-cn](https://github.com/idreamshen/hass-volvooncall-cn) v2.5.0，MIT 许可证，2026-01-31 后停更。
- **本 fork**：当前 `2.5.9-zjc`（显示名 `Volvo On Call CN (ZJC 维护版)`），把现网已跑、真机验证过的 bug 修复固化进发行版，避免 HA/HACS 升级冲掉补丁。
- **许可证**：MIT（见 `LICENSE`）。保留原作者 ChenHsingYu 版权声明与原 `codeowners`（`@idreamshen`、`@chliny`），追加维护者 `@yeelighttslnd`。

## 为什么用这个维护版（比上游多修了什么）

上游 10 个月无提交，我们踩到的真实 bug 上游未修，第三方活跃 fork（Annincikee v3.2.2）也仍未修且引入会改变状态刷新延迟的大重构。本 fork 只做**定点修复**，不追大重构：

| 版本 | 修复 | 解决的问题 |
|---|---|---|
| 2.5.1-zjc | `lockType=LockType.LOCK` | **远程锁车必返 500**（部分中国区车机不支持 `LOCK_REDUCED_GUARD`），实测修复后 2.6~4.6s 成功 |
| 2.5.1-zjc | 远程启动时间戳取值修正 | 引擎远程启动开始/结束时间显示错误 |
| 2.5.1-zjc | `_grpc_first()` 等首包 | 集成加载瞬间 `not_loaded` / 空 stream |
| 2.5.2-zjc | `slugify(vin)` 生成 entity_id | 大写 VIN 拼进 entity_id 被 HA 警告 **2027.2 起拒绝**；entity_id 值不变、不断引用 |
| 2.5.3-zjc | `device_info` 返回 `None` | 车实体挂到 HA 设备后，设备详情页暴露解锁/开关入口；不挂设备则 HA 面板看不到也点不到车（只有微信/网关能控） |
| 2.5.4-zjc | 显示名改 ZJC 维护版 | 命名口径（张建仓），无功能变化 |
| 2.5.5-zjc | 根据 T8 车型新增 7 个电池只读实体（`_bat`） | 电量 / 续航 / 充满剩余时间 / 充电功率 / 平均能耗 / 插枪状态 / 充电状态；仅读取、零控制入口 |
| 2.5.6-zjc | 电池实体加数据新鲜度属性 | `data_updated_at` / `data_source_ok`：只在真实拉取成功时刷新，缓存回退不刷新，下游可识别陈旧数据；纯只读诊断 |
| 2.5.7-zjc | 修正充电状态中文映射 | `chargingStatus` 2=未充电(非已充满)、3=已充满；补全 0~7 共 8 态，杜绝电量 15% 却报"已充满" |
| 2.5.8-zjc | 插枪状态补数据新鲜度 | `charger_connected_bat` 补 `data_updated_at`/`data_source_ok`，与 6 个电池 sensor 对齐；仅对插枪实体返回，其他 binary_sensor 不受影响 |
| 2.5.9-zjc | 暴露车机 ERS 拒绝原因 | 引擎开关新增 `engine_error` / `engine_error_reason`（16 种拒绝码中文映射，含连续 2 次上限、未锁车、插枪、油量低等）；纯只读诊断，零控制入口变化 |

> ⚠️ **v2.5.3 起车实体不再挂到 HA 设备**：如果你的用法依赖 HA 设备卡片/设备页去控车，这个版本不再提供该入口（这是有意的安全设计）。通过 **entity_id / service 调用**（含微信网关、自动化、脚本）完全不受影响。

完整细节见 [CHANGELOG.md](CHANGELOG.md)。

## 安装

### HACS（推荐，方便后续更新）

1. HACS → 集成 → 右上角三点 → **自定义存储库**
2. 填 `https://github.com/yeelighttslnd/hass-volvooncall-cn-zjc` → 类别选「**集成**」
3. 下载「**Volvo On Call CN (ZJC 维护版)**」→ 重启 HA
4. 设置 → 设备与服务 → 添加集成 → 搜索「Volvo On Call CN」→ 填手机号 + 沃尔沃 App 密码

> 若此前用 HACS 装过上游版（`idreamshen/hass-volvooncall-cn`），请先删旧集成再加入本自定义仓库，避免两套共存冲突。

### 手动安装

把 `custom_components/volvooncall_cn/` 整个目录放到 HA 的 `custom_components/` 下，重启 HA。

## 升级 / 回退

- **HACS**：直接在 HACS 点更新。
- **手动**：替换 `custom_components/volvooncall_cn/` 目录。
- 任何升级前先备份现有目录；回退 = 还原备份 + 重启 HA。
- ⚠️ 备份目录**不要放在 `custom_components/` 里面**（例如 `yeelight_pro.bak-xxx` 会被 HA 当集成扫描报 `No module named ...bak-xxx`）。请放到 `custom_components/` 之外，如 `config/_integration_backups/`。

## 有问题怎么反馈（重要）

这是本 fork 唯一的官方反馈入口，** maintainer 会在这里集中处理和回复**：

- 🐛 **Bug / 异常 / 部署问题**：[GitHub Issues → 新建 Issue](https://github.com/yeelighttslnd/hass-volvooncall-cn-zjc/issues/new/choose)，选「问题反馈（Bug Report）」模板，**按模板填全**（HA 版本、集成版本、md5、脱敏日志片段）。
- 💬 **使用问题 / 经验交流 / 问是否支持某车型**：先用 [Issues](https://github.com/yeelighttslnd/hass-volvooncall-cn-zjc/issues) 搜索有没有同类问题，没有就开一个 Issue。
- 🔔 **想第一时间知道新版本**：给仓库点 **Star** + **Watch（Releases only）**，每次发 Release 会收到通知。

**报问题前请先脱敏**：手机号、VIN、车辆真实坐标、账号密码不要贴出来。

> 说明：这是个人业余维护的 fork，不是官方支持渠道。我会尽力回复，但优先级是"家里/店/朋友三套生产先稳定"，请理解。紧急 bug（如锁车失败）建议直接开 Issue 并在标题标注 `[紧急]`。

## 验证状态

- 每次推送由 GitHub Actions（`verify.yml`）跑离线静态检查（compileall + manifest 校验 + 补丁断言），徽章见顶部；本地校验脚本 `deploy/verify.py`。
- 家里 HAOS 现网跑 2.5.4-zjc：锁车实测 2.6~4.6s（HTTP 200）、车况/车窗/引擎/位置正常、Repairs=0、大写 VIN 警告=0。
- 三套生产 HA 为手工脚本部署（`deploy/deploy_haos.sh`），HACS 为对外提供的可选路径。

## 注意事项

- 本 fork 只维护现网用到的核心能力（车况/锁车/车窗/引擎/位置）；不追第三方 fork 的大重构。
- 车控权限口径（owner 授权、fail-closed）在网关层，不在本集成层；HA 端默认不显车、不控车（见 2.5.3）。
- 仓库 slug 仍是 `zjc`（建仓时定的，不改以免断链接），显示名与文档已统一为 ZJC。
