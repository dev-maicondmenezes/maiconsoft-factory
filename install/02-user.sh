#!/usr/bin/env bash
# Usuário dev-factory, diretórios e variáveis de ambiente globais.
set -Eeuo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
. "$HERE/lib/common.sh"

info "Garantindo grupos sudo/docker..."
$SUDO groupadd -f sudo
$SUDO groupadd -f docker
id -u "$FACTORY_USER" >/dev/null 2>&1 || die "Usuário ${FACTORY_USER} não existe (install.sh deveria tê-lo criado)."
$SUDO usermod -aG sudo,docker "$FACTORY_USER"

# Se o usuário que executou o installer for diferente do dev-factory,
# dá a ele acesso ao docker também (para 'docker compose' funcionar na sessão).
CURRENT_USER="${SUDO_USER:-${USER:-}}"
if [ -n "${CURRENT_USER:-}" ] && [ "$CURRENT_USER" != "root" ] && [ "$CURRENT_USER" != "$FACTORY_USER" ]; then
  $SUDO usermod -aG docker "$CURRENT_USER" 2>/dev/null || true
fi

info "Criando estrutura de diretórios..."
$SUDO install -d -m 0755 -o "$FACTORY_USER" -g "$FACTORY_USER" "$FACTORY_HOME"
$SUDO install -d -m 0755 -o "$FACTORY_USER" -g "$FACTORY_USER" "$FACTORY_DIR"
$SUDO install -d -m 0755 -o "$FACTORY_USER" -g "$FACTORY_USER" "$PROJECTS_DIR"
$SUDO install -d -m 0755 -o "$FACTORY_USER" -g "$FACTORY_USER" "${FACTORY_DIR}/config"
$SUDO chown -R "${FACTORY_USER}:${FACTORY_USER}" "$FACTORY_HOME"
ok "Diretórios: ${FACTORY_DIR} e ${PROJECTS_DIR}."

info "Instalando PATH global (disponível para todos os usuários com sudo)..."
$SUDO tee /etc/profile.d/dev-factory.sh >/dev/null <<'EOF'
# Dev Factory — PATH system-wide
export PATH="/usr/local/go/bin:/usr/local/bin:/opt/dev-factory/bin:$HOME/go/bin:$HOME/.opencode/bin:$PATH"
export GOPATH="${GOPATH:-$HOME/go}"
export DEV_FACTORY="/home/dev-factory/factory"
export DEV_FACTORY_PROJECTS="/home/dev-factory/factory/projects"
EOF
$SUDO chmod 0644 /etc/profile.d/dev-factory.sh
ok "/etc/profile.d/dev-factory.sh instalado."

info "Criando atalhos de shell (dev-factory)..."
$SUDO tee -a "/home/${FACTORY_USER}/.bashrc" >/dev/null <<'EOF'

# >>> dev-factory >>>
export PATH="/usr/local/go/bin:/usr/local/bin:/opt/dev-factory/bin:$HOME/go/bin:$PATH"
alias projects='cd "$DEV_FACTORY_PROJECTS" 2>/dev/null || cd /home/dev-factory/factory/projects'
alias factory='cd /home/dev-factory/factory'
alias dc='docker compose'
alias dfup='cd /home/dev-factory/factory && docker compose --profile core up -d'
alias dfdown='cd /home/dev-factory/factory && docker compose down'
alias dflogs='cd /home/dev-factory/factory && docker compose logs -f'
# <<< dev-factory <<<
EOF
$SUDO chown "${FACTORY_USER}:${FACTORY_USER}" "/home/${FACTORY_USER}/.bashrc"
ok "Atalhos de shell configurados."

info "Usuário ${FACTORY_USER} pronto (sudo + docker)."
