# Master Cockpit — Backlog

Backlog operacional derivado de `master_cockpit_spec.md`. Cada item deve ser implementado com testes e documentação mínima. O Cockpit não deve alterar instalações existentes sem consentimento explícito.

## P0 — fundação e v0.1

- [x] Definir arquitetura, fontes de verdade e ownership.
- [x] Definir máquinas de estado e limites do MVP.
- [x] Criar estrutura Python e dependências.
- [x] Criar scripts Linux e Windows de setup, start, status e stop.
- [x] Criar `.gitignore` e quickstart.
- [ ] Adicionar carregamento de configuração por arquivo (`config.example.yaml` ou TOML).
- [ ] Implementar SQLite WAL e migrações versionadas.
- [ ] Persistir snapshots de hardware e health checks.
- [ ] Implementar provider de NVML opcional, com estado `unknown` quando indisponível.
- [ ] Adicionar autenticação por token para a API.
- [ ] Expor OpenAPI versionado e schemas de erro estruturados.
- [ ] Criar dashboard Streamlit read-only.
- [ ] Adicionar testes de configuração, health check, autenticação e conflito de porta.
- [ ] Criar relatório de execução no host real sem alterar serviços.

### Critérios de saída do v0.1

- O painel mostra estado observado e timestamp.
- Métrica ausente é exibida como `unknown`, nunca como zero.
- Serviços são diferenciados entre processo ativo, endpoint pronto e indisponível.
- Start repetido não cria processo duplicado.
- Stop encerra apenas o processo do Cockpit.
- Testes mockados passam em ambiente limpo.

## P1 — supervisão segura e v0.2

- [ ] Modelar serviços como `observed`, `adopted` ou `managed`.
- [ ] Implementar provider systemd read-only.
- [ ] Adicionar adoção explícita de units existentes.
- [ ] Implementar ações start/stop/restart apenas para serviços `managed`.
- [ ] Implementar readiness, timeout e limite de tentativas.
- [ ] Criar registry de modelos e validação de caminhos.
- [ ] Implementar perfis de operação com preview de impacto.
- [ ] Implementar troca assíncrona de perfil/modelo.
- [ ] Implementar rollback e estado `DEGRADED`.
- [ ] Adicionar auditoria de ações mutáveis.

## P2 — scheduler, leases e jobs

- [ ] Implementar schema persistente de jobs e operações.
- [ ] Implementar worker único por host.
- [ ] Implementar fila FIFO com prioridade e prevenção de starvation.
- [ ] Implementar leases com heartbeat, expiração e fencing token.
- [ ] Reconciliar lease expirada com backend antes de liberar recurso.
- [ ] Adicionar idempotency key por submissão.
- [ ] Implementar recuperação do worker após restart.
- [ ] Implementar API de jobs e cancelamento seguro.
- [ ] Testar concorrência, retry limitado e falhas ambíguas de POST.

## P3 — ComfyUI e artefatos

- [ ] Criar provider ComfyUI com workflow allowlisted e versionado.
- [ ] Registrar `backend_id` e consultar histórico remoto.
- [ ] Validar PNG, MIME, dimensões, tamanho e SHA-256.
- [ ] Criar armazenamento seguro de artefatos.
- [ ] Expor metadados paginados e download autorizado.
- [ ] Criar galeria read-only no dashboard.
- [ ] Adicionar testes de workflow inválido, timeout e artefato corrompido.

## P4 — integrações

- [ ] Integrar llama.cpp via provider e readiness.
- [ ] Implementar ativação supervisionada de modelos.
- [ ] Publicar contrato de integração com Qwen Harness.
- [ ] Implementar cliente Qwen Harness adquirindo e liberando lease.
- [ ] Implementar supervisão inicial do DreamVerse.
- [ ] Validar coordenação de túneis e ownership com Harness.

## P5 — extensões posteriores

- [ ] Batching de renderizações para amortizar reload de modelos.
- [ ] Vídeo, TTS e FFmpeg com argumentos validados.
- [ ] GPU compartilhada experimental.
- [ ] Suporte AMD/Vulkan.
- [ ] Samba read-only restrito à LAN.
- [ ] Preparação para múltiplos hosts.

## Regras de execução

- Não expor botões de funcionalidades ainda não implementadas.
- Não matar PIDs desconhecidos.
- Não assumir exclusividade contra clientes que contornam a API.
- Não repetir renderização em falha ambígua sem reconciliação.
- Não declarar hardware validado sem evidência coletada no host.
- Cada item operacional deve incluir teste de sucesso, falha e recuperação quando aplicável.

