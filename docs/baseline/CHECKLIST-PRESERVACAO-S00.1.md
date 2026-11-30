# Checklist de preservação — S00.1 / E00

Gerado por `scripts/baseline-inventory.py`. Inventário read-only; nenhum dado foi alterado.

- ⚠️ **P01 [repo]** Working tree inspecionado; nenhuma alteração sobrescreve trabalho existente. _(status: attention)_
- ⚠️ **P02 [repo]** Arquivos untracked inventariados e preservados. _(status: attention)_
- ✅ **P03 [branches]** Todas as branches locais e remotas inventariadas; nenhuma branch removida. _(status: ok)_
- ⚠️ **P04 [branches]** Divergência ahead/behind registrada antes de qualquer push/reset. _(status: attention)_
- ✅ **P05 [config]** .env existe apenas local, NÃO versionado e nunca copiado para o relatório. _(status: ok)_
- ✅ **P06 [config]** Segredos em texto plano não aparecem no relatório (somente nomes de chaves). _(status: ok)_
- ✅ **P07 [config]** .env.example versionado com placeholders; chaves conferidas. _(status: ok)_
- ✅ **P08 [services]** Serviços e perfis do compose inventariados; nenhum container/serviço alterado. _(status: ok)_
- ✅ **P09 [data]** Volumes nomeados inventariados; backup antes de qualquer remoção; nenhum volume tocado. _(status: ok)_
- 🔲 **P10 [data]** Caminhos de dados no host listados para verificação manual de backup. _(status: manual)_
- ✅ **P11 [data]** Repositório git (.git) preservado; nenhuma operação destrutiva sem confirmação. _(status: ok)_
- ✅ **P12 [installer]** Installer/wizard preservados; nenhum script de instalação executado por este inventário. _(status: ok)_
- ✅ **P13 [hub]** Assets do Hub preservados; nenhum asset removido. _(status: ok)_
- ✅ **P14 [runtime]** Runtime (Python/bash/git/docker) inventariado; nenhuma alteração de versão. _(status: ok)_
- 🔲 **P15 [rollback]** Rollback documentado: restaurar via git + backups; migrações explícitas e reversíveis. _(status: manual)_
- ⚠️ **P16 [repo]** Working tree sujo com 8 entrada(s); preservar antes de qualquer refactor (backup/stash explícito). _(status: attention)_

## Caminhos de dados no host a verificar manualmente

- `/etc/dev-factory` — confirmar backup antes de qualquer alteração; este inventário não lê nem modifica.
- `/run/dev-factory` — confirmar backup antes de qualquer alteração; este inventário não lê nem modifica.
- `/var/lib/docker/volumes` — confirmar backup antes de qualquer alteração; este inventário não lê nem modifica.
- `~/factory` — confirmar backup antes de qualquer alteração; este inventário não lê nem modifica.
- `~/factory/projects` — confirmar backup antes de qualquer alteração; este inventário não lê nem modifica.

## Regra de rollback

Nenhuma ação destrutiva sem confirmação. Restaurar código via git (`git restore`/`git checkout` + backup),
restaurar dados via backup dos volumes/diretórios acima; migrações explícitas e reversíveis.
