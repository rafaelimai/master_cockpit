# Limites do MVP

## v0.1 — somente observabilidade e acesso

Incluído:

- inventário configurável de hardware e serviços;
- telemetria com valores `unknown` quando indisponíveis;
- health checks e distinção entre processo ativo e endpoint pronto;
- dashboard read-only;
- configuração de exemplo validada;
- scripts de start, stop, status e túnel;
- API de leitura e documentação OpenAPI básica;
- testes mockados de coleta, readiness, autenticação e conflito de portas.

Explicitamente fora:

- iniciar, parar ou reiniciar serviços;
- ativação de modelos e perfis;
- scheduler de jobs;
- leases operacionais;
- geração real no ComfyUI ou llama.cpp;
- Samba;
- integração Qwen Harness ou DreamVerse;
- alteração de instalações existentes.

## Critério de saída

O v0.1 só termina quando o painel exibe estado observável com timestamp, diferencia indisponibilidade de métrica desconhecida, não expõe segredos, e os scripts são idempotentes e reportam códigos de saída úteis.

## Evolução

Cada versão posterior deve adicionar uma capacidade operacional completa, incluindo testes de falha e recuperação. Botões sem implementação funcional não devem ser expostos na interface.

