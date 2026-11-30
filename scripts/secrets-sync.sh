#!/usr/bin/env bash
# ============================================================
# Dev Factory — Sincronização e Descriptografia de Segredos
# ============================================================
set -Eeuo pipefail

CONFIG_DIR="/etc/dev-factory"
RUN_DIR="/run/dev-factory"
CACHE_AGE="$CONFIG_DIR/secrets.cache.age"
AGE_KEY="$CONFIG_DIR/age.key"
ENV_OUT="$RUN_DIR/factory.env"

mkdir -p "$RUN_DIR"
chmod 0700 "$RUN_DIR"

if command -v bw >/dev/null 2>&1 && bw status | grep -q "unlocked"; then
    echo "Vaultwarden desbloqueado. Sincronizando segredos..."
    python3 "$(dirname "$0")/secrets-bootstrap.py" --output "$ENV_OUT"
elif [[ -f "$CACHE_AGE" ]] && [[ -f "$AGE_KEY" ]] && command -v age >/dev/null 2>&1; then
    echo "Vaultwarden indisponível ou bloqueado. Descriptografando cache local via age..."
    age --decrypt -i "$AGE_KEY" "$CACHE_AGE" > "$ENV_OUT"
    chmod 0600 "$ENV_OUT"
else
    echo "Aviso: Vaultwarden bloqueado e cache age ausente. Executando bootstrap local..."
    python3 "$(dirname "$0")/secrets-bootstrap.py" --output "$ENV_OUT"
fi

chmod 0600 "$ENV_OUT"
echo "Segredos carregados em $ENV_OUT com sucesso."
