from __future__ import annotations

import logging

from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.entity import EntityCategory
from homeassistant.const import Platform

from . import VolvoCoordinator, VolvoEntity, metaMap
from .volvooncall_cn import DOMAIN

_LOGGER = logging.getLogger(__name__)

# 2026-12-02 v2.5.5-zjc 电池只读传感器（全只读）
BATTERY_SENSORS = [
    "battery_level",
    "battery_estimated_range",
    "battery_charge_time_full",
    "charging_power",
    "battery_energy_consumption",
]
# 2026-12-02 更正：映射来自社区 fork Annincikee/hass-volvooncall-cn 的
# BATTERY_CHARGING_STATUS（12-01 已用小老头真机 + App 截图实测吻合）。
# 旧版错把 2 写成"已充满"，实际 2=idle 未充电、3 才是 completed 已充满；
# 曾导致电量 15% 却报"已充满"的错误播报。
CHARGING_STATUS_TEXT = {
    0: "未知",
    1: "充电中",
    2: "未充电",
    3: "已充满",
    4: "充电故障",
    5: "预约充电",
    6: "智能充电",
    7: "放电中",
}


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Configure sensors from a config entry created in the integrations UI."""
    coordinator: VolvoCoordinator = hass.data[DOMAIN][config_entry.entry_id]

    entities = []
    for idx, _ in enumerate(coordinator.data):
        entities.append(VolvoSensor(coordinator, idx, "distance_to_empty"))
        entities.append(VolvoSensor(coordinator, idx, "odo_meter"))
        entities.append(VolvoSensor(coordinator, idx, "fuel_amount"))
        entities.append(VolvoSensor(coordinator, idx, "fuel_average_consumption_liters_per_100_km"))
        entities.append(VolvoSensor(coordinator, idx, "service_warning_msg"))
        entities.append(VolvoConnectionStatusSensor(coordinator, idx, "connection_status"))
        # entities.append(VolvoSensor(coordinator, idx, "fuel_amount_level"))
        # 2026-12-02 v2.5.5-zjc 电池只读传感器
        for key in BATTERY_SENSORS:
            entities.append(VolvoSensor(coordinator, idx, key))
        entities.append(ChargingStatusSensor(coordinator, idx, "charging_status"))

    async_add_entities(entities)


class VolvoSensor(VolvoEntity, SensorEntity):
    """An entity using CoordinatorEntity.

    The CoordinatorEntity class provides:
      should_poll
      async_update
      async_added_to_hass
      available
    """

    def __init__(self, coordinator, idx, metaMapKey):
        """Pass coordinator to CoordinatorEntity."""
        super().__init__(coordinator, idx, metaMapKey, Platform.SENSOR)

    @property
    def extra_state_attributes(self):
        """电池数据新鲜度诊断（v2.5.6-zjc，2026-12-02）。

        仅对电池类实体返回。_cache_timestamp["battery"] 只在 _parse_battery
        真实拉取成功时经 _save_to_cache 更新；拉取失败走 _restore_from_cache
        回退时不会刷新它。因此它精确反映"这批电池数据最后一次真正从车端读到
        的时刻"，供下游识别陈旧数据，避免把缓存旧值当成实时值播报。
        油量/里程/连接状态等非电池实体返回空，不受影响。
        """
        if self.metaMapKey not in BATTERY_SENSORS and self.metaMapKey != "charging_status":
            return {}
        data = self.coordinator.data
        if not data or self.idx >= len(data):
            return {}
        vehicle = data[self.idx]
        attrs = {}
        cache_ts = (getattr(vehicle, "_cache_timestamp", None) or {}).get("battery")
        if cache_ts is not None:
            attrs["data_updated_at"] = cache_ts.isoformat()
        status = getattr(vehicle, "_data_source_status", None) or {}
        if "battery" in status:
            attrs["data_source_ok"] = bool(status["battery"])
        return attrs

    @callback
    def _handle_coordinator_update(self) -> None:
        """Handle updated data from the coordinator."""
        self._attr_native_value = self.coordinator.data[self.idx].get(self.metaMapKey)
        self._attr_native_unit_of_measurement = metaMap[self.metaMapKey]["unit"]
        # Set state_class if defined in metaMap
        if "state_class" in metaMap[self.metaMapKey]:
            self._attr_state_class = metaMap[self.metaMapKey]["state_class"]
        # Set entity_category if defined in metaMap
        if "entity_category" in metaMap[self.metaMapKey]:
            self._attr_entity_category = metaMap[self.metaMapKey]["entity_category"]
        self.async_write_ha_state()


class ChargingStatusSensor(VolvoSensor):
    """充电状态：数字枚举映射为可读中文（只读）。"""

    @callback
    def _handle_coordinator_update(self) -> None:
        raw = self.coordinator.data[self.idx].get(self.metaMapKey)
        self._attr_native_value = CHARGING_STATUS_TEXT.get(raw, f"未知({raw})")
        self._attr_native_unit_of_measurement = None
        self.async_write_ha_state()


class VolvoConnectionStatusSensor(VolvoEntity, SensorEntity):
    """Sensor for connection status with last update time as attribute."""

    def __init__(self, coordinator, idx, metaMapKey):
        """Pass coordinator to CoordinatorEntity."""
        super().__init__(coordinator, idx, metaMapKey, Platform.SENSOR)
        # Set entity_category to diagnostic
        self._attr_entity_category = EntityCategory.DIAGNOSTIC

    @callback
    def _handle_coordinator_update(self) -> None:
        """Handle updated data from the coordinator."""
        vehicle = self.coordinator.data[self.idx]
        self._attr_native_value = vehicle.connection_status
        # Add last_update_time as an attribute
        self._attr_extra_state_attributes = {
            "last_update_time": vehicle.last_update_time.isoformat() if vehicle.last_update_time else None,
            "consecutive_failures": vehicle._consecutive_failures,
            "cache_info": vehicle.get_cache_info(),
        }
        self.async_write_ha_state()
