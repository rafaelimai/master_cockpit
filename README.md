# Master Cockpit

Plano de controle local para workloads de IA em homelab.

## Preparação no Linux

```bash
./scripts/linux/setup_cockpit.sh
./scripts/linux/start_cockpit.sh
```

Verifique o serviço com `./scripts/linux/status_cockpit.sh` e desligue-o com `./scripts/linux/stop_cockpit.sh`.

O v0.1 é somente observabilidade: expõe inventário básico, health checks e uma API read-only. Ele não inicia, para ou altera llama.cpp, ComfyUI ou DreamVerse.

