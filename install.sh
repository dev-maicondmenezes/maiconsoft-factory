#!/usr/bin/env bash
# ============================================================
# Dev Factory — bootstrap do comando único
#   curl -fsSL https://raw.githubusercontent.com/dev-maicondmenezes/dev-factory/main/install.sh | bash
#
# Este arquivo é autocontido: ele só precisa de bash + curl + sudo.
# Ele clona o repositório e delega para boot.sh (que vem do git).
# ============================================================
set -Eeuo pipefail

REPO_URL="${DEV_FACTORY_REPO_URL:-https://github.com/dev-maicondmenezes/dev-factory.git}"
FACTORY_USER="dev-factory"
FACTORY_HOME="${DEV_FACTORY_HOME:-/home/${FACTORY_USER}}"
FACTORY_DIR="${DEV_FACTORY_FACTORY_DIR:-${FACTORY_HOME}/factory}"

C="\033[1;36m"; G="\033[1;32m"; Y="\033[1;33m"
R="\033[1;31m"; B="\033[1m"; D="\033[2m"; Z="\033[0m"

# Tons da bandeira brasileira aplicados VERTICALMENTE (linha a linha).
BR_ROWS_R=(255 255 128   0   0)
BR_ROWS_G=(255 223 190 156  39)
BR_ROWS_B=(255   0  35  59 118)

# Degradê vertical: cada linha recebe uma cor, de cima (branco) para baixo (azul).
br_gradient_art() {
  local art="$1"
  local -a lines=()
  local line
  while IFS= read -r line; do lines+=("$line"); done <<< "$art"
  # Ignora linhas em branco no fim: o azul deve pintar a última linha VISÍVEL.
  while (( ${#lines[@]} > 0 )) && [ -z "${lines[${#lines[@]}-1]}" ]; do
    unset 'lines[-1]'
  done
  local n=${#lines[@]} i idx
  for ((i=0; i<n; i++)); do
    if (( n <= 1 )); then idx=0; else idx=$(( i * (${#BR_ROWS_R[@]} - 1) / (n - 1) )); fi
    printf '\033[38;2;%d;%d;%dm%s\033[0m\n' \
      "${BR_ROWS_R[idx]}" "${BR_ROWS_G[idx]}" "${BR_ROWS_B[idx]}" "${lines[i]}"
  done
}

banner() {
  local art
  art="$(cat <<'ART'
██████╗  ███████╗ ██╗   ██╗          ███████╗  █████╗   ██████╗ ████████╗  ██████╗  ██████╗  ██╗   ██╗ 
██╔══██╗ ██╔════╝ ██║   ██║          ██╔════╝ ██╔══██╗ ██╔════╝ ╚══██╔══╝ ██╔═══██╗ ██╔══██╗ ╚██╗ ██╔╝ 
██║  ██║ █████╗   ██║   ██║ ███████╗ █████╗   ███████║ ██║         ██║    ██║   ██║ ██████╔╝  ╚████╔╝  
██║  ██║ ██╔══╝   ╚██╗ ██╔╝ ╚══════╝ ██╔══╝   ██╔══██║ ██║         ██║    ██║   ██║ ██╔══██╗   ╚██╔╝   
██████╔╝ ███████╗  ╚████╔╝           ██║      ██║  ██║ ╚██████╗    ██║    ╚██████╔╝ ██║  ██║    ██║    
╚═════╝  ╚══════╝   ╚═══╝            ╚═╝      ╚═╝  ╚═╝  ╚═════╝    ╚═╝     ╚═════╝  ╚═╝  ╚═╝    ╚═╝    
ART
)"
  br_gradient_art "$art"
  printf "\n${D}   ${FACTORY_NAME:-Dev Factory} · Software house autônoma · IA local · orquestração de agentes${Z}\n\n"
}

# Limpa a tela e o scrollback antes de iniciar (não depende de TERM/clear).
clear_screen() { printf '\033[2J\033[H\033[3J'; }

info() { printf "${C}ℹ️  %s${Z}\n" "$*"; }
ok()   { printf "${G}✅ %s${Z}\n" "$*"; }
warn() { printf "${Y}⚠️  %s${Z}\n" "$*"; }
err()  { printf "${R}❌ %s${Z}\n" "$*" >&2; }
die()  { err "$*"; exit 1; }

clear_screen
banner

info "Preparando privilégios (sudo)..."
if [ "$EUID" -ne 0 ]; then
  command -v sudo >/dev/null 2>&1 || die "sudo não encontrado. Instale-o e tente novamente."
  sudo -v || die "Não foi possível obter sudo."
else
  warn "Executando como root — o usuário alvo ainda será '${FACTORY_USER}'."
fi
SUDO=""; [ "$EUID" -eq 0 ] || SUDO="sudo"

. /etc/os-release 2>/dev/null || true
if [ "${ID:-}" != "debian" ]; then
  warn "Este installer foi feito para Debian 13 (Trixie). Detectado: ${PRETTY_NAME:-desconhecido}."
  warn "Vamos continuar, mas alguns pacotes podem não existir."
fi
ok "Sistema: ${PRETTY_NAME:-Debian}"

info "Instalando dependências mínimas do bootstrap (git, curl, ca-certificates, python3)..."
$SUDO apt-get update -qq || die "apt-get update falhou."
$SUDO apt-get install -y -qq git ca-certificates curl python3 >/dev/null || die "Falha ao instalar git/curl/python3."
ok "Bootstrap pronto."

# ------------------------------------------------------------
# Wizard de branding: nome e slug da factory
# ------------------------------------------------------------
slugify_bootstrap() {
  local input="$1"
  if command -v python3 >/dev/null 2>&1; then
    python3 -c "
import unicodedata, re, sys
raw = sys.argv[1] if len(sys.argv) > 1 else ''
norm = unicodedata.normalize('NFKD', raw).encode('ascii', 'ignore').decode('ascii').lower()
slug = re.sub(r'[^a-z0-9]+', '-', norm).strip('-')[:31].rstrip('-')
print(slug if slug else 'dev-factory')
" "$input"
  else
    echo "$input" | tr '[:upper:]' '[:lower:]' | tr -cs 'a-z0-9' '-' | sed -e 's/^-//' -e 's/-$//' | cut -c1-31 | grep . || echo "dev-factory"
  fi
}

DEFAULT_FACTORY_NAME="${DEV_FACTORY_NAME:-Dev Factory}"
FACTORY_NAME="$DEFAULT_FACTORY_NAME"

if [ -e /dev/tty ] && [ "${DEV_FACTORY_CI:-0}" != "1" ] && [ -r /dev/tty ]; then
  printf "${Y}🏭 Nome da factory [${DEFAULT_FACTORY_NAME}]: ${Z}"
  read -r input_name < /dev/tty || true
  [ -n "${input_name:-}" ] && FACTORY_NAME="$input_name"
fi

if [ -n "${DEV_FACTORY_SLUG:-}" ]; then
  FACTORY_SLUG="$DEV_FACTORY_SLUG"
else
  FACTORY_SLUG="$(slugify_bootstrap "$FACTORY_NAME")"
fi
[ -z "$FACTORY_SLUG" ] && FACTORY_SLUG="dev-factory"

FACTORY_DOMAIN="${FACTORY_SLUG}.local"
FACTORY_USER="${FACTORY_SLUG}"
FACTORY_HOME="${DEV_FACTORY_HOME:-/home/${FACTORY_USER}}"
FACTORY_DIR="${DEV_FACTORY_FACTORY_DIR:-${FACTORY_HOME}/factory}"
FACTORY_CONFIG_DIR="${DEV_FACTORY_CONFIG_DIR:-/etc/${FACTORY_SLUG}}"
FACTORY_API_KEY="${FACTORY_SLUG}-local"
FACTORY_NETWORK="${FACTORY_SLUG}-net"
FACTORY_ADMIN_USER="admin"
FACTORY_ADMIN_EMAIL="admin@${FACTORY_DOMAIN}"

if [ -e /dev/tty ] && [ "${DEV_FACTORY_CI:-0}" != "1" ] && [ -r /dev/tty ]; then
  printf "\n${C}Configuração de Branding:${Z}\n"
  printf "  Nome:         %s\n" "$FACTORY_NAME"
  printf "  Slug:         %s\n" "$FACTORY_SLUG"
  printf "  Domínio:      %s\n" "$FACTORY_DOMAIN"
  printf "  Usuário:      %s\n" "$FACTORY_USER"
  printf "  Admin email:  %s\n\n" "$FACTORY_ADMIN_EMAIL"
  printf "${Y}Confirmar configurações? [S/n] ${Z}"
  read -r confirm < /dev/tty || confirm="s"
  if [[ "${confirm:-s}" =~ ^[nN]$ ]]; then
    die "Instalação cancelada pelo usuário."
  fi
fi

BOOTSTRAP_ENV="/etc/factory-bootstrap.env"
$SUDO install -d -m 0755 /etc
$SUDO tee "$BOOTSTRAP_ENV" >/dev/null <<EOF
FACTORY_NAME="${FACTORY_NAME}"
FACTORY_SLUG="${FACTORY_SLUG}"
FACTORY_DOMAIN="${FACTORY_DOMAIN}"
FACTORY_USER="${FACTORY_USER}"
FACTORY_HOME="${FACTORY_HOME}"
FACTORY_DIR="${FACTORY_DIR}"
FACTORY_CONFIG_DIR="${FACTORY_CONFIG_DIR}"
FACTORY_API_KEY="${FACTORY_API_KEY}"
FACTORY_NETWORK="${FACTORY_NETWORK}"
FACTORY_ADMIN_USER="${FACTORY_ADMIN_USER}"
FACTORY_ADMIN_EMAIL="${FACTORY_ADMIN_EMAIL}"
EOF
$SUDO chmod 0600 "$BOOTSTRAP_ENV"
ok "Configurações de branding gravadas em ${BOOTSTRAP_ENV} (600)."

# ------------------------------------------------------------
# Usuário da factory (grupo sudo + docker)
# ------------------------------------------------------------
info "Garantindo o usuário '${FACTORY_USER}' com privilégios via grupo sudo..."
$SUDO groupadd -f sudo
$SUDO groupadd -f docker
if ! id -u "$FACTORY_USER" >/dev/null 2>&1; then
  $SUDO useradd --create-home --shell /bin/bash \
    --groups sudo,docker "$FACTORY_USER"
  ok "Usuário '${FACTORY_USER}' criado."
else
  ok "Usuário '${FACTORY_USER}' já existia."
fi
$SUDO usermod -aG sudo,docker "$FACTORY_USER"
$SUDO install -d -m 0755 -o "$FACTORY_USER" -g "$FACTORY_USER" "$FACTORY_HOME"

# Senha: usa /dev/tty porque o stdin é o pipe do 'curl | bash'
if [ -e /dev/tty ] && [ "${DEV_FACTORY_CI:-0}" != "1" ]; then
  passwd_state="$($SUDO passwd -S "$FACTORY_USER" 2>/dev/null | awk '{print $2}' || true)"
  if [ "$passwd_state" = "L" ] || [ "$passwd_state" = "NP" ] || [ -z "$passwd_state" ]; then
    printf "${Y}🔐 Defina a senha do usuário '${FACTORY_USER}' (Enter para deixar bloqueada e definir depois): ${Z}"
    read -rs factory_pass < /dev/tty || true
    echo
    if [ -n "${factory_pass:-}" ]; then
      printf '%s:%s\n' "$FACTORY_USER" "$factory_pass" | $SUDO chpasswd
      ok "Senha definida."
    else
      warn "Conta sem senha. Defina depois com: sudo passwd ${FACTORY_USER}"
    fi
  fi
fi

# ------------------------------------------------------------
# Clone do repositório (público — não precisa de token)
# ------------------------------------------------------------
git_factory() { $SUDO git -c safe.directory="$FACTORY_DIR" -C "$FACTORY_DIR" "$@"; }

info "Clonando/atualizando a factory em ${FACTORY_DIR} ..."
if [ ! -d "$FACTORY_DIR/.git" ]; then
  $SUDO rm -rf "$FACTORY_DIR"
  $SUDO git clone --depth 1 "$REPO_URL" "$FACTORY_DIR" || die "Falha ao clonar $REPO_URL"
  ok "Repositório clonado."
else
  # O clone é do usuário dev-factory; sem safe.directory o git recusa operar via sudo.
  if ! git_factory pull --ff-only >/dev/null 2>&1; then
    warn "Pull rápido falhou — sincronizando com a branch remota..."
    BRANCH="$(git_factory rev-parse --abbrev-ref HEAD 2>/dev/null || true)"
    [ -n "$BRANCH" ] && [ "$BRANCH" != "HEAD" ] || BRANCH="main"
    if git_factory fetch origin "$BRANCH" >/dev/null 2>&1 &&
       git_factory reset --hard "origin/${BRANCH}" >/dev/null 2>&1; then
      ok "Clone sincronizado com origin/${BRANCH}."
    else
      die "Não foi possível atualizar ${FACTORY_DIR}. Abortando para não instalar versão antiga."
    fi
  else
    ok "Repositório já existia — atualizado."
  fi
fi
$SUDO chown -R "${FACTORY_USER}:${FACTORY_USER}" "$FACTORY_DIR"
$SUDO install -d -m 0755 -o "$FACTORY_USER" -g "$FACTORY_USER" "${FACTORY_DIR}/projects"

[ -f "$FACTORY_DIR/boot.sh" ] || die "boot.sh não encontrado no repositório clonado."
ok "Delegando para o instalador completo (boot.sh)..."
printf "\n${B}─${Z}\n\n"
exec $SUDO bash "$FACTORY_DIR/boot.sh"
