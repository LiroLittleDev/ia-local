![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.111+-009688?logo=fastapi&logoColor=white)
![Ollama](https://img.shields.io/badge/Ollama-Local_LLM-000000?logo=ollama&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green)

# 🤖 IA Local

Sistema completo de Inteligência Artificial que roda **100% localmente** na sua máquina, sem depender de APIs externas ou cloud. Combine chat geral, especialista em documentos (RAG), conversação por voz e **memória persistente com aprendizado automático** em uma única aplicação.

---

## 🧠 O que é este projeto

O **IA Local** é uma aplicação modular em Python que integra modelos de linguagem (LLMs) rodando localmente via [Ollama](https://ollama.ai) com funcionalidades de chat, análise de documentos, voz e **memória persistente**. Toda a inferência acontece na sua máquina — seus dados nunca saem do seu computador.

A arquitetura é baseada em módulos independentes (Chat, RAG, Voz, Memória) que compartilham serviços comuns (LLM, Embeddings, VectorStore, MemoryService). Um roteador central direciona as entradas ao módulo ativo, permitindo trocar de modo a qualquer momento.

A IA **aprende automaticamente** a cada conversa: extrai fatos sobre você, seus interesses, preferências e temas recorrentes, usando essas informações para personalizar respostas futuras. Quanto mais você usa, mais inteligente ela fica.

O projeto oferece três formas de interação: uma CLI interativa com menu, uma API REST com FastAPI, e uma interface web moderna em dark theme. Tudo funciona localmente sem necessidade de internet após a instalação inicial.

---

## 🏗️ Arquitetura

```
┌──────────────────────────────────────────────────────┐
│                    ENTRADA                            │
│   CLI (main.py) │ API (FastAPI) │ Interface Web       │
└────────┬─────────────┬──────────────┬────────────────┘
         │             │              │
         └─────────────┼──────────────┘
                       ▼
              ┌─────────────────┐
              │    AIRouter     │
              │  (roteador)     │
              └───┬───┬───┬────┘
                  │   │   │
        ┌─────────┘   │   └──────────┐
        ▼             ▼              ▼
  ┌──────────┐ ┌───────────┐ ┌───────────┐
  │   Chat   │ │    RAG    │ │   Voice   │
  │  Module  │ │  Module   │ │  Module   │
  └────┬─────┘ └──┬───┬───┘ └──┬───┬───┘
       │          │   │        │   │
       ▼          ▼   ▼        ▼   ▼
  ┌──────────┐ ┌────┐ ┌────┐ ┌──────┐ ┌─────┐
  │LLMService│ │Emb.│ │Vec.│ │Whisp.│ │ TTS │
  └────┬─────┘ └──┬─┘ └──┬─┘ └──────┘ └─────┘
       │          │      │
       └──────────┴──────┘
              ▼
       ┌──────────────┐
       │  Ollama API  │
       │ (localhost)   │
       └──────────────┘
              │
       ┌──────┴───────┐
       │ MemoryService│◄── LearningEngine
       │ (brain.json) │    (auto-extração)
       └──────────────┘
```

---

## ⚙️ Pré-requisitos

- **Python 3.11+**
- **Ollama** instalado e rodando — [https://ollama.ai](https://ollama.ai)
- **FFmpeg** instalado (necessário para o Whisper processar áudio) — [https://ffmpeg.org](https://ffmpeg.org)
- Modelos necessários:
  ```bash
  ollama pull llama3.2
  ollama pull nomic-embed-text
  ```

---

## 🚀 Instalação

1. **Clone o repositório**
   ```bash
   git clone <url-do-repositorio>
   cd ia-local
   ```

2. **Crie e ative o ambiente virtual**
   ```bash
   python -m venv .venv
   # Linux/macOS:
   source .venv/bin/activate
   # Windows:
   .venv\Scripts\activate
   ```

3. **Instale as dependências**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure o ambiente**
   ```bash
   cp .env.example .env
   ```

5. **(Opcional)** Edite o `.env` com suas preferências de modelo e parâmetros

6. **Verifique os modelos disponíveis**
   ```bash
   python scripts/check_models.py
   ```

---

## 🖥️ Como Usar

### Via Interface Web

1. Inicie a API:
   ```bash
   python main.py
   # Selecione opção 5 — Iniciar API
   ```
2. Abra `interface/index.html` no navegador
3. Aguarde o indicador na sidebar ficar **verde** (API Online)
4. Selecione o modo desejado e comece a conversar!

### Via CLI

```bash
python main.py
```
```
╔═══════════════════════════════╗
║      IA Local — Menu          ║
╠═══════════════════════════════╣
║ 1. Chat Geral                 ║
║ 2. Especialista (RAG)         ║
║ 3. Conversa por Voz           ║
║ 4. Indexar Documento          ║
║ 5. Iniciar API (FastAPI)      ║
║ 6. Status do Sistema          ║
║ 0. Sair                       ║
╚═══════════════════════════════╝
```
- Nos modos Chat e RAG, digite **"sair"** para voltar ao menu.

### Via API REST

```bash
# Iniciar o servidor
uvicorn app.api.server:app --reload --host 0.0.0.0 --port 8000

# Chat
curl -X POST http://localhost:8000/chat/message \
  -H "Content-Type: application/json" \
  -d '{"message": "Olá, como você funciona?", "session_id": "minha-sessao"}'

# RAG — Query
curl -X POST http://localhost:8000/rag/query \
  -H "Content-Type: application/json" \
  -d '{"question": "O que diz o capítulo 3?", "collection_name": "meu-doc"}'

# RAG — Upload e indexação
curl -X POST http://localhost:8000/rag/index \
  -F "file=@documento.pdf" \
  -F "collection_name=meu-doc"
```

---

## 📚 Modo RAG — Especialista em Documentos

O modo RAG (Retrieval-Augmented Generation) permite que a IA responda perguntas baseadas no conteúdo de documentos que você fornecer.

### Como funciona

1. **Preparar o documento** — Suporta PDF (até ~200 páginas funciona bem) e TXT
2. **Indexar via CLI:**
   ```bash
   python scripts/index_doc.py --file documento.pdf --collection manual-produto
   ```
3. **Ou via interface:** Upload na sidebar → informar nome da coleção
4. **Perguntar:** Faça perguntas objetivas sobre o conteúdo do documento
5. **Reindexar:** Se atualizar o documento, reindexe com o mesmo nome de coleção

### Dicas para boas perguntas
- Perguntas objetivas funcionam melhor: *"Qual o prazo de garantia?"*
- Evite perguntas muito amplas: *"Resuma tudo"* pode não funcionar bem
- Use nomes de coleções descritivos: `manual-produto-v2` em vez de `doc1`

---

## 🎙️ Modo Voz

### Requisitos
- Microfone funcional conectado ao computador
- FFmpeg instalado (para o Whisper)

### Como usar
1. Na CLI: selecione opção 3 → escolha gravar pelo microfone ou digitar texto
2. Na interface web: clique no ícone de microfone → fale → a IA transcreve e responde

### Limitações conhecidas
- A qualidade da transcrição depende do modelo Whisper (base/small/medium)
- TTS via pyttsx3 tem qualidade básica — veja seção de melhorias abaixo
- Pode não funcionar em ambientes sem interface gráfica (ex.: terminais SSH)

---

## 🧠 Memória Persistente e Aprendizado Automático

A IA Local possui um sistema de memória que permite que ela **aprenda e evolua** com o uso contínuo. Todas as informações ficam armazenadas localmente em `data/memory/brain.json`.

### Como funciona

1. **Extração automática** — A cada 5 mensagens (configurável), o LLM analisa a conversa e extrai:
   - **Fatos** sobre o usuário (nome, profissão, interesses)
   - **Preferências** de comunicação (estilo, idioma, nível técnico)
   - **Tópicos** discutidos com frequência
   - **Resumos** de conversas anteriores

2. **Injeção de contexto** — Ao iniciar cada conversa, as memórias relevantes são injetadas no system prompt, fazendo a IA "lembrar" de interações passadas

3. **Perfil progressivo** — O perfil do usuário é construído ao longo do tempo, personalizando as respostas cada vez mais

### Via Interface Web
- Na sidebar, a seção **🧠 Memória** mostra contadores de fatos, resumos e tópicos
- Clique em **"Ver detalhes"** para visualizar e gerenciar toda a memória
- Use **"⚡ Aprender agora"** para forçar o aprendizado da conversa atual

### Via API REST

```bash
# Ver estatísticas da memória
curl http://localhost:8000/memory/stats

# Listar fatos aprendidos
curl http://localhost:8000/memory/facts

# Adicionar fato manualmente
curl -X POST http://localhost:8000/memory/facts \
  -H "Content-Type: application/json" \
  -d '{"content": "O usuário é desenvolvedor Python", "category": "profissão"}'

# Ver perfil do usuário
curl http://localhost:8000/memory/profile

# Forçar aprendizado de uma sessão
curl -X POST http://localhost:8000/memory/learn \
  -H "Content-Type: application/json" \
  -d '{"session_id": "minha-sessao"}'

# Limpar toda a memória
curl -X DELETE http://localhost:8000/memory/all
```

### O que a IA aprende automaticamente
| Tipo | Exemplo | Uso |
|---|---|---|
| Nome | "Meu nome é Thiago" | Chamar pelo nome |
| Interesses | Conversas sobre Python, IA | Contextualizar respostas |
| Preferências | "Prefiro respostas curtas" | Adaptar estilo |
| Tópicos | Programação, machine learning | Priorizar assuntos |
| Resumos | "Conversa sobre deploy Docker" | Continuidade entre sessões |

---

## 🔧 Configuração Avançada (.env)

| Variável | Padrão | Opções | Impacto |
|---|---|---|---|
| `OLLAMA_BASE_URL` | `http://localhost:11434` | URL customizada | Conexão com o Ollama |
| `LLM_MODEL` | `llama3.2` | `gemma3`, `mistral`, `phi4-mini` | Qualidade vs velocidade |
| `EMBED_MODEL` | `nomic-embed-text` | `mxbai-embed-large` | Qualidade dos embeddings |
| `CHUNK_SIZE` | `800` | `400`–`1600` | Precisão do RAG |
| `CHUNK_OVERLAP` | `100` | `50`–`200` | Contexto entre chunks |
| `RETRIEVER_K` | `4` | `2`–`8` | Qtd de chunks retornados |
| `VECTORDB_PATH` | `./data/vectordb` | Qualquer caminho local | Local do banco vetorial |
| `DOCS_PATH` | `./data/docs` | Qualquer caminho local | Local dos documentos |
| `WHISPER_MODEL` | `base` | `tiny`, `small`, `medium`, `large` | Precisão da transcrição vs RAM |
| `WHISPER_LANGUAGE` | `pt` | `en`, `es`, `fr`, etc. | Idioma da transcrição |
| `TTS_RATE` | `160` | `100`–`250` | Velocidade da fala |
| `API_HOST` | `0.0.0.0` | `127.0.0.1` | Acesso à API (local vs rede) |
| `API_PORT` | `8000` | Qualquer porta livre | Porta da API |
| `MEMORY_ENABLED` | `true` | `true`, `false` | Ativar/desativar memória |
| `MEMORY_PATH` | `./data/memory` | Qualquer caminho local | Local do arquivo de memória |
| `MEMORY_AUTO_LEARN` | `true` | `true`, `false` | Aprendizado automático |
| `MEMORY_LEARN_INTERVAL` | `5` | `3`–`20` | Mensagens entre cada aprendizado |
| `MEMORY_MAX_CONTEXT` | `10` | `5`–`20` | Fatos injetados no prompt |

---

## 🧪 Testes

```bash
# Rodar todos os testes
pytest tests/ -v

# Rodar testes de um módulo específico
pytest tests/test_chat.py -v
pytest tests/test_rag.py -v
pytest tests/test_voice.py -v
```

Todos os testes usam mocks — **não é necessário** ter o Ollama rodando para rodar os testes.

---

## 📈 Como Treinar e Melhorar com o Tempo

### Melhorar o RAG
- **Ajustar CHUNK_SIZE:** documentos técnicos densos → `400`–`600`, textos longos → `800`–`1200`
- **Ajustar RETRIEVER_K:** mais contexto → `K=6-8`, respostas mais focadas → `K=2-3`
- Reindexar após editar o documento fonte
- Usar nomes de coleções descritivos: `manual-produto-v2` em vez de `doc1`

### Trocar o Modelo Principal
Modelos recomendados por caso de uso:
| Caso de Uso | Modelo | Observação |
|---|---|---|
| PT-BR melhor | `aya-23` ou `sabia-3` | Quando disponível no Ollama |
| Código | `deepseek-coder-v2` ou `codestral` | Otimizado para programação |
| Velocidade | `phi4-mini` ou `gemma3:4b` | Menor uso de RAM |
| Qualidade máxima | `llama3.3:70b` | Requer 48GB+ VRAM |

Como trocar: edite `LLM_MODEL` no `.env` e reinicie o sistema.

### Melhorar o Modelo de Voz
- Whisper `small` oferece melhor precisão em PT-BR que `base`
- Para TTS mais natural, substitua pyttsx3 por **edge-tts** (Microsoft Neural):
  ```bash
  pip install edge-tts
  ```
  E ajuste `app/modules/voice.py`

### Adicionar Novos Módulos

Siga o padrão `BaseModule`:

```python
# app/modules/meu_modulo.py
from app.modules.base_module import BaseModule

class MeuModulo(BaseModule):
    @property
    def name(self) -> str:
        return "meu_modulo"

    def processar(self, entrada: str, **kwargs) -> str:
        # sua lógica aqui
        return resultado
```

Depois registre no `router.py` e crie a rota em `api/routes/`.

---

## 🗺️ Roadmap

| Fase | Funcionalidade | Status |
|---|---|---|
| 1 | Chat geral + RAG + Voz | ✅ Incluído |
| 1 | Memória persistente + Aprendizado automático | ✅ Incluído |
| 2 | Busca na web (DuckDuckGo) | 🔜 Planejado |
| 2 | Análise de imagens (LLaVA) | 🔜 Planejado |
| 3 | Agentes autônomos (LangGraph) | 🔜 Futuro |
| 3 | Integração com Node.js/React | 🔜 Futuro |

---

## ❗ Troubleshooting

| Erro | Causa | Solução |
|---|---|---|
| `Connection refused` | Ollama não está rodando | `ollama serve` |
| `Model not found` | Modelo não baixado | `ollama pull nome-do-modelo` |
| Erro no Whisper/FFmpeg | FFmpeg não instalado | Instale FFmpeg: [ffmpeg.org](https://ffmpeg.org) |
| ChromaDB corrompido | Banco vetorial com erro | `python scripts/reset_db.py` |
| `sounddevice` não encontrado | Dependência de áudio | `pip install sounddevice` |
| API não responde | Porta em uso ou não iniciada | Verifique se a API está rodando na porta configurada |

---

## 📁 Estrutura do Projeto

```
ia-local/
├── main.py                     # CLI interativa com menu
├── requirements.txt            # Dependências Python
├── .env.example                # Variáveis de ambiente (modelo)
├── .gitignore                  # Arquivos ignorados pelo Git
├── README.md                   # Este arquivo
├── app/
│   ├── __init__.py             # Exporta AIRouter
│   ├── router.py               # Roteador central entre módulos
│   ├── config.py               # Configurações via pydantic-settings
│   ├── modules/
│   │   ├── __init__.py         # Exporta módulos
│   │   ├── base_module.py      # Classe abstrata base
│   │   ├── chat.py             # Módulo de chat geral
│   │   ├── rag.py              # Módulo RAG (documentos)
│   │   ├── voice.py            # Módulo de voz (Whisper + TTS)
│   │   └── memory.py           # Motor de aprendizado automático
│   ├── api/
│   │   ├── __init__.py         # Exporta app FastAPI
│   │   ├── server.py           # Configuração FastAPI + CORS
│   │   └── routes/
│   │       ├── __init__.py
│   │       ├── chat.py         # Rotas /chat/*
│   │       ├── rag.py          # Rotas /rag/*
│   │       ├── voice.py        # Rotas /voice/*
│   │       └── memory.py       # Rotas /memory/*
│   ├── services/
│   │   ├── __init__.py         # Exporta serviços
│   │   ├── llm_service.py      # Comunicação com Ollama (chat/generate)
│   │   ├── embeddings.py       # Geração de embeddings
│   │   ├── vectorstore.py      # Gerenciamento ChromaDB
│   │   └── memory.py           # Memória persistente (brain.json)
│   └── utils/
│       ├── __init__.py         # Exporta utilitários
│       ├── file_handler.py     # Carregamento de PDF/TXT
│       ├── text_splitter.py    # Divisão de textos em chunks
│       └── logger.py           # Configuração de logging
├── data/
│   ├── docs/.gitkeep           # Documentos para o RAG
│   ├── vectordb/.gitkeep       # Banco vetorial ChromaDB
│   ├── audio/.gitkeep          # Arquivos de áudio
│   └── memory/brain.json       # Memória persistente da IA
├── models/
│   └── .gitkeep                # Modelos locais (Whisper cache)
├── tests/
│   ├── __init__.py
│   ├── test_chat.py            # Testes do módulo Chat
│   ├── test_rag.py             # Testes do módulo RAG
│   └── test_voice.py           # Testes do módulo Voice
├── scripts/
│   ├── index_doc.py            # CLI para indexar documentos
│   ├── reset_db.py             # Apagar banco vetorial
│   └── check_models.py         # Verificar modelos do Ollama
└── interface/
    ├── index.html              # Interface web (abrir no navegador)
    ├── style.css               # Estilos dark theme
    └── app.js                  # Lógica JS da interface
```

---

## 📄 Licença

Este projeto está licenciado sob a **MIT License**.

```
MIT License

Copyright (c) 2024

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
