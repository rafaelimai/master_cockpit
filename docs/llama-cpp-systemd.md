# llama.cpp via systemd

Instale `scripts/llama_cpp_launcher.py` em `/opt/master-cockpit/scripts/` e a
unidade `deploy/llama-cpp.service` em `/etc/systemd/system/llama-cpp.service`.
Ajuste `LLAMA_SERVER_BIN` e o caminho do launcher conforme a instalação local.
Antes do primeiro start, defina o modelo no ambiente do manager (`systemctl
set-environment LLAMA_MODEL_PATH=/models/default.gguf LLAMA_RUNTIME_ARGS=''`).

Depois:

```sh
sudo systemctl daemon-reload
sudo systemctl enable --now llama-cpp.service
```

O supervisor do Cockpit usa `systemctl set-environment` para atualizar
`LLAMA_MODEL_PATH` e `LLAMA_RUNTIME_ARGS`, e então reinicia a unidade. O launcher
lê essas variáveis e executa `llama-server` sem shell intermediário. A operação
só é marcada como concluída depois de `/health` e `/v1/models` confirmarem o ID
solicitado.
