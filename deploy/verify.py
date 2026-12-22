#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""离线静态校验：确认待发布目录的补丁齐全、manifest 合规、可编译。
运行：python3 verify.py <目录>
支持两种布局（自动探测）：
  A) 集成目录本身：  .../volvooncall_cn/{manifest.json,volvooncall_cn.py,...}，LICENSE 在其上一级
  B) HACS 发布根目录：.../repo/{custom_components/volvooncall_cn/,LICENSE,hacs.json,...}
不连任何 HA、不下发任何车控/灯控指令。
"""
import sys, os, json, hashlib, py_compile, glob

PUBLIC_MAINTAINER = "@yeelighttslnd"  # 仅接受公开发布账号；内部占位 @zjc-maintainer 不再接受

def locate(arg):
    """返回 (component_dir, license_path)。"""
    d = os.path.abspath(arg)
    # 布局 B：传入的是发布根，集成在 custom_components/volvooncall_cn 下
    nested = os.path.join(d, "custom_components", "volvooncall_cn")
    if os.path.isfile(os.path.join(nested, "manifest.json")):
        return nested, os.path.join(d, "LICENSE")
    # 布局 A：传入的就是集成目录，LICENSE 在上一级
    return d, os.path.join(os.path.dirname(d), "LICENSE")

def main():
    if len(sys.argv) < 2:
        print("用法: python3 verify.py <集成目录或发布根目录>"); return 2
    d, license_path = locate(sys.argv[1])
    fails, passes = [], []
    def check(cond, msg):
        (passes if cond else fails).append(msg)

    # 1. 关键文件
    for f in ["manifest.json", "volvooncall_cn.py", "__init__.py", "lock.py"]:
        check(os.path.isfile(os.path.join(d, f)), f"文件存在: {f}")
    check(os.path.isfile(license_path), "文件存在: LICENSE (MIT 合规)")

    # 2. manifest
    mf = os.path.join(d, "manifest.json")
    if os.path.isfile(mf):
        m = json.load(open(mf, encoding="utf-8"))
        check(m.get("domain") == "volvooncall_cn", "manifest domain 正确")
        check(m.get("version") == "2.5.9-zjc", f"版本号 = 2.5.9-zjc (实际 {m.get('version')})")
        co = m.get("codeowners", [])
        check("@idreamshen" in co and "@chliny" in co, "保留原作者署名 (MIT 合规)")
        check(PUBLIC_MAINTAINER in co, f"含维护者标记 ({PUBLIC_MAINTAINER})")

    # 3. 锁车补丁（核心）
    voc = os.path.join(d, "volvooncall_cn.py")
    src = open(voc, encoding="utf-8").read() if os.path.isfile(voc) else ""
    check("lockType=LockType.LOCK)" in src and "LOCK_REDUCED_GUARD" not in src,
          "锁车补丁: door_lock 用 LockType.LOCK 且全文无 LOCK_REDUCED_GUARD")
    check("engineStartTime.seconds" in src and "engineEndTime.seconds" in src,
          "远程启动时间戳补丁在位")
    check("async def _grpc_first" in src, "gRPC 首包函数在位")
    md5 = hashlib.md5(src.encode()).hexdigest() if src else "-"
    check(md5 == "7ff46e31aaefacd47275079f8e266e9e", f"volvooncall_cn.py md5 = 7ff46e31 (实际 {md5})")

    # 3b. entity_id 小写补丁（2026-11-29，2027.2 起拒绝大写 VIN）
    init_src = open(os.path.join(d, "__init__.py"), encoding="utf-8").read() \
        if os.path.isfile(os.path.join(d, "__init__.py")) else ""
    check("from homeassistant.util import slugify" in init_src,
          "entity_id 小写补丁: 已 import slugify")
    check("slugify(self.coordinator.data[self.idx].vin)" in init_src,
          "entity_id 小写补丁: VIN 经 slugify 生成 (2027.2 兼容)")
    check("f\"{platform}.{self.coordinator.data[self.idx].vin}_" not in init_src,
          "entity_id 小写补丁: 无残留裸大写 VIN 拼接")

    # 3c. 不挂设备补丁（2026-11-29，设备详情页会暴露隐藏实体的操作入口）
    check("def device_info(self) -> DeviceInfo | None:" in init_src and "return None" in init_src,
          "不挂设备补丁: device_info 返回 None（设备页无车控入口）")
    check("identifiers={(DOMAIN, self.coordinator.data[self.idx].vin)}" not in init_src,
          "不挂设备补丁: 无残留设备 identifiers 注册")

    # 3d. 电池只读补丁（2026-12-02 v2.5.5-zjc）
    check("from .proto.battery_pb2_grpc import BatteryServiceStub" in src,
          "电池补丁: 已 import BatteryServiceStub")
    check("async def _parse_battery" in src and "self._parse_battery]" in src,
          "电池补丁: _parse_battery 已加入 update TaskGroup")
    check(os.path.isfile(os.path.join(d, "proto", "battery_pb2.py")),
          "电池补丁: proto/battery_pb2.py 存在")
    check('"charger_connected": {' in init_src,
          "电池补丁: metaMap 含 charger_connected")

    # 3e. 数据新鲜度属性（2026-12-02 v2.5.6-zjc）
    sensor_src = open(os.path.join(d, "sensor.py"), encoding="utf-8").read() \
        if os.path.isfile(os.path.join(d, "sensor.py")) else ""
    check("def extra_state_attributes" in sensor_src and 'data_updated_at' in sensor_src,
          "新鲜度补丁: sensor.py 暴露 data_updated_at")
    check('_cache_timestamp' in sensor_src and 'BATTERY_SENSORS' in sensor_src,
          "新鲜度补丁: 时间戳取自 _cache_timestamp 且限定电池实体")
    check("2: \"未充电\"" in sensor_src and "3: \"已充满\"" in sensor_src,
          "充电状态补丁: chargingStatus 2=未充电/3=已充满（非 2=已充满）")

    # 3f. 插枪状态新鲜度属性（2026-12-02 v2.5.8-zjc）
    binary_src = open(os.path.join(d, "binary_sensor.py"), encoding="utf-8").read() \
        if os.path.isfile(os.path.join(d, "binary_sensor.py")) else ""
    check('self.metaMapKey != "charger_connected"' in binary_src
          and 'data_updated_at' in binary_src and '_cache_timestamp' in binary_src,
          "插枪新鲜度补丁: binary_sensor 仅对 charger_connected 返回新鲜度")

    # 3g. 车机 ERS 拒绝原因（2026-12-23 v2.5.9-zjc）
    switch_src = open(os.path.join(d, "switch.py"), encoding="utf-8").read() \
        if os.path.isfile(os.path.join(d, "switch.py")) else ""
    check("ENGINE_ERROR_TEXT" in src and 'getattr(engine_status, "engineError", 0)' in src
          and '"engine_error_reason": ENGINE_ERROR_TEXT.get' in src,
          "ERS拒绝码补丁: _parse_engine_status 解析 engineError 并生成中文原因")
    check('"engine_error": data.get("engine_error"' in switch_src
          and '"engine_error_reason": data.get("engine_error_reason"' in switch_src,
          "ERS拒绝码补丁: switch 暴露 engine_error / engine_error_reason（纯只读）")

    # 4. 语法编译
    errs = []
    for py in glob.glob(os.path.join(d, "**", "*.py"), recursive=True):
        try:
            py_compile.compile(py, doraise=True)
        except Exception as e:
            errs.append(f"{os.path.relpath(py, d)}: {e}")
    check(not errs, f"全部 .py 可编译 (错误 {len(errs)} 处)" + (": " + "; ".join(errs[:3]) if errs else ""))

    print(f"=== 校验结果: PASS {len(passes)} / FAIL {len(fails)} ===")
    for p in passes: print("  PASS", p)
    for f in fails: print("  FAIL", f)
    return 0 if not fails else 1

if __name__ == "__main__":
    sys.exit(main())
