# Máquinas de estado

## Jobs

```text
QUEUED -> WAITING_RESOURCES -> STARTING -> RUNNING
RUNNING -> SUCCEEDED | FAILED | CANCEL_REQUESTED
CANCEL_REQUESTED -> CANCELLED | RUNNING | UNKNOWN
STARTING -> FAILED | UNKNOWN
```

`UNKNOWN` exige reconciliação com o backend. Um retry só é permitido quando a operação for comprovadamente segura ou o backend confirmar que não foi criada.

## Operações de serviço e perfil

```text
PENDING -> DRAINING -> APPLYING -> VERIFYING -> SUCCEEDED
APPLYING -> ROLLING_BACK -> SUCCEEDED | DEGRADED
VERIFYING -> ROLLING_BACK -> SUCCEEDED | DEGRADED
qualquer estado ativo -> FAILED quando não houver mudança parcial
```

`DEGRADED` significa que a configuração anterior não pôde ser restaurada ou que o estado observado diverge da intenção. O Cockpit não declara sucesso antes de readiness.

## Leases

Uma lease possui `owner_id`, recurso, expiração, heartbeat e fencing token. A expiração impede novas admissões, mas não libera automaticamente um recurso cujo backend ainda esteja ativo. O worker deve reconciliar o backend e registrar a decisão.

## Reinício do worker

Após reiniciar, o worker deve:

1. adquirir o lock de worker;
2. carregar operações e jobs não terminais;
3. consultar backends quando houver `backend_id`;
4. marcar como `UNKNOWN` o que não puder ser verificado;
5. retomar somente transições idempotentes;
6. registrar a reconciliação antes de aceitar novas operações conflitantes.

Cada estado mutável deve possuir timestamps de entrada, último heartbeat, erro estruturado e contagem de tentativas.

