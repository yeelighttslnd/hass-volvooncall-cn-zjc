# Volvo On Call CN — ZJX 维护版

张家小院自维护的 Home Assistant 中国区沃尔沃集成 fork。

## 这是什么

- **上游**：[idreamshen/hass-volvooncall-cn](https://github.com/idreamshen/hass-volvooncall-cn) v2.5.0，MIT 许可证，2026-01-31 后停更。
- **本 fork**：`2.5.1-zjx`，把张家小院现网已跑、真机验证过的 3 类 bug 修复固化进发行版，避免 HACS/HA 升级冲掉补丁。
- **许可证**：MIT（见 `LICENSE`）。保留原作者 ChenHsingYu 版权声明与原 `codeowners`（`@idreamshen`、`@chliny`），追加维护者 `@yeelighttslnd`。

## 为什么自己维护

上游 10 个月无代码提交。我们踩到的真实 bug（远程锁车必返 500）上游未修，第三方活跃 fork（Annincikee v3.2.2）也仍未修且引入会改变状态刷新延迟的大重构。为让家里/店/朋友三套 HA 长期稳定、升级不回退，决定接棒做定点维护。

## 修复清单

见 [CHANGELOG.md](CHANGELOG.md)。核心：`lockType=LockType.LOCK`（锁车根治）、远程启动时间戳、gRPC 首包。

## 安装

### HACS（推荐）
1. HACS → 集成 → 右上角三点 → 自定义存储库
2. 填 `https://github.com/yeelighttslnd/hass-volvooncall-cn-zjx` → 类别选「集成」
3. 下载「Volvo On Call CN (ZJX 维护版)」→ 重启 HA
4. 设置 → 设备与服务 → 添加集成 → 搜索「Volvo On Call CN」→ 填手机号 + 沃尔沃 App 密码

### 手动安装
把 `custom_components/volvooncall_cn/` 整个目录放到 HA 的 `custom_components/` 下，重启 HA。

## 升级/回退

通过 HACS 更新，或手动替换 `custom_components/volvooncall_cn/` 目录。任何升级前先备份现有目录，回退直接还原备份 + 重启。

## 验证状态（2026-11-28）

- 基线 md5 `b26ce635cd58cb6f2f8ca1cd342e77a1`，真机 `lock.lock` HTTP 200 / 4.6s。
- 家里 HA 2026.11.3 现网在用；朋友 HA（.125 / XC60）已同步锁车补丁。
- 离线静态检查（compileall + manifest 校验）见 `deploy/verify.py`。

## 注意事项

- 本 fork 只维护现网用到的核心能力（车况/锁车/车窗/引擎/位置）；不追第三方 fork 的大重构。
- 车控权限口径（owner 授权、fail-closed）在网关层，不在本集成层。
