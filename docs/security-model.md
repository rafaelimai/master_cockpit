# Modelo de segurança

## Princípios

- Bind em loopback por padrão.
- Nenhum endpoint executa shell arbitrário.
- Units, perfis, diretórios e providers usam allowlists.
- Privilégios mínimos; não depender de `sudo NOPASSWD` amplo.
- Tokens, chaves e segredos nunca entram em logs ou Git.

## Autenticação e autorização

O MVP usa um token local gerado na instalação, armazenado fora do repositório com permissões restritas. O banco armazena apenas uma representação não reversível do token. As operações usam escopos:

- `read`: hardware, serviços, modelos, jobs e artefatos;
- `operate`: ações em serviços e perfis;
- `submit`: submissão e cancelamento de jobs;
- `admin`: configuração e adoção de serviços.

O dashboard deve consumir a API e não pode contornar esses escopos. Ações mutáveis são auditadas com identidade, recurso, resultado e timestamps, sem registrar credenciais.

## Arquivos e artefatos

Todo caminho é resolvido sob uma raiz configurada e validado contra traversal e symlink escape. Downloads têm limite de tamanho, MIME verificado e nome fornecido pelo servidor. Arquivos temporários usam diretório próprio; o artefato só é publicado após validação, hash e `fsync` quando aplicável.

## Ownership

Um serviço pode ser `observed`, `adopted` ou `managed`. Apenas serviços `managed` podem ser alterados automaticamente. A adoção é explícita e registra a configuração anterior. Serviços externos e processos desconhecidos permanecem fora do controle destrutivo do Cockpit.

