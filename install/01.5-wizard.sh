#!/usr/bin/env bash
# ============================================================
# Dev Factory — Wizard de Inicialização: Branding e Identidade
# (Fase 1: leitura de bootstrap env e banner dinâmico)
# ============================================================
set -Eeuo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=install/lib/common.sh
. "$HERE/lib/common.sh"

section "Wizard de Inicialização — Branding e Identidade"

# Exibe o banner dinâmico com o nome da Factory
factory_banner

info "Identidade da Factory configurada:"
printf "  Nome:         ${B}%s${Z}\n" "${FACTORY_NAME}"
printf "  Slug:         ${B}%s${Z}\n" "${FACTORY_SLUG}"
printf "  Domínio:      ${B}%s${Z}\n" "${FACTORY_DOMAIN}"
printf "  Usuário:      ${B}%s${Z}\n" "${FACTORY_USER}"
printf "  Home:         ${B}%s${Z}\n" "${FACTORY_HOME}"
printf "  Factory dir:  ${B}%s${Z}\n" "${FACTORY_DIR}"
printf "  Config dir:   ${B}%s${Z}\n" "${CONFIG_DIR}"
printf "  Admin user:   ${B}%s${Z}\n" "${FACTORY_ADMIN_USER}"
printf "  Admin email:  ${B}%s${Z}\n" "${FACTORY_ADMIN_EMAIL}"
printf "\n"

ok "Branding validado com sucesso para a factory '${FACTORY_NAME}' (${FACTORY_SLUG})."
