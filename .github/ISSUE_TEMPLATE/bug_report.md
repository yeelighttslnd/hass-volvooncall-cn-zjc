---
name: 问题反馈（Bug Report）
about: 反馈本 fork 的缺陷、锁车/车况异常或部署问题
title: "[BUG] "
labels: bug
assignees: ''
---

> 请尽量填全，缺项可能影响排查。手机号、VIN、真实坐标请自行脱敏。

### 环境信息（必填）
- HA 版本（设置 → 关于）：
- 本集成 manifest 版本（如 `2.5.4-zjc`，在 `custom_components/volvooncall_cn/manifest.json` 里看）：
- 集成目录 md5（在 HA 上执行 `md5sum custom_components/volvooncall_cn/volvooncall_cn.py`）：
- 部署方式：手工脚本 / HACS / 其他：
- 车辆品牌型号 / 年款：

### 问题描述
（一句话说清现象，例如：远程锁车返回 500、车况不刷新等）

### 复现步骤
1.
2.
3.

### 相关日志片段（必填）
请贴 `home-assistant.log` 中含 `volvooncall_cn` / `volvooncall` 的片段，脱敏后粘贴到下方：

```text
（在此粘贴日志）
```

### 期望行为

### 实际行为

### 其他补充
（是否刚升级过 HA / 集成、是否切过 fork、是否多车并发等）
