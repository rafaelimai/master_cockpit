# Integração do Qwen Harness com o Master Cockpit

## Objetivo

O Qwen Harness deve consumir o Master Cockpit exclusivamente por HTTP. Ele não deve acessar diretamente llama.cpp, ComfyUI, DreamVerse, GPU, GGUF, PIDs, sockets ou comandos do host.

## Configuração

Defina no ambiente do processo do Harness:

```bash
export COCKPIT_BASE_URL="http://127.0.0.1:8765"
export COCKPIT_API_TOKEN="<token-fornecido-pelo-host>"
```

Em acesso remoto, use túnel SSH ou TLS. Não exponha a API diretamente à internet.

O token deve ser fornecido por secret store ou variável protegida. Nunca deve entrar em Git, prompt, histórico de conversa, resposta para o LLM ou log.

## Verificação inicial

O Harness deve verificar a API antes de aceitar workloads:

```http
GET /health
```

`200` significa que a API está viva. Não significa que um modelo esteja ativo.

```bash
curl "$COCKPIT_BASE_URL/health"
```

Para endpoints protegidos, enviar sempre:

```http
Authorization: Bearer <COCKPIT_API_TOKEN>
X-Request-ID: <conversation-or-turn-id>
```

## Descoberta de modelos

Usar:

```http
GET /v1/models
GET /v1/model-registry
```

`/v1/models` é o formato compatível com clientes OpenAI. `/v1/model-registry` é a fonte detalhada para capabilities, revisão, disponibilidade e estado de ativação.

O Harness deve usar `model.id` lógico. Nunca enviar caminho de arquivo, nome de unit, PID ou flag de GPU.

Antes de inferir, verificar:

- `availability`;
- `activation_state`;
- `effective`;
- `revision`;
- capabilities necessárias, como `tools` ou `vision`.

## Inferência

O contrato preferencial é:

```http
POST /v1/chat/completions
```

Headers:

```http
Authorization: Bearer <token>
X-Request-ID: harness-turn-123
Idempotency-Key: harness-turn-123-attempt-1
Content-Type: application/json
```

O corpo deve usar `model` como ID lógico e pode incluir `revision`, `messages`, `temperature`, `max_tokens`, tools e demais parâmetros permitidos pelo registry.

O Harness não deve repetir automaticamente uma inferência após timeout ambíguo. Deve registrar o resultado como desconhecido e consultar o estado por `request_id` quando esse endpoint estiver disponível.

## Ativação de modelo

Quando o modelo necessário não estiver efetivo:

```http
POST /v1/model-activations
```

Exemplo:

```json
{
  "model_id": "qwen-local",
  "revision": "local",
  "reason": "conversation-turn",
  "idempotency_key": "conversation:abc:turn:def:model:qwen-local"
}
```

A resposta `accepted` não significa que o modelo está pronto. Consultar:

```http
GET /v1/operations/{operation_id}
```

Só enviar inferência quando a operação estiver `succeeded` e o registry confirmar `effective: true` para a identidade solicitada.

## Jobs externos

Para workloads longos:

```http
POST /v1/jobs
GET /v1/jobs/{job_id}
POST /v1/jobs/{job_id}/cancel
```

`accepted` significa apenas que o job foi aceito. O Harness deve acompanhar o estado até `SUCCEEDED`, `FAILED`, `CANCELLED` ou `UNKNOWN`.

Jobs devem usar idempotency key estável por tentativa lógica. Não repetir submissões depois de erro ambíguo sem reconciliação.

## Erros e retry

Erros possuem `code`, `message`, `retryable`, `request_id` e, quando aplicável, `operation_id`.

Tratamento recomendado:

- `401`: renovar/configurar credencial; não repetir indefinidamente;
- `403`: parar e reportar falta de escopo;
- `404`: modelo, provider ou job inexistente;
- `409`: reconciliar identidade, operação ou recurso;
- `429`: aguardar backoff respeitando `Retry-After`;
- `503`: retry limitado com backoff;
- `504`: estado potencialmente ambíguo; não duplicar inferência.

## Leases

O Harness não adquire lease de GPU nem controla runtime. Leases são responsabilidade interna do Cockpit. Se o contrato futuro oferecer lease de intenção por turno, ela deve ser liberada antes de aguardar ativação ou jobs externos.

## Segurança operacional

- manter `COCKPIT_BASE_URL` em loopback ou túnel seguro;
- não registrar `Authorization`;
- não enviar paths locais, comandos ou URLs arbitrárias;
- limitar tamanho de mensagens, tools e uploads;
- não interpretar `effective` sem conferir modelo e revisão;
- não assumir exclusividade contra acesso direto aos backends;
- não apresentar erro interno do host diretamente ao LLM.

## Checklist de implantação

- [ ] Master Cockpit instalado no host Ubuntu;
- [ ] API iniciada na porta configurada;
- [ ] token criado e armazenado como secret;
- [ ] `COCKPIT_BASE_URL` configurado no Harness;
- [ ] `GET /health` validado;
- [ ] `GET /v1/models` validado;
- [ ] request ID aparecendo nas respostas;
- [ ] teste de token inválido retornando `401`;
- [ ] teste de idempotência executado;
- [ ] timeout e retry configurados separadamente para health, ativação, inferência e jobs;
- [ ] nenhum acesso direto do Harness aos providers.

