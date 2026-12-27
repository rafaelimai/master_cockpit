# Master Cockpit
## Homelab Control Plane — especificação de criação

## 1. Visão
Uma central operacional independente para executar workloads de IA em hardware doméstico limitado. O usuário deve abrir um painel e controlar serviços, modelos, filas e artefatos sem alternar terminais. Qwen Harness e DreamVerse são clientes opcionais; não importar código desses projetos. O Cockpit controla infraestrutura, não raciocínio agêntico ou verificação semântica.

Hardware inicial: Ubuntu, dual Xeon E5-2673 v3, 128 GB RAM, RTX 3060 12 GB; RX 570/580 opcionais no futuro. Serviços existentes: llama.cpp (8080), ComfyUI (8188), DreamVerse (8092). Tratar inventário como configuração, não constante. Confirmar caminhos, versões e serviços reais na instalação.

## 2. Arquitetura e stack
Python 3.12, FastAPI/Pydantic, Streamlit, SQLite WAL com migrações, psutil, NVML via nvidia-ml-py, systemd e HTTP clients. Worker separado do servidor HTTP, com fila persistente e transações. Não usar Kubernetes, Redis ou microserviços distribuídos no MVP. Um host inicialmente; IDs de recursos preparados para expansão.

```text
master_cockpit/
  src/master_cockpit/
    api/          # rotas /v1, auth, schemas
    dashboard/    # UI Streamlit
    services/     # supervisão e health checks
    providers/    # llama_cpp, comfyui, systemd, ffmpeg
    resources/    # CPU, RAM, GPU, leases
    scheduler/    # fila, worker, reconciliação
    registry/     # modelos e perfis
    artifacts/    # metadados e acesso seguro
    telemetry/    # métricas e logs
    storage/      # SQLite, migrations
  config/
  scripts/windows/
  scripts/linux/
  deploy/systemd/
  tests/
  docs/
  AGENTS.md
  README.md
  pyproject.toml
```

## 3. Painel
- Overview: CPU, RAM, GPU/VRAM, potência, temperatura, disco, disponibilidade e última atualização. Métricas ausentes aparecem como desconhecidas.
- Serviços: estado desejado e observado, PID quando conhecido, endpoint, logs, start/stop/restart com confirmação e readiness.
- Modelos: catálogo GGUF/checkpoints, tamanho, caminho, alias, capacidades, modelo carregado e perfil. Não baixar automaticamente. Validar caminhos permitidos e espaço em disco.
- Perfis: programação (LLM GPU), audiovisual (LLM CPU, ComfyUI GPU), renderização exclusiva, econômico e híbrido experimental. Preview de impacto antes de ativar.
- Jobs: fila, progresso real, cancelamento, tentativas, prioridade, logs, recursos e artefatos. Não fabricar percentual se backend não fornecer.
- Artefatos: galeria de imagens, preview de vídeos, download e metadados; opcional Samba autenticado e restrito à LAN, inicialmente read-only. Sem copiar arquivos manualmente.
- Atalhos para interfaces Qwen Harness, DreamVerse e ComfyUI, com URLs locais configuráveis.

## 4. Serviços e perfis
Gerenciar serviços via systemd, preferencialmente units de usuário quando viável; instalar templates e permitir adoção explícita de serviços existentes. Não matar PIDs desconhecidos. Diferenciar processo ativo de endpoint pronto. Usar health checks com timeout e logs limitados. Não reiniciar indefinidamente.

LLM CPU: validar flags da versão llama.cpp (por exemplo -ngl 0, --device none, --no-kv-offload, --fit off); GPU: configuração existente como ponto de partida; híbrido: orçamento de VRAM medido, sem garantia por flag de fit. Contexto inicial 32768 configurável. ComfyUI: CUDA quando GPU disponível, sem fallback silencioso para CPU. DreamVerse: preservar perfil local, Node/NVM, alias e env; não sobrescrever configuração existente. Dependências externas permanecem opcionais.

Troca de perfil/modelo é operação assíncrona transacional no sentido operacional: validar, bloquear novas admissões conflitantes, drenar jobs/leases, parar serviços gerenciados, confirmar liberação de recursos, iniciar destino, verificar readiness, registrar estado. Em falha, tentar restaurar configuração anterior e reportar estado degradado se rollback falhar. Nunca interromper inferência ativa automaticamente. Considerar processos externos usando GPU como ocupação não gerenciada.

## 5. Scheduler e recursos
- MVP: GPU exclusiva, fila FIFO com prioridade explícita e prevenção de starvation. Paralelismo CPU limitado por configuração; reservar RAM e margem de segurança. Não prometer isolamento rígido sem mecanismo real.
- Leases persistentes com owner, resource, expiry, heartbeat e fencing token. Expiração não autoriza matar trabalho ainda ativo: reconciliar com backend antes de liberar. Bloqueio atômico em SQLite; um worker ativo por host no MVP.
- Jobs: QUEUED, WAITING_RESOURCES, STARTING, RUNNING, CANCEL_REQUESTED, SUCCEEDED, FAILED, CANCELLED, UNKNOWN. Operações de serviço: PENDING, DRAINING, APPLYING, VERIFYING, SUCCEEDED, FAILED, ROLLING_BACK, DEGRADED.
- Idempotency key por submissão; armazenar ID remoto antes de continuar quando possível. Em falha ambígua de POST, reconciliar; não repetir renderização cegamente. Retry limitado para falhas transitórias, sem duplicação de artefatos. Recuperar após restart consultando backend e banco. Cancelamento somente se suportado e escopo seguro; nunca interromper fila inteira de terceiros.
- Agrupar renderizações para amortizar reload de modelos em versão posterior. Sem preempção automática no MVP.

## 6. API compartilhada com Qwen Harness
Prefixo /v1, OpenAPI versionado, autenticação por token, IDs opacos, timestamps UTC, erros estruturados (code, message, retryable, details). Operações longas retornam 202 e ID. Conflitos de recursos retornam 409 ou entram em fila conforme opção explícita.

| Método e rota | Contrato |
|---|---|
| GET /health | Liveness/readiness, sem segredos |
| GET /v1/hardware | Inventário e telemetria |
| GET /v1/services | Estado desejado/observado e endpoints |
| POST /v1/services/{id}/actions | action=start/stop/restart, drain=true |
| GET /v1/models | IDs, provider, alias, endpoint, capabilities, availability |
| POST /v1/model-activations | model_id, profile_id opcional, drain=true; operation_id |
| GET /v1/profiles | Perfis e requisitos |
| POST /v1/profiles/{id}/activate | Ativação assíncrona |
| GET /v1/operations/{id} | Estado, erro, resultado e timestamps |
| POST /v1/leases | owner_id, service_id, model_id, ttl_seconds; lease_id/token |
| POST /v1/leases/{id}/heartbeat | Renovação autenticada |
| DELETE /v1/leases/{id} | Release idempotente |
| POST /v1/jobs | Submissão idempotente; job_id |
| GET /v1/jobs/{id} | Estado, progresso, backend_id, artifact_ids |
| POST /v1/jobs/{id}/cancel | Cancelamento autorizado |
| GET /v1/artifacts | Metadados paginados, filtro por job |
| GET /v1/artifacts/{id}/content | Download autorizado |

Exemplo de job:
```json
{
  "job_type": "image_generation",
  "provider": "comfyui",
  "model_id": "sdxl",
  "parameters": {"prompt": "A lonely star falling from the sky", "width": 1024, "height": 576, "steps": 20, "seed": 42},
  "resources": {"gpu": "exclusive"},
  "priority": "normal",
  "idempotency_key": "project-shot-01-v1"
}
```
Retornar job_id, status, created_at. Definir schemas completos, exemplos de erro e testes de contrato. Cliente Qwen Harness adquire lease antes de inferência e libera após turn; operações de troca respeitam leases. Acesso direto aos backends continua possível, mas workloads externos devem ser considerados não gerenciados; não alegar garantia de exclusividade contra clientes que contornam o Cockpit.

## 7. Providers
ComfyUI: workflow SDXL versionado e parametrizado com allowlist, POST /prompt, GET /history/{prompt_id}, GET /view; registrar ID remoto, status e artefato. Validar PNG e dimensões, hash SHA-256, tamanho e MIME. Testar primeiro workflow sem modelo, depois SDXL. Não aceitar workflow arbitrário de agente no MVP. Vídeo, TTS e FFmpeg em fases posteriores, com argumentos validados e sem shell injection.
llama.cpp: GET /v1/models, readiness e teste mínimo de inferência opcional; troca via supervisor, não apenas alias. Registrar caminho GGUF e configuração efetiva. DreamVerse: adaptador de geração a desenvolver conforme extensão real do projeto; inicialmente apenas supervisionar serviço e expor API de jobs. Não declarar integração nativa pronta.

## 8. Segurança e operação one-click
Bind loopback por default; exemplo API 8765 e dashboard 8766, verificar conflitos. SSH com chave e host key verificada; nenhum token em Git ou logs. API sem execução arbitrária de shell, allowlist de units e perfis; privilégios mínimos, sem sudo NOPASSWD amplo. Validar paths, impedir traversal/symlink escape, restringir tamanho de uploads e downloads. Redigir logs sensíveis. Não expor Samba ou APIs à internet.

Entregar `scripts/windows/start_cockpit.bat`, `stop_cockpit.bat`, `status_cockpit.bat`, `tunnel.bat` e launcher PowerShell compartilhado. Start remoto idempotente, aguardar readiness e abrir dashboard. Túnel único opcional para Cockpit e serviços, reconexão com backoff, bind local, detecção de conflitos. Stop não encerra workloads ativos sem confirmação e não para serviços não gerenciados. Scripts Linux setup/start/stop/status e activate_profile, units systemd, config.example, logs persistentes. Coordenar com scripts do Harness para não duplicar túneis nem ownership. Opcional unidade de rede Z: para artefatos, com setup Samba separado e autorizado.

## 9. Roadmap
- v0.1: inventário, dashboard read-only, health checks, scripts e acesso one-click.
- v0.2: registry, systemd, perfis manuais, troca segura de modelos e rollback.
- v0.3: API de leases, scheduler persistente, jobs SDXL e galeria.
- v0.4: integração Qwen Harness via API, testes de contrato.
- v0.5: integração DreamVerse, vídeo e áudio após validar backends.
- v0.6+: batching, GPU compartilhada experimental, AMD/Vulkan e múltiplos hosts.

## 10. Critérios de aceitação
- Dashboard mostra estado real e diferencia serviço indisponível de métrica desconhecida.
- Start repetido não duplica serviço; porta ocupada por terceiro não causa kill; stop com lease ativo é bloqueado ou drenado.
- Troca de modelo/perfil com falha restaura anterior ou marca DEGRADED; readiness confirmada antes de sucesso.
- Dois jobs exclusivos não usam a mesma GPU simultaneamente; restart do worker não duplica renderizações; lease expirado com backend ativo não libera GPU cegamente.
- Job SDXL retorna PNG verificável, metadados e download; teste de dimensões, hash, erro de workflow e timeout.
- API rejeita token inválido, path traversal e comandos não permitidos. Testes de concorrência, idempotência, cancelamento, rollback e reconciliação.
- Windows inicia painel com um atalho e sem alternar terminais; testar reconexão e conflito de portas. Sem exigir senha em arquivo.
- Entregar código, testes, documentação, configuração de exemplo, scripts, units, OpenAPI e relatório de execução. Separar testes mockados dos reais; não declarar hardware validado sem evidência.

## 11. Diretrizes ao agente implementador
Começar com v0.1, documentar decisões e avançar incrementalmente. Não alterar instalações existentes sem consentimento. Não implementar features futuras apenas como botões inertes. Manter commits pequenos, testes repetíveis e documentação de recuperação. A licença MIT é uma sugestão sujeita à confirmação do proprietário. O nome oficial do projeto e repositório é master_cockpit (Master Cockpit na interface).
