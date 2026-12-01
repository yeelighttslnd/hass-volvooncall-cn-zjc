#!/bin/sh
# 部署 ZJC 维护版到家里 HAOS（有 SSH，端口 22222）。
# 默认 DRY-RUN 只打印不执行。真执行需显式 APPLY=1。
# 用法：
#   sh deploy_haos.sh                        # 预演
#   APPLY=1 sh deploy_haos.sh                # 真部署（自动备份+校验+重启）
#   APPLY=1 ROLLBACK=1 sh deploy_haos.sh     # 回退到最近备份
set -e
SSH_KEY=/Users/wam/.ssh/pve_ed25519
HAOS=root@192.168.20.10
PORT=22222
REMOTE_DIR=/mnt/data/supervisor/homeassistant/custom_components/volvooncall_cn
# 2026-11-29: 备份必须放 custom_components/ 之外，否则 HA 当集成扫描报 setup failed
BAK_DIR=/mnt/data/supervisor/homeassistant/_integration_backups
LOCAL_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
STAMP=$(date +%Y%m%d-%H%M%S)
SSH="ssh -o StrictHostKeyChecking=no -i $SSH_KEY -p $PORT $HAOS"
SCP="scp -o StrictHostKeyChecking=no -i $SSH_KEY -P $PORT"

echo "=== Volvo On Call CN ZJC 维护版 部署脚本 ==="
echo "目标: $HAOS:$REMOTE_DIR"
echo "本地: $LOCAL_ROOT/volvooncall_cn"
echo "模式: $([ "${APPLY:-0}" = 1 ] && echo APPLY || echo DRY-RUN) / $([ "${ROLLBACK:-0}" = 1 ] && echo ROLLBACK || echo DEPLOY)"

if [ "${ROLLBACK:-0}" = 1 ]; then
  echo "=== 回退（备份在 $BAK_DIR）==="
  $SSH "ls -1 ${BAK_DIR}/volvooncall_cn.bak-* 2>/dev/null | sort -r | head -5"
  if [ "${APPLY:-0}" = 1 ]; then
    BAK=$($SSH "ls -1 ${BAK_DIR}/volvooncall_cn.bak-* 2>/dev/null | sort -r | head -1")
    [ -z "$BAK" ] && { echo "无备份可回退"; exit 1; }
    echo "回退自: $BAK"
    $SSH "rm -rf $REMOTE_DIR && cp -a $BAK $REMOTE_DIR && echo 回退完成，将重启 HA"
    $SSH "ha core restart"
  else
    echo "（DRY-RUN，未回退）"
  fi
  exit 0
fi

echo "=== 将执行步骤 ==="
echo "1) 本地打包 + 校验 volvooncall_cn.py md5 应=b26ce635..."
echo "2) 远端备份 -> ${BAK_DIR}/volvooncall_cn.bak-${STAMP} (custom_components 之外)"
echo "3) scp 归档到 /tmp，远端解到临时目录并校验 md5"
echo "4) 原子替换 $REMOTE_DIR"
echo "5) ha core restart"

if [ "${APPLY:-0}" = 1 ]; then
  echo "--- 0 本地校验 ---"
  python3 "$LOCAL_ROOT/deploy/verify.py" "$LOCAL_ROOT/volvooncall_cn" || { echo "本地校验未通过，中止"; exit 1; }
  echo "--- 1 打包 ---"
  TAR=/tmp/voc_zjc_$STAMP.tar.gz
  tar -C "$LOCAL_ROOT" --exclude=__pycache__ -czf "$TAR" volvooncall_cn
  echo "  归档: $TAR ($(wc -c <"$TAR") 字节)"
  echo "--- 2 远端备份（custom_components 之外）---"
  $SSH "mkdir -p $BAK_DIR && cp -a $REMOTE_DIR ${BAK_DIR}/volvooncall_cn.bak-$STAMP && echo 备份完成"
  echo "--- 3 传归档+解包校验 ---"
  $SCP -q "$TAR" "$HAOS:/tmp/voc_zjc.tar.gz"
  $SSH "cd /mnt/data/supervisor/homeassistant/custom_components && rm -rf volvooncall_cn.new && mkdir volvooncall_cn.new && tar -C volvooncall_cn.new -xzf /tmp/voc_zjc.tar.gz --strip-components=1 && md5sum volvooncall_cn.new/volvooncall_cn.py"
  echo "--- 3b 远端 md5 断言 ---"
  $SSH "cd /mnt/data/supervisor/homeassistant/custom_components && [ \"\$(md5sum volvooncall_cn.new/volvooncall_cn.py | cut -d' ' -f1)\" = b26ce635cd58cb6f2f8ca1cd342e77a1 ] && echo 远端md5校验通过 || { echo 远端md5不符,中止; exit 1; }"
  echo "--- 4 原子替换 ---"
  $SSH "cd /mnt/data/supervisor/homeassistant/custom_components && rm -rf $REMOTE_DIR && mv volvooncall_cn.new volvooncall_cn && rm -f /tmp/voc_zjc.tar.gz && echo 替换完成"
  echo "--- 5 重启 ---"
  $SSH "ha core restart" || echo "重启命令随SSH会话断开返回非0(正常),继续等待HA恢复"
  echo "部署完成。等待约 30s 后验证 lock.lock 与车况实体，再考虑同步朋友盒子。"
  rm -f "$TAR"
else
  echo "（DRY-RUN 未执行任何写操作）"
fi
