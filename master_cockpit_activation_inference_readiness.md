# Master Cockpit — prontidão de ativação e inferência

## 1. Objetivo

Este documento diferencia a fundação REST já existente da implementação
operacional necessária para declarar ativação de modelos e inferência como
funcionalidades prontas.

Uma API responder `200`, listar um modelo configurado ou criar um job não prova
que existe um modelo carregado, pronto e capaz de processar uma requisição.

O Cockpit só deve declarar ativação ou inferência implementadas quando houver
um caminho real, testado e auditável entre a API e um provider de inferência.

## 2. Estado atual

### 2.1 Capacidades já existentes

O Cockpit possui uma fundação REST funcional com:

- FastAPI;
- `/health`;
- autenticação Bearer configurável;
- `X-Request-ID`;
- erros REST estruturados;
- `/v1/services`;
- `/v1/hardware`;
- `/v1/models`;
- `/v1/model-registry`;
- jobs persistentes em SQLite;
- idempotência básica para submissão de jobs;
- leases com heartbeat;
- testes de API, registry, jobs e leases.

Esses recursos permitem que um cliente consulte e coordene o Cockpit, mas não
constituem por si só uma cadeia de inferência operacional.

### 2.2 Limitações atuais

O provider atual é estático e declara capacidades sem executar chamadas reais.
O registry retorna estado fixo, como `activation_state: inactive` e
`effective: false`.

Ainda não há, de forma operacional e completa:

- controlador de runtime;
- adapter real para `llama.cpp` ou outro provider;
- operação persistente de ativação;
- readiness do modelo efetivamente carregado;
- verificação de revisão efetiva;
- rota `POST /v1/chat/completions` conectada a um provider;
- streaming real;
- telemetria de chamadas físicas;
- reconciliação de timeout ambíguo;
- rollback de ativação malsucedida.

## 3. Ativação de modelo

### 3.1 O que ativação significa

Ativação não é apenas selecionar um ID no catálogo. Ela é a operação de tornar
um modelo utilizável pelo provider sob controle do Cockpit.

Uma ativação completa deve:

1. validar `model_id` e revisão;
2. verificar disponibilidade de recursos;
3. serializar ativações conflitantes;
4. iniciar ou solicitar o runtime apropriado;
5. aguardar carregamento;
6. verificar readiness do endpoint;
7. confirmar identidade e revisão efetiva;
8. atualizar o registry;
9. liberar ou manter recursos conforme a política;
10. registrar todos os eventos.

### 3.2 Máquina de estados

Fluxo de sucesso:

```text
requested
  -> queued
  -> starting
  -> loading
  -> readiness_check
  -> active
  -> succeeded
```

Fluxo de falha:

```text
loading
  -> failed
  -> rollback
  -> previous_active | degraded
```

Estados mínimos de uma operação:

- `queued`;
- `running`;
- `succeeded`;
- `failed`;
- `cancelled`;
- `rollback_failed`.

Estados mínimos do modelo:

- `registered`;
- `available`;
- `loading`;
- `active`;
- `draining`;
- `unavailable`;
- `failed`.

### 3.3 Contrato REST

Solicitação:

```http
POST /v1/model-activations
Idempotency-Key: conversation:abc:turn:def:model:ghi
```

```json
{
  "model_id": "qwen-coder-next-80b-q4km",
  "revision": "2026-12-01",
  "reason": "conversation-turn"
}
```

Resposta inicial:

```json
{
  "operation_id": "op_123",
  "status": "accepted",
  "model_id": "qwen-coder-next-80b-q4km",
  "requested_revision": "2026-12-01",
  "request_id": "req_123"
}
```

A resposta `accepted` não significa que o modelo está pronto.

Consulta:

```http
GET /v1/operations/op_123
```

Só é permitido iniciar inferência quando a operação estiver `succeeded` e o
registry confirmar a mesma identidade com `effective: true`.

### 3.4 Idempotência

A mesma chave de idempotência deve retornar a mesma operação lógica. O Cockpit
não pode iniciar duas ativações conflitantes para a mesma chave nem descarregar
um modelo enquanto houver requisições protegidas pelo runtime.

Uma falha ambígua de `POST /v1/model-activations` deve ser reconciliada pela
chave de idempotência antes de criar nova operação.

## 4. Inferência

### 4.1 O que inferência significa

Inferência é o processamento real de mensagens por um modelo ativo, com
identidade, telemetria e resposta verificáveis.

Não basta:

- aceitar um JSON;
- retornar `202`;
- colocar um job numa tabela;
- declarar que o provider suporta `chat_completion`.

É necessário que a requisição alcance o provider e que o resultado seja
associado ao modelo correto.

### 4.2 Fluxo operacional

```text
POST /v1/chat/completions
  -> autenticação
  -> validação do payload
  -> validação de model_id e revisão
  -> verificação de capabilities
  -> confirmação de modelo active/effective
  -> aquisição de recurso interno
  -> chamada do adapter do provider
  -> resposta ou stream
  -> telemetria
  -> release do recurso
```

O Harness não deve acessar diretamente `llama.cpp`, GPU, GGUF, PIDs, sockets ou
portas físicas. O Cockpit é o único componente autorizado a fazê-lo por meio do
adapter do provider.

### 4.3 Contrato mínimo

```http
POST /v1/chat/completions
Authorization: Bearer <token>
X-Request-ID: harness-turn-123
Idempotency-Key: harness-turn-123-attempt-1
```

O campo `model` deve conter o ID lógico do registry. Não deve conter:

- caminho de arquivo;
- nome de unit;
- PID;
- flag de GPU;
- URL arbitrária;
- configuração interna do provider.

A resposta deve informar, quando fornecido pelo provider:

- `request_id`;
- modelo solicitado;
- modelo efetivamente utilizado;
- revisão efetiva;
- tokens de entrada;
- tokens de saída;
- tokens de cache;
- latência;
- estado do streaming.

### 4.4 Timeouts ambíguos

Se a conexão cair depois que o provider pode ter aceitado a requisição, o
Cockpit não deve repetir automaticamente a inferência.

O comportamento deve ser:

1. marcar o resultado como `unknown` ou `ambiguous`;
2. consultar o estado por `request_id`, se o contrato suportar isso;
3. registrar o evento;
4. permitir retry explícito e identificado;
5. impedir duplicação silenciosa de resposta ou tool call.

## 5. Componentes necessários

### 5.1 `ModelRegistry`

Responsável por:

- catálogo de IDs e revisões;
- capabilities;
- context window;
- estado desejado e efetivo;
- validação de identidade;
- publicação de transições.

### 5.2 `RuntimeController`

Responsável por:

- iniciar, drenar e encerrar runtimes autorizados;
- serializar troca de modelo;
- monitorar readiness;
- evitar processos duplicados;
- executar rollback;
- não matar processos desconhecidos.

### 5.3 `ActivationOperationStore`

Responsável por persistir:

- `operation_id`;
- chave de idempotência;
- modelo e revisão solicitados;
- estado atual;
- progresso;
- erro estruturado;
- timestamps;
- resultado efetivo;
- operação de rollback relacionada.

### 5.4 `ProviderAdapter`

Interface mínima:

```python
class ProviderAdapter(Protocol):
    def readiness(self, model_id: str, revision: str) -> dict: ...
    def activate(self, model_id: str, revision: str) -> dict: ...
    def drain(self, model_id: str, revision: str) -> dict: ...
    def chat_completion(self, request: dict) -> dict: ...
```

O adapter deve esconder caminhos físicos e detalhes de processo da API.

### 5.5 `InferenceTelemetry`

Responsável por uma medição por chamada física, contendo:

- request ID;
- conversation/turn IDs quando fornecidos;
- modelo e revisão efetivos;
- provider;
- tokens conhecidos;
- latência;
- resultado;
- erro;
- indicação de streaming.

Valores não fornecidos pelo provider devem permanecer desconhecidos.

## 6. Critérios para declarar ativação implementada

Todos os itens devem ser verdadeiros:

- existe um provider real conectado;
- uma ativação consegue alterar o estado do runtime;
- readiness é verificado por chamada real;
- a identidade efetiva é confirmada;
- a operação é persistida;
- reinício não duplica ativação;
- falha possui estado terminal claro;
- rollback foi testado;
- modelo anterior não é interrompido indevidamente;
- testes cobrem sucesso, falha e recuperação.

## 7. Critérios para declarar inferência implementada

- existe `POST /v1/chat/completions` conectado a um adapter real;
- uma conversa simples retorna resposta real;
- tool calling é encaminhado corretamente;
- streaming funciona ou é explicitamente rejeitado;
- usage é registrado quando fornecido;
- modelo e revisão efetivos são auditáveis;
- contexto acima do limite é rejeitado;
- timeout ambíguo não duplica a chamada;
- provider indisponível gera erro estruturado;
- o Harness não acessa o provider diretamente;
- existe smoke test real, não apenas mock.

## 8. Riscos de declarar prontidão prematuramente

Declarar ativação ou inferência prontas sem provider real pode causar:

- respostas atribuídas ao modelo errado;
- troca de modelo apenas aparente;
- métricas falsas;
- jobs duplicados;
- tool calls repetidos;
- perda de respostas após timeout;
- sucesso sem evidência;
- fallback indevido para outro backend;
- divergência entre registry e runtime.

Por isso, mocks podem validar o contrato e o cliente, mas não podem ser usados
para declarar integração operacional verificada.

## 9. Plano de implementação

### Fase A — contrato e persistência

- versionar OpenAPI;
- criar schemas de ativação, operação e inferência;
- criar tabela de operações;
- persistir idempotência;
- padronizar erros;
- adicionar testes de contrato.

### Fase B — adapter e runtime

- implementar `ProviderAdapter` para o primeiro backend;
- implementar readiness real;
- implementar ativação e drain;
- persistir estados efetivos;
- implementar rollback;
- adicionar testes de concorrência e restart.

### Fase C — inferência

- adicionar `/v1/chat/completions`;
- validar modelo, revisão e capabilities;
- encaminhar tool calls;
- implementar streaming, se suportado;
- medir usage e latência;
- tratar timeout ambíguo.

### Fase D — integração com Harness

- trocar o gateway direto pelo cliente Cockpit;
- remover acesso a `8080` e providers físicos;
- validar ativação antes do turno;
- persistir operation IDs;
- testar troca entre turns;
- realizar smoke test real.

## 10. Estado de prontidão atual

Estado atual recomendado:

```text
REST foundation: IMPLEMENTED
Structured errors: IMPLEMENTED
Model catalog: PARTIAL
Model activation: NOT_IMPLEMENTED
Runtime supervision: NOT_IMPLEMENTED
Real inference gateway: NOT_IMPLEMENTED
Streaming: NOT_IMPLEMENTED
Effective identity: NOT_VERIFIED
Real integration: NOT_VERIFIED
```

Esse estado deve permanecer explícito até que existam provider real, evidências
de execução e testes de recuperação.
