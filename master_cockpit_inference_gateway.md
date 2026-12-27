# Master Cockpit — Inference Gateway

## Objetivo

O Inference Gateway é a camada única para submeter inferências aos providers locais sem expor diretamente regras de scheduler, leases, idempotência ou armazenamento de artefatos aos clientes.

Ele coordena requests de LLM e geração audiovisual, mas não executa raciocínio agêntico, não valida semântica de prompts e não substitui os backends.

## Escopo inicial

Incluído:

- API HTTP versionada sob `/v1`;
- autenticação Bearer;
- validação de schemas e limites;
- seleção de provider por capability;
- idempotência por chave do cliente;
- aquisição de lease antes de usar recurso exclusivo;
- registro de `job_id`, `backend_id` e artefatos;
- reconciliação após timeout ou restart;
- erros estruturados e auditáveis.

Fora do primeiro incremento:

- execução arbitrária de workflow;
- fallback silencioso entre CPU e GPU;
- preempção automática;
- batching obrigatório;
- garantia contra clientes que acessam o backend diretamente.

## Fluxo de uma requisição

```text
cliente
  -> autenticação e validação
  -> idempotency lookup
  -> capability/resource check
  -> lease
  -> fila persistente
  -> provider adapter
  -> backend remoto
  -> reconciliação
  -> artefatos e resposta
```

Operações longas retornam `202 Accepted` com `job_id`. O gateway nunca repete um POST ambíguo sem consultar o backend ou confirmar que a operação não foi criada.

## Contratos

### Submissão

`POST /v1/inference/jobs`

```json
{
  "job_type": "chat_completion",
  "provider": "llama_cpp",
  "model_id": "qwen-local",
  "parameters": {
    "messages": [{"role": "user", "content": "Olá"}],
    "temperature": 0.7
  },
  "resources": {"gpu": "exclusive"},
  "priority": "normal",
  "idempotency_key": "conversation-42-turn-7"
}
```

Resposta:

```json
{
  "job_id": "opaque-id",
  "status": "QUEUED",
  "created_at": "UTC timestamp"
}
```

### Consulta

`GET /v1/inference/jobs/{job_id}` retorna estado, progresso somente quando fornecido pelo provider, `backend_id`, erro estruturado e `artifact_ids`.

### Cancelamento

`POST /v1/inference/jobs/{job_id}/cancel` apenas solicita cancelamento. O resultado pode ser `CANCELLED`, `RUNNING` ou `UNKNOWN` conforme a capacidade real do backend.

## Providers

Cada provider implementa um contrato comum:

- `capabilities()`;
- `readiness()`;
- `submit(job, fencing_token)`;
- `get_status(backend_id)`;
- `cancel(backend_id)` quando suportado;
- `collect_artifacts(backend_id)`.

O adapter não pode executar shell montado a partir de input do cliente. Paths, workflows, modelos, parâmetros e tamanhos usam allowlists e limites configurados.

### llama.cpp

Responsável por readiness, modelo carregado, inferência compatível e registro da configuração efetiva. Troca de modelo ocorre pelo supervisor, não por alteração superficial de alias.

### ComfyUI

Recebe somente workflows versionados e allowlisted. O adapter registra o `prompt_id`, consulta histórico, valida MIME, dimensões, tamanho e SHA-256 dos artefatos.

### DreamVerse

Inicialmente fica limitado a supervisão e exposição de jobs quando a extensão real estiver validada. O gateway não declara suporte nativo antes de um contrato observável e testes contra a instalação real.

## Recursos e leases

Requests com GPU exclusiva precisam de lease antes da admissão. O `fencing_token` é encaminhado ao worker/provider para evitar que uma operação antiga continue sendo tratada como dona após renovação ou recuperação.

Lease expirada não libera recurso ativo cegamente. O reconciliador consulta o backend; se não puder determinar o estado, marca o job como `UNKNOWN` e o recurso como degradado ou ocupado.

## Erros

Todos os erros seguem:

```json
{
  "error": {
    "code": "resource_unavailable",
    "message": "GPU exclusiva indisponível",
    "retryable": true,
    "details": {}
  }
}
```

Status principais:

- `400`: schema ou parâmetro inválido;
- `401/403`: autenticação ou escopo insuficiente;
- `404`: job, modelo ou provider inexistente;
- `409`: conflito de recurso ou idempotency key incompatível;
- `422`: combinação de capability inválida;
- `429`: fila ou limite excedido;
- `503`: provider não pronto;
- `504`: timeout sem estado conclusivo.

## Observabilidade

Cada job deve registrar correlation ID, cliente, provider, modelo, timestamps de fila/início/fim, tentativas, lease, backend ID e artefatos. Segredos, prompts sensíveis e tokens não entram em logs por padrão.

## Critérios de aceitação

- mesma idempotency key retorna o mesmo job;
- POST ambíguo não duplica inferência;
- dois jobs GPU-exclusive não são admitidos simultaneamente;
- readiness é confirmado antes de declarar provider pronto;
- cancelamento não interrompe jobs de terceiros;
- artefatos são validados antes da publicação;
- restart do worker reconcilia jobs não terminais;
- cliente não consegue escolher path, unit ou comando arbitrário.

