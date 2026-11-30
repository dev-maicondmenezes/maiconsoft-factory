#!/usr/bin/env bash
# Atalhos no "Pesquisar aplicativos" do sistema.
# Os .desktop ficam em /usr/share/applications (system-wide, para todos os usuários).
set -Eeuo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
. "$HERE/lib/common.sh"

DESKTOP_DIR="/usr/share/applications"

$SUDO install -d -m 0755 "$DESKTOP_DIR"

info "Criando atalhos (.desktop)..."
# file|Nome|Comentário|Exec|Ícone|Categoria|Terminal
while IFS='|' read -r file name comment exec icon cat terminal; do
  [ -z "$file" ] && continue
  cat > /tmp/df-desktop <<EOF
[Desktop Entry]
Type=Application
Version=1.0
Name=Dev Factory · ${name}
GenericName=${name}
Comment=${comment}
Exec=${exec}
Icon=${icon}
Terminal=${terminal}
StartupNotify=true
Categories=${cat};
Keywords=dev-factory;factory;${name};
EOF
  $SUDO install -m 0644 /tmp/df-desktop "${DESKTOP_DIR}/dev-factory-${file}.desktop"
done <<'APPS'
paperclip|Paperclip|Orquestrador da equipe de agentes|xdg-open http://paperclip.dev-factory.local|applications-development|Development|false
open-webui|Open Web UI|Chat com modelos locais Ollama|xdg-open http://chat.dev-factory.local|applications-internet|Network|false
9router|9router|Gateway unificado de modelos de IA|xdg-open http://router.dev-factory.local|applications-internet|Network|false
qdrant|Qdrant|Banco vetorial e memória dos agentes|xdg-open http://qdrant.dev-factory.local|applications-development|Development|false
langfuse|Langfuse|Observabilidade de chamadas LLM|xdg-open http://langfuse.dev-factory.local|applications-development|Development|false
grafana|Grafana|Dashboards, métricas e logs da stack|xdg-open http://grafana.dev-factory.local|applications-system|System|false
portainer|Portainer|Gerenciamento visual do Docker|xdg-open http://portainer.dev-factory.local|applications-system|System|false
n8n|n8n|Automação de fluxos de trabalho|xdg-open http://n8n.dev-factory.local|applications-internet|Network|false
tailscale|Tailscale|Rede mesh para acesso remoto|xdg-open https://login.tailscale.com/admin/machines|applications-internet|Network|false
vaultwarden|Vaultwarden|Cofre local de credenciais|xdg-open http://vault.dev-factory.local|security-high|System|false
keycloak|Keycloak|SSO e identidade centralizada|xdg-open http://sso.dev-factory.local|security-high|System|false
searxng|SearXNG|Busca privada para agentes e pessoas|xdg-open http://search.dev-factory.local|applications-internet|Network|false
healthcheck|Healthcheck|Verificar saúde da factory|${FACTORY_DIR}/scripts/healthcheck.sh|utilities-terminal|System|true
hub|Hub de Serviços|Painel web das ferramentas da factory|xdg-open http://hub.dev-factory.local|applications-internet|Network|false
APPS
rm -f /tmp/df-desktop
ok "Atalhos instalados em ${DESKTOP_DIR}."
has update-desktop-database && $SUDO update-desktop-database "$DESKTOP_DIR" >/dev/null 2>&1 || true
