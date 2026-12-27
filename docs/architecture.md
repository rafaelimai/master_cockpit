# Arquitetura

## Objetivo

O Master Cockpit é um plano de controle local para observar e operar workloads em um único host Ubuntu. No MVP, o dashboard nunca acessa os backends diretamente: ele consome a API do Cockpit, e a API coordena o worker, os providers e o SQLite.

## Processos

- **API FastAPI**: autenticação, validação, leitura de estado e criação de operações.
- **Dashboard Streamlit**: interface de operação; não contém regras de autorização nem estado operacional próprio.
- **Worker**: único reconciliador ativo por host; executa operações longas, fila e health checks mutáveis.
- **SQLite WAL**: fonte de persistência para intenção, histórico, leases, jobs, operações e metadados.
- **Providers**: adaptadores para systemd, llama.cpp, ComfyUI e telemetria. Não executam shell arbitrário.

API e worker são processos locais no mesmo host, não microserviços distribuídos. O worker usa um lock persistente/heartbeat para impedir dois workers ativos.

## Fontes de verdade

| Informação | Fonte primária | SQLite registra |
|---|---|---|
| Processo do serviço | systemd e PID observado | snapshot e histórico |
| Readiness | health check do endpoint | último resultado |
| Intenção de configuração | Cockpit | estado desejado |
| Estado de job remoto | provider/backend | último estado reconciliado |
| Lease | SQLite | estado completo e auditoria |
| Artefato | filesystem validado | metadados, hash e relação com job |
| Ocupação externa | telemetria/processos | observação, nunca ownership |

Conflitos não são resolvidos matando processos. O Cockpit marca o recurso como ocupado, não gerenciado ou degradado e exige reconciliação explícita.

## Limite do host

O MVP assume um host Ubuntu e IDs estáveis de recursos para permitir expansão posterior. A capacidade detectada é sempre configurável e pode ser `unknown` ou `unsupported`; valores ausentes não são convertidos em zero.

