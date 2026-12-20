# Conversor de YouTube

Site local para baixar um vídeo do YouTube em MP4 ou extrair o áudio em MP3.

**[Abrir o site público](https://youtube-conversor-f9z4.onrender.com/)** (hospedado no Render). O YouTube pode bloquear solicitações do endereço IP do servidor. Se isso acontecer, a versão local continua disponível.

No Windows, depois de instalar as dependências, dê dois cliques em `Abrir conversor.cmd` para iniciar o servidor e abrir o site. Se o navegador exibir um erro de conexão após desligar o computador, execute esse arquivo novamente.

Instale Python, Node.js e FFmpeg. Os comandos `node`, `ffmpeg` e `ffprobe` precisam estar no PATH. Na pasta deste projeto, execute:

```powershell
python -m pip install -U -r requirements.txt
python app.py
```

Abra [o conversor](http://127.0.0.1:8765), cole o link, escolha o formato e clique em **Converter e baixar**. O site roda no seu computador e aceita um vídeo por link.

## Publicação

O repositório inclui um Dockerfile e um Blueprint para implantar o servidor no Render. Crie um Web Service com runtime Docker apontando para este repositório. A versão hospedada aceita até duas conversões simultâneas, com vídeos de até 15 minutos e downloads de origem de até 150 MB. O YouTube pode restringir conversões a partir de servidores de hospedagem.

O GitHub Pages hospeda arquivos estáticos. O conversor necessita de um servidor Python com FFmpeg e Node.js para processar os vídeos.
