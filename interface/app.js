// ─── Config ───────────────────────────────────────
const API_BASE = "http://localhost:8000";
const LOG_PREFIX = "[IA-Local]";

let currentMode = "chat";
let activeCollection = "";
let mediaRecorder = null;
let isRecording = false;
let pendingFile = null; // file selected via attach button

function log(area, msg, data) {
    const ts = new Date().toLocaleTimeString();
    if (data !== undefined) {
        console.log(`${LOG_PREFIX} [${ts}] [${area}]`, msg, data);
    } else {
        console.log(`${LOG_PREFIX} [${ts}] [${area}]`, msg);
    }
}
function logError(area, msg, err) {
    const ts = new Date().toLocaleTimeString();
    console.error(`${LOG_PREFIX} [${ts}] [${area}] ERROR:`, msg, err);
}

// ─── Conversation Management ─────────────────────
let conversations = JSON.parse(localStorage.getItem("ia_conversations") || "[]");
let activeSessionId = null;
log("Init", `${conversations.length} conversas carregadas do localStorage`);

function generateId() {
    return crypto.randomUUID ? crypto.randomUUID() : "xxxx-xxxx-xxxx-xxxx".replace(/x/g, () => Math.floor(Math.random() * 16).toString(16));
}

function saveConversations() {
    localStorage.setItem("ia_conversations", JSON.stringify(conversations));
}

function getActiveConv() {
    return conversations.find(c => c.id === activeSessionId);
}

function createNewConversation(opts = {}) {
    const conv = {
        id: generateId(),
        title: opts.title || "Nova conversa",
        messages: [],
        mode: opts.mode || "chat",
        collection: opts.collection || "",
        createdAt: Date.now(),
    };
    conversations.unshift(conv);
    saveConversations();
    log("Conv", "Nova conversa criada", { id: conv.id, mode: conv.mode, collection: conv.collection });
    switchConversation(conv.id);
    return conv;
}

function switchConversation(id) {
    activeSessionId = id;
    localStorage.setItem("ia_active_session", id);

    const conv = getActiveConv();
    if (conv) {
        setMode(conv.mode || "chat", false);
        if (conv.collection) {
            activeCollection = conv.collection;
        }
        log("Conv", `Trocou para conversa "${conv.title}"`, { id, mode: conv.mode, collection: conv.collection });
    }

    clearAttachment();
    renderConversations();
    renderMessages();
    updatePlaceholder();
    messageInput.focus();
}

function deleteConversation(id, ev) {
    if (ev) ev.stopPropagation();
    const conv = conversations.find(c => c.id === id);
    log("Conv", `Deletando conversa "${conv?.title}"`, { id });

    // Auto-learn before deleting if conv has enough messages
    if (conv && conv.messages.length >= 4) {
        const messages = conv.messages
            .filter(m => !m.isError)
            .map(m => ({ role: m.role === "ai" ? "assistant" : m.role, content: m.content }));
        fetch(`${API_BASE}/memory/learn`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ session_id: id, messages }),
        }).catch(() => {});
        log("Conv", "Aprendizado automático antes de deletar");
    }

    conversations = conversations.filter(c => c.id !== id);
    saveConversations();
    fetch(`${API_BASE}/chat/history/${id}`, { method: "DELETE" }).catch(() => {});
    if (activeSessionId === id) {
        if (conversations.length > 0) {
            switchConversation(conversations[0].id);
        } else {
            createNewConversation();
        }
    } else {
        renderConversations();
    }
}

function renderConversations() {
    conversationsList.innerHTML = "";
    conversations.forEach(conv => {
        const li = document.createElement("li");
        li.className = `conv-item${conv.id === activeSessionId ? " active" : ""}`;
        const icon = conv.mode === "rag" ? "📚" : conv.mode === "voice" ? "🎙️" : conv.mode === "web" ? "🌐" : "💬";
        const msgCount = conv.messages.filter(m => m.role === "user").length;
        li.innerHTML = `
            <span class="conv-item-icon">${icon}</span>
            <span class="conv-item-title">${escapeHtml(conv.title)}</span>
            <span class="conv-item-count">${msgCount}</span>
            <button class="conv-item-delete" title="Apagar">✕</button>
        `;
        li.addEventListener("click", () => switchConversation(conv.id));
        li.querySelector(".conv-item-delete").addEventListener("click", (e) => deleteConversation(conv.id, e));
        conversationsList.appendChild(li);
    });
}

function autoTitle(conv) {
    if (conv.title !== "Nova conversa") return;
    const firstUser = conv.messages.find(m => m.role === "user");
    if (firstUser) {
        conv.title = firstUser.content.substring(0, 50) + (firstUser.content.length > 50 ? "..." : "");
        saveConversations();
        renderConversations();
    }
}

function escapeHtml(text) {
    const d = document.createElement("div");
    d.textContent = text;
    return d.innerHTML;
}

// ─── DOM Elements ─────────────────────────────────
const messagesEl = document.getElementById("messages");
const messageInput = document.getElementById("messageInput");
const sendBtn = document.getElementById("sendBtn");
const micBtn = document.getElementById("micBtn");
const clearBtn = document.getElementById("clearBtn");
const newChatBtn = document.getElementById("newChatBtn");
const statusIndicator = document.getElementById("statusIndicator");
const headerMode = document.getElementById("headerMode");
const headerModel = document.getElementById("headerModel");
const ragSection = document.getElementById("ragSection");
const collectionsList = document.getElementById("collectionsList");
const fileUpload = document.getElementById("fileUpload");
const attachBtn = document.getElementById("attachBtn");
const attachedFileEl = document.getElementById("attachedFile");
const attachedFileNameEl = document.getElementById("attachedFileName");
const removeAttachmentBtn = document.getElementById("removeAttachment");
const hamburger = document.getElementById("hamburger");
const sidebar = document.getElementById("sidebar");
const sidebarOverlay = document.getElementById("sidebarOverlay");
const conversationsList = document.getElementById("conversationsList");

// Modal elements
const collectionModal = document.getElementById("collectionModal");
const modalCollectionName = document.getElementById("modalCollectionName");
const modalFileName = document.getElementById("modalFileName");
const modalCancel = document.getElementById("modalCancel");
const modalConfirm = document.getElementById("modalConfirm");
const modalProgress = document.getElementById("modalProgress");
const modalProgressBar = document.getElementById("modalProgressBar");
const modalStatus = document.getElementById("modalStatus");

const MODE_LABELS = { chat: "Chat Geral", rag: "Especialista (RAG)", voice: "Conversa por Voz", web: "Busca na Web 🌐" };

// ─── Mode Switching ───────────────────────────────
function setMode(mode, updateConv = true) {
    currentMode = mode;
    document.querySelectorAll(".mode-btn").forEach(b => {
        b.classList.toggle("active", b.dataset.mode === mode);
    });
    headerMode.textContent = MODE_LABELS[mode];
    ragSection.style.display = mode === "rag" ? "flex" : "none";
    updatePlaceholder();

    if (updateConv) {
        const conv = getActiveConv();
        if (conv && conv.messages.length > 0 && conv.mode !== mode) {
            // Conversa já tem mensagens → cria nova no modo selecionado (como ChatGPT)
            log("Mode", `Conversa ativa tem mensagens, criando nova em modo "${mode}"`);
            createNewConversation({ mode });
            return;
        }
        if (conv) {
            conv.mode = mode;
            saveConversations();
            renderConversations();
            renderMessages();
        }
    }
    log("Mode", `Modo alterado para "${mode}"`);
}

function updatePlaceholder() {
    const placeholders = {
        chat: "Digite sua mensagem...",
        rag: activeCollection ? `Pergunte sobre "${activeCollection}"...` : "Selecione um documento ou anexe um arquivo...",
        voice: "Digite ou clique no 🎙️ para gravar...",
        web: "Pesquise qualquer coisa na internet..."
    };
    messageInput.placeholder = placeholders[currentMode] || placeholders.chat;
}

// ─── API Status ───────────────────────────────────
async function checkApiStatus() {
    const dot = statusIndicator.querySelector(".status-dot");
    const text = statusIndicator.querySelector(".status-text");
    try {
        const res = await fetch(`${API_BASE}/health`, { signal: AbortSignal.timeout(3000) });
        if (res.ok) {
            dot.className = "status-dot online";
            text.textContent = "API Online";
            return;
        }
    } catch (_) { /* offline */ }
    dot.className = "status-dot offline";
    text.textContent = "API Offline";
}

setInterval(checkApiStatus, 15000);

// ─── Attachment (Attach file from input bar) ──────
function showAttachment(file) {
    pendingFile = file;
    attachedFileNameEl.textContent = file.name;
    attachedFileEl.style.display = "flex";
    attachBtn.classList.add("has-file");
    log("Attach", `Arquivo selecionado: "${file.name}" (${(file.size / 1024).toFixed(1)} KB)`);
}

function clearAttachment() {
    pendingFile = null;
    attachedFileEl.style.display = "none";
    attachBtn.classList.remove("has-file");
    fileUpload.value = "";
}

function openCollectionModal() {
    if (!pendingFile) return;
    modalFileName.textContent = `Arquivo: ${pendingFile.name} (${(pendingFile.size / 1024).toFixed(1)} KB)`;
    modalCollectionName.value = pendingFile.name
        .replace(/\.[^.]+$/, "")
        .replace(/[^a-zA-Z0-9_-]/g, "-")
        .replace(/-{2,}/g, "-")
        .replace(/^-+|-+$/g, "")
        .toLowerCase()
        || "documento";
    modalStatus.textContent = "";
    modalProgress.style.display = "none";
    modalConfirm.disabled = false;
    collectionModal.style.display = "flex";
    modalCollectionName.focus();
    log("Modal", "Modal de coleção aberto");
}

function closeCollectionModal() {
    collectionModal.style.display = "none";
    log("Modal", "Modal de coleção fechado");
}

async function confirmUpload() {
    const col = modalCollectionName.value.trim();
    if (!col) {
        modalStatus.textContent = "❌ Informe um nome para a coleção.";
        modalStatus.style.color = "var(--red)";
        return;
    }
    if (!pendingFile) {
        modalStatus.textContent = "❌ Nenhum arquivo selecionado.";
        modalStatus.style.color = "var(--red)";
        return;
    }

    modalConfirm.disabled = true;
    modalStatus.textContent = `Enviando "${pendingFile.name}"...`;
    modalStatus.style.color = "var(--muted)";
    modalProgress.style.display = "block";
    modalProgressBar.style.width = "30%";

    const formData = new FormData();
    formData.append("file", pendingFile);
    formData.append("collection_name", col);

    log("Upload", `Iniciando upload: "${pendingFile.name}" → coleção "${col}"`);

    try {
        modalProgressBar.style.width = "60%";
        const res = await fetch(`${API_BASE}/rag/index`, { method: "POST", body: formData });
        modalProgressBar.style.width = "90%";
        const data = await res.json();
        log("Upload", "Resposta do servidor:", data);

        if (data.status === "ok") {
            modalProgressBar.style.width = "100%";
            modalStatus.textContent = `✅ ${data.chunks} chunks indexados com sucesso!`;
            modalStatus.style.color = "var(--green)";

            loadCollections();
            clearAttachment();

            // After a short delay close modal and create the RAG conversation
            setTimeout(() => {
                closeCollectionModal();
                createNewConversation({
                    title: `📚 ${col}`,
                    mode: "rag",
                    collection: col,
                });
                log("Upload", `Conversa RAG criada para coleção "${col}"`);
            }, 1200);
        } else {
            const errMsg = data.mensagem || data.detail || "Erro desconhecido";
            modalStatus.textContent = `❌ ${errMsg}`;
            modalStatus.style.color = "var(--red)";
            modalConfirm.disabled = false;
            logError("Upload", "Falha na indexação:", errMsg);
        }
    } catch (err) {
        modalStatus.textContent = `❌ Erro de conexão: ${err.message}`;
        modalStatus.style.color = "var(--red)";
        modalConfirm.disabled = false;
        logError("Upload", "Erro de rede no upload:", err);
    }

    setTimeout(() => {
        modalProgress.style.display = "none";
        modalProgressBar.style.width = "0%";
    }, 2000);
}

// ─── Messages ─────────────────────────────────────
function addMessage(text, role, save = true) {
    if (save) {
        const conv = getActiveConv();
        if (conv) {
            conv.messages.push({ role, content: text });
            saveConversations();
            if (role === "user") autoTitle(conv);
            renderConversations();
        }
    }

    const msg = document.createElement("div");
    msg.className = `message ${role}`;
    const avatar = document.createElement("div");
    avatar.className = "avatar";
    avatar.textContent = role === "user" ? "Eu" : "IA";
    const bubble = document.createElement("div");
    bubble.className = "bubble";
    bubble.innerHTML = text.replace(/\n/g, "<br>");
    msg.appendChild(avatar);
    msg.appendChild(bubble);
    messagesEl.appendChild(msg);
    messagesEl.scrollTop = messagesEl.scrollHeight;
}

function renderMessages() {
    messagesEl.innerHTML = "";
    const conv = getActiveConv();

    // Update header based on conversation context
    updateHeaderContext(conv);

    if (!conv) {
        addMessage("Olá! Sou sua IA local. Clique em 📎 para anexar um documento ou simplesmente digite sua mensagem.", "ai", false);
        addSuggestions(["O que você pode fazer?", "Me ajude a escrever um texto", "Explique um conceito"]);
        return;
    }
    if (conv.messages.length === 0) {
        if (conv.mode === "rag" && conv.collection) {
            addMessage(`📚 Sou uma IA especializada no documento "${escapeHtml(conv.collection)}".\nPergunte qualquer coisa sobre o conteúdo indexado e eu respondo com base no arquivo!`, "ai", false);
            addSuggestions(["Resuma o documento", "Quais são os pontos principais?", "Do que se trata este arquivo?"]);
        } else if (conv.mode === "web") {
            addMessage("🌐 Modo Busca na Web ativo!\nDigite qualquer pergunta e eu buscarei na internet, sintetizarei as informações e guardarei os aprendizados na memória para uso futuro.", "ai", false);
            addSuggestions(["Últimas notícias sobre IA", "O que é computação quântica?", "Tendências de tecnologia 2026"]);
        } else if (conv.mode === "voice") {
            addMessage("🎙️ Modo Voz ativo!\nClique no microfone para gravar sua pergunta ou digite normalmente.", "ai", false);
        } else {
            addMessage("Olá! Sou sua IA local. Digite sua mensagem ou clique em 📎 para anexar um documento.", "ai", false);
            addSuggestions(["O que você pode fazer?", "Me ajude a programar", "Crie uma lista de tarefas"]);
        }
        return;
    }
    if (conv.mode === "rag" && conv.collection) {
        const header = document.createElement("div");
        header.className = "message ai";
        header.innerHTML = `<div class="avatar">IA</div><div class="bubble">📚 Especialista no documento: <strong>${escapeHtml(conv.collection)}</strong></div>`;
        messagesEl.appendChild(header);
    }
    conv.messages.forEach(m => {
        if (m.isError) {
            addErrorMessage(m.content, m.originalMessage);
        } else {
            addMessage(m.content, m.role, false);
        }
    });
}

function updateHeaderContext(conv) {
    if (!conv) {
        headerMode.textContent = MODE_LABELS["chat"];
        headerModel.textContent = "llama3.2";
        return;
    }
    const modeIcons = { chat: "💬", rag: "📚", voice: "🎙️", web: "🌐" };
    const icon = modeIcons[conv.mode] || "💬";
    if (conv.mode === "rag" && conv.collection) {
        headerMode.textContent = `${icon} ${conv.collection}`;
        headerModel.textContent = "RAG + llama3.2";
    } else if (conv.mode === "web") {
        headerMode.textContent = `${icon} Busca na Web`;
        headerModel.textContent = "Web + llama3.2";
    } else if (conv.mode === "voice") {
        headerMode.textContent = `${icon} Conversa por Voz`;
        headerModel.textContent = "llama3.2";
    } else {
        headerMode.textContent = `${icon} ${MODE_LABELS[conv.mode] || "Chat Geral"}`;
        headerModel.textContent = "llama3.2";
    }
}

function addSuggestions(suggestions) {
    const container = document.createElement("div");
    container.className = "suggestions";
    suggestions.forEach(text => {
        const chip = document.createElement("button");
        chip.className = "suggestion-chip";
        chip.textContent = text;
        chip.addEventListener("click", () => {
            container.remove();
            sendMessage(text);
        });
        container.appendChild(chip);
    });
    messagesEl.appendChild(container);
    messagesEl.scrollTop = messagesEl.scrollHeight;
}

function showTyping() {
    const el = document.createElement("div");
    el.className = "message ai";
    el.id = "typingIndicator";
    el.innerHTML = '<div class="avatar">IA</div><div class="bubble typing"><span></span><span></span><span></span></div>';
    messagesEl.appendChild(el);
    messagesEl.scrollTop = messagesEl.scrollHeight;
}

function hideTyping() {
    const el = document.getElementById("typingIndicator");
    if (el) el.remove();
}

// ─── Send Message ─────────────────────────────────
async function sendMessage(text) {
    if (!text.trim()) return;
    if (!activeSessionId) createNewConversation();

    const conv = getActiveConv();

    // If file is attached (non-RAG mode), read content and prepend to message
    let finalText = text;
    if (pendingFile && conv && conv.mode !== "rag") {
        try {
            const fileContent = await pendingFile.text();
            const truncated = fileContent.substring(0, 8000);
            finalText = `[Arquivo anexado: ${pendingFile.name}]\n\n${truncated}${fileContent.length > 8000 ? "\n\n...(conteúdo truncado)" : ""}\n\n---\n\n${text}`;
            log("Send", `Arquivo "${pendingFile.name}" incluído na mensagem (${truncated.length} chars)`);
        } catch (err) {
            logError("Send", "Erro ao ler arquivo anexado:", err);
        }
        clearAttachment();
    }

    addMessage(text, "user"); // show original text to user
    messageInput.value = "";
    showTyping();

    log("Send", `Enviando mensagem (mode=${conv?.mode}, collection=${conv?.collection || "none"}): "${finalText.substring(0, 80)}..."`);

    try {
        let data;
        let answer;
        if (conv && conv.mode === "rag" && conv.collection) {
            log("Send", `→ RAG query na coleção "${conv.collection}"`);
            const res = await fetch(`${API_BASE}/rag/query`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ question: finalText, collection_name: conv.collection }),
            });
            if (!res.ok) throw new Error(`Erro HTTP ${res.status}`);
            data = await res.json();
            answer = data.answer || data.response || data.detail;
            log("Send", "← Resposta RAG recebida", { answer_length: answer?.length });
        } else if (conv && conv.mode === "web") {
            log("Send", `→ Busca web: "${finalText.substring(0, 60)}"`);
            const res = await fetch(`${API_BASE}/web/search`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ query: finalText, max_results: 5, save_to_memory: true }),
            });
            if (!res.ok) throw new Error(`Erro HTTP ${res.status}`);
            data = await res.json();
            answer = data.answer || data.response || data.detail;
            log("Send", "← Resposta web recebida", { answer_length: answer?.length });
        } else {
            log("Send", `→ Chat geral (session=${activeSessionId})`);
            const res = await fetch(`${API_BASE}/chat/message`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ message: finalText, session_id: activeSessionId }),
            });
            if (!res.ok) throw new Error(`Erro HTTP ${res.status}`);
            data = await res.json();
            answer = data.response || data.answer || data.detail;
            log("Send", "← Resposta chat recebida", { response_length: answer?.length });
        }

        hideTyping();

        // Detect error responses from the API
        if (!answer || answer.startsWith("Erro") || answer.includes("Não foi possível")) {
            addErrorMessage(answer || "Resposta vazia da API", text);
        } else {
            addMessage(answer, "ai");
        }
    } catch (err) {
        hideTyping();
        logError("Send", "Erro ao enviar mensagem:", err);
        addErrorMessage(`Erro ao conectar com a API: ${err.message}`, text);
    }
}

function addErrorMessage(errorText, originalMessage) {
    const conv = getActiveConv();
    if (conv) {
        conv.messages.push({ role: "ai", content: errorText, isError: true, originalMessage });
        saveConversations();
    }

    const msg = document.createElement("div");
    msg.className = "message ai error-message";
    const avatar = document.createElement("div");
    avatar.className = "avatar error-avatar";
    avatar.textContent = "⚠️";
    const bubble = document.createElement("div");
    bubble.className = "bubble error-bubble";
    bubble.innerHTML = `
        <span>${escapeHtml(errorText)}</span>
        <button class="retry-btn" title="Reenviar mensagem">
            <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M1 4v6h6"/><path d="M3.51 15a9 9 0 1 0 2.13-9.36L1 10"/>
            </svg>
            Reenviar
        </button>
    `;
    bubble.querySelector(".retry-btn").addEventListener("click", () => {
        // Remove erro e mensagem do user do array
        if (conv) {
            // Remove last error and its user message
            const errIdx = conv.messages.findIndex(m => m.isError && m.originalMessage === originalMessage);
            if (errIdx > -1) conv.messages.splice(errIdx, 1);
            const userIdx = conv.messages.length - 1;
            if (userIdx >= 0 && conv.messages[userIdx]?.role === "user") {
                conv.messages.splice(userIdx, 1);
            }
            saveConversations();
        }
        msg.remove();
        // Remove the user message bubble too
        const lastUserBubble = messagesEl.querySelector(".message.user:last-of-type");
        if (lastUserBubble) lastUserBubble.remove();
        sendMessage(originalMessage);
    });
    msg.appendChild(avatar);
    msg.appendChild(bubble);
    messagesEl.appendChild(msg);
    messagesEl.scrollTop = messagesEl.scrollHeight;
}

// ─── Collections ──────────────────────────────────
async function loadCollections() {
    try {
        const res = await fetch(`${API_BASE}/rag/collections`);
        const data = await res.json();
        log("Collections", "Coleções carregadas:", data.collections);
        collectionsList.innerHTML = "";
        (data.collections || []).forEach(name => {
            const li = document.createElement("li");
            li.textContent = name;
            if (name === activeCollection) li.classList.add("active");
            li.addEventListener("click", () => {
                activeCollection = name;
                document.querySelectorAll(".collections-list li").forEach(el => el.classList.remove("active"));
                li.classList.add("active");
                updatePlaceholder();

                // Switch to existing RAG conversation or create one
                const existing = conversations.find(c => c.mode === "rag" && c.collection === name);
                if (existing) {
                    switchConversation(existing.id);
                } else {
                    createNewConversation({ title: `📚 ${name}`, mode: "rag", collection: name });
                }
            });
            collectionsList.appendChild(li);
        });
    } catch (err) {
        logError("Collections", "Erro ao carregar coleções:", err);
    }
}

// ─── Voice Recording ──────────────────────────────
async function recordVoice() {
    if (isRecording) {
        mediaRecorder.stop();
        log("Voice", "Gravação parada");
        return;
    }

    try {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        mediaRecorder = new MediaRecorder(stream);
        const chunks = [];

        mediaRecorder.ondataavailable = (e) => chunks.push(e.data);

        mediaRecorder.onstop = async () => {
            isRecording = false;
            micBtn.classList.remove("recording");
            stream.getTracks().forEach(t => t.stop());

            const blob = new Blob(chunks, { type: "audio/wav" });
            log("Voice", `Áudio gravado: ${(blob.size / 1024).toFixed(1)} KB`);
            const formData = new FormData();
            formData.append("audio_file", blob, "recording.wav");

            showTyping();
            try {
                const res = await fetch(`${API_BASE}/voice/transcribe`, { method: "POST", body: formData });
                const data = await res.json();
                log("Voice", "Transcrição recebida:", data);
                hideTyping();
                if (data.transcription) {
                    messageInput.value = data.transcription;
                    sendMessage(data.transcription);
                }
            } catch (err) {
                hideTyping();
                logError("Voice", "Erro na transcrição:", err);
                showToast(`Erro na transcrição: ${err.message}`, "error");
            }
        };

        mediaRecorder.start();
        isRecording = true;
        micBtn.classList.add("recording");
        log("Voice", "Gravação iniciada");
    } catch (err) {
        logError("Voice", "Erro ao acessar microfone:", err);
        showToast("Não foi possível acessar o microfone.", "error");
    }
}

// ─── Clear Conversation ───────────────────────────
function clearConversation() {
    if (!activeSessionId) return;
    deleteConversation(activeSessionId);
}

// ─── Toast ────────────────────────────────────────
function showToast(text, type = "success") {
    const t = document.createElement("div");
    t.className = `toast ${type}`;
    t.textContent = text;
    document.body.appendChild(t);
    setTimeout(() => t.remove(), 4000);
}

// ─── Mode Button Listeners ───────────────────────
document.querySelectorAll(".mode-btn").forEach(btn => {
    btn.addEventListener("click", () => {
        setMode(btn.dataset.mode, true);
        closeSidebar();
    });
});

// ─── Hamburger ────────────────────────────────────
function closeSidebar() {
    sidebar.classList.remove("open");
    sidebarOverlay.classList.remove("open");
}
hamburger.addEventListener("click", () => {
    sidebar.classList.toggle("open");
    sidebarOverlay.classList.toggle("open");
});
sidebarOverlay.addEventListener("click", closeSidebar);

// ─── Event Listeners ──────────────────────────────
sendBtn.addEventListener("click", () => sendMessage(messageInput.value));
messageInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
        e.preventDefault();
        sendMessage(messageInput.value);
    }
});
micBtn.addEventListener("click", recordVoice);
clearBtn.addEventListener("click", clearConversation);
newChatBtn.addEventListener("click", () => createNewConversation());

// Attach button → open file picker
attachBtn.addEventListener("click", () => {
    log("Attach", "Botão de anexo clicado");
    fileUpload.click();
});

// File selected → behavior depends on mode
fileUpload.addEventListener("change", (e) => {
    const file = e.target.files[0];
    if (file) {
        showAttachment(file);
        if (currentMode === "rag") {
            // RAG mode: open collection modal for indexing
            openCollectionModal();
        }
        // Other modes: file stays attached, content will be sent with next message
    }
});

// Remove attachment
removeAttachmentBtn.addEventListener("click", () => {
    log("Attach", "Anexo removido pelo usuário");
    clearAttachment();
});

// Modal buttons
modalCancel.addEventListener("click", () => {
    closeCollectionModal();
    clearAttachment();
});
modalConfirm.addEventListener("click", confirmUpload);
modalCollectionName.addEventListener("keydown", (e) => {
    if (e.key === "Enter") {
        e.preventDefault();
        confirmUpload();
    }
});

// Close modal on overlay click
collectionModal.addEventListener("click", (e) => {
    if (e.target === collectionModal) {
        closeCollectionModal();
        clearAttachment();
    }
});

// ─── Init ─────────────────────────────────────────
log("Init", "Inicializando aplicação...");
checkApiStatus();
loadCollections();
loadMemoryStats();

// Restore or create first conversation
const savedSession = localStorage.getItem("ia_active_session");
if (conversations.length === 0) {
    createNewConversation();
} else if (savedSession && conversations.find(c => c.id === savedSession)) {
    switchConversation(savedSession);
} else {
    switchConversation(conversations[0].id);
}

messageInput.focus();
log("Init", "Aplicação inicializada com sucesso");

// ─── Memory System ────────────────────────────────
const memoryDetailBtn = document.getElementById("memoryDetailBtn");
const memoryModal = document.getElementById("memoryModal");
const memModalClose = document.getElementById("memModalClose");
const memForceLearn = document.getElementById("memForceLearn");
const memTabContent = document.getElementById("memTabContent");

let currentMemTab = "facts";

async function loadMemoryStats() {
    try {
        const res = await fetch(`${API_BASE}/memory/stats`, { signal: AbortSignal.timeout(3000) });
        if (!res.ok) return;
        const data = await res.json();
        document.getElementById("memFactCount").textContent = `💡 ${data.total_facts || 0}`;
        document.getElementById("memSummaryCount").textContent = `📝 ${data.total_summaries || 0}`;
        document.getElementById("memTopicCount").textContent = `🏷️ ${data.total_topics || 0}`;
        log("Memory", "Stats carregados", data);
    } catch (_) { /* API offline */ }
}

// Atualizar stats periodicamente
setInterval(loadMemoryStats, 30000);

function openMemoryModal() {
    memoryModal.style.display = "flex";
    loadMemTabContent("facts");
    log("Memory", "Modal de memória aberto");
}

function closeMemoryModal() {
    memoryModal.style.display = "none";
}

async function loadMemTabContent(tab) {
    currentMemTab = tab;
    document.querySelectorAll(".mem-tab").forEach(b => b.classList.toggle("active", b.dataset.tab === tab));
    memTabContent.innerHTML = '<p class="memory-loading">Carregando...</p>';

    try {
        if (tab === "facts") {
            const res = await fetch(`${API_BASE}/memory/facts`);
            const data = await res.json();
            if (!data.facts || data.facts.length === 0) {
                memTabContent.innerHTML = '<p class="mem-empty">Nenhum fato aprendido ainda. Continue conversando!</p>';
                return;
            }
            memTabContent.innerHTML = data.facts.map(f => `
                <div class="mem-fact-item">
                    <span class="mem-fact-content">${escapeHtml(f.content)}</span>
                    <span class="mem-fact-category">${escapeHtml(f.category)}</span>
                    <button class="mem-fact-delete" onclick="deleteMemFact('${f.id}')" title="Remover">✕</button>
                </div>
            `).join("");
        } else if (tab === "profile") {
            const res = await fetch(`${API_BASE}/memory/profile`);
            const data = await res.json();
            memTabContent.innerHTML = `
                <div class="mem-profile-field">
                    <div class="mem-profile-label">Nome</div>
                    <div class="mem-profile-value">${data.name || "Não identificado"}</div>
                </div>
                <div class="mem-profile-field">
                    <div class="mem-profile-label">Idioma</div>
                    <div class="mem-profile-value">${data.language || "pt-br"}</div>
                </div>
                <div class="mem-profile-field">
                    <div class="mem-profile-label">Interesses</div>
                    <div class="mem-profile-value">${(data.interests || []).join(", ") || "Nenhum identificado"}</div>
                </div>
                <div class="mem-profile-field">
                    <div class="mem-profile-label">Preferências</div>
                    <div class="mem-profile-value">${Object.entries(data.preferences || {}).map(([k,v]) => `${k}: ${v}`).join(", ") || "Nenhuma identificada"}</div>
                </div>
            `;
        } else if (tab === "topics") {
            const res = await fetch(`${API_BASE}/memory/topics?limit=20`);
            const data = await res.json();
            if (!data.topics || data.topics.length === 0) {
                memTabContent.innerHTML = '<p class="mem-empty">Nenhum tópico rastreado ainda.</p>';
                return;
            }
            const maxCount = Math.max(...data.topics.map(t => t.count));
            memTabContent.innerHTML = data.topics.map(t => `
                <div class="mem-topic-item">
                    <span>${escapeHtml(t.topic)}</span>
                    <span style="color:var(--muted)">${t.count}×</span>
                </div>
                <div class="mem-topic-bar" style="width:${(t.count/maxCount*100).toFixed(0)}%"></div>
            `).join("");
        } else if (tab === "summaries") {
            const res = await fetch(`${API_BASE}/memory/summaries?limit=20`);
            const data = await res.json();
            if (!data.summaries || data.summaries.length === 0) {
                memTabContent.innerHTML = '<p class="mem-empty">Nenhum resumo de conversa ainda.</p>';
                return;
            }
            memTabContent.innerHTML = data.summaries.reverse().map(s => `
                <div class="mem-summary-item">
                    <div class="mem-summary-date">${new Date(s.created_at).toLocaleString("pt-BR")}</div>
                    <div class="mem-summary-text">${escapeHtml(s.summary)}</div>
                    <div class="mem-summary-topics">${(s.topics || []).map(t => `<span class="mem-summary-tag">${escapeHtml(t)}</span>`).join("")}</div>
                </div>
            `).join("");
        }
    } catch (err) {
        memTabContent.innerHTML = `<p class="mem-empty">Erro ao carregar: ${err.message}</p>`;
        logError("Memory", "Erro ao carregar tab", err);
    }
}

async function deleteMemFact(factId) {
    try {
        await fetch(`${API_BASE}/memory/facts/${factId}`, { method: "DELETE" });
        loadMemTabContent("facts");
        loadMemoryStats();
        log("Memory", `Fato deletado: ${factId}`);
    } catch (err) {
        logError("Memory", "Erro ao deletar fato:", err);
    }
}

async function forceLearnNow() {
    if (!activeSessionId) return;
    const conv = getActiveConv();
    if (!conv || conv.messages.length < 2) {
        showToast("Conversa muito curta para aprender", "error");
        return;
    }
    memForceLearn.disabled = true;
    memForceLearn.textContent = "⏳ Aprendendo...";
    try {
        // Send messages directly so all modes (chat, rag, web) can learn
        const messages = conv.messages
            .filter(m => !m.isError)
            .map(m => ({ role: m.role === "ai" ? "assistant" : m.role, content: m.content }));
        const res = await fetch(`${API_BASE}/memory/learn`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ session_id: activeSessionId, messages }),
        });
        const data = await res.json();
        log("Memory", "Aprendizado forçado:", data);
        if (data.status === "ok") {
            const facts = data.learned?.facts || 0;
            const profile = data.learned?.profile_updates || 0;
            showToast(`IA aprendeu! ${facts} fatos, ${profile} atualizações de perfil`, "success");
        } else {
            showToast(data.reason || "Nada novo para aprender", "error");
        }
        loadMemoryStats();
        loadMemTabContent(currentMemTab);
    } catch (err) {
        logError("Memory", "Erro no aprendizado forçado:", err);
        showToast("Erro ao aprender: " + err.message, "error");
    } finally {
        memForceLearn.disabled = false;
        memForceLearn.textContent = "⚡ Aprender agora";
    }
}

// Memory event listeners
memoryDetailBtn.addEventListener("click", openMemoryModal);
memModalClose.addEventListener("click", closeMemoryModal);
memForceLearn.addEventListener("click", forceLearnNow);
memoryModal.addEventListener("click", (e) => { if (e.target === memoryModal) closeMemoryModal(); });
document.querySelectorAll(".mem-tab").forEach(btn => {
    btn.addEventListener("click", () => loadMemTabContent(btn.dataset.tab));
});

// ─── Settings System ──────────────────────────────
const settingsBtn = document.getElementById("settingsBtn");
const settingsModal = document.getElementById("settingsModal");
const settingsClose = document.getElementById("settingsClose");
const settingsSave = document.getElementById("settingsSave");
const settingsStatus = document.getElementById("settingsStatus");

async function openSettingsModal() {
    settingsModal.style.display = "flex";
    settingsStatus.textContent = "";
    try {
        const res = await fetch(`${API_BASE}/settings/`);
        const data = await res.json();
        document.getElementById("settLlmModel").value = data.llm_model || "";
        document.getElementById("settEmbedModel").value = data.embed_model || "";
        document.getElementById("settChunkSize").value = data.chunk_size || 800;
        document.getElementById("settChunkOverlap").value = data.chunk_overlap || 100;
        document.getElementById("settRetrieverK").value = data.retriever_k || 4;
        document.getElementById("settMemEnabled").checked = data.memory_enabled;
        document.getElementById("settMemAutoLearn").checked = data.memory_auto_learn;
        document.getElementById("settMemInterval").value = data.memory_learn_interval || 5;
        document.getElementById("settMemMaxCtx").value = data.memory_max_context || 10;
        document.getElementById("settWhisperLang").value = data.whisper_language || "pt";
        document.getElementById("settTtsRate").value = data.tts_rate || 160;
        log("Settings", "Configurações carregadas", data);
    } catch (err) {
        settingsStatus.textContent = "❌ Erro ao carregar configurações";
        settingsStatus.style.color = "var(--red)";
        logError("Settings", "Erro ao carregar:", err);
    }
}

async function saveSettings() {
    settingsSave.disabled = true;
    settingsStatus.textContent = "Salvando...";
    settingsStatus.style.color = "var(--muted)";
    try {
        const body = {
            llm_model: document.getElementById("settLlmModel").value.trim() || undefined,
            embed_model: document.getElementById("settEmbedModel").value.trim() || undefined,
            chunk_size: parseInt(document.getElementById("settChunkSize").value) || undefined,
            chunk_overlap: parseInt(document.getElementById("settChunkOverlap").value) || undefined,
            retriever_k: parseInt(document.getElementById("settRetrieverK").value) || undefined,
            memory_enabled: document.getElementById("settMemEnabled").checked,
            memory_auto_learn: document.getElementById("settMemAutoLearn").checked,
            memory_learn_interval: parseInt(document.getElementById("settMemInterval").value) || undefined,
            memory_max_context: parseInt(document.getElementById("settMemMaxCtx").value) || undefined,
            whisper_language: document.getElementById("settWhisperLang").value.trim() || undefined,
            tts_rate: parseInt(document.getElementById("settTtsRate").value) || undefined,
        };
        // Remove undefined values
        Object.keys(body).forEach(k => body[k] === undefined && delete body[k]);

        const res = await fetch(`${API_BASE}/settings/`, {
            method: "PATCH",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(body),
        });
        const data = await res.json();
        if (data.status === "ok") {
            settingsStatus.textContent = `✅ ${data.updated.length} configurações salvas!`;
            settingsStatus.style.color = "var(--green)";
            // Update header model display
            const newModel = document.getElementById("settLlmModel").value.trim();
            if (newModel) headerModel.textContent = newModel;
            log("Settings", "Configurações salvas", data);
            showToast("Configurações salvas!", "success");
        } else {
            settingsStatus.textContent = "❌ Erro ao salvar";
            settingsStatus.style.color = "var(--red)";
        }
    } catch (err) {
        settingsStatus.textContent = `❌ ${err.message}`;
        settingsStatus.style.color = "var(--red)";
        logError("Settings", "Erro ao salvar:", err);
    } finally {
        settingsSave.disabled = false;
    }
}

settingsBtn.addEventListener("click", openSettingsModal);
settingsClose.addEventListener("click", () => { settingsModal.style.display = "none"; });
settingsSave.addEventListener("click", saveSettings);
settingsModal.addEventListener("click", (e) => { if (e.target === settingsModal) settingsModal.style.display = "none"; });

// ─── Deep Research System ─────────────────────────
const researchBtn = document.getElementById("researchBtn");
let activeResearchId = null;
let activeEventSource = null;

function startDeepResearch() {
    const topic = messageInput.value.trim();
    if (!topic) {
        showToast("Digite um tema para pesquisar", "error");
        return;
    }
    if (!activeSessionId) createNewConversation({ mode: "web" });
    if (currentMode !== "web") setMode("web", true);

    addMessage(topic, "user");
    messageInput.value = "";

    // Create research container
    const container = document.createElement("div");
    container.className = "message ai research-container";
    container.id = "researchLive";
    container.innerHTML = `
        <div class="avatar">🔬</div>
        <div class="bubble research-bubble">
            <div class="research-header">
                <span class="research-title">🔬 Pesquisa Profunda</span>
                <button class="research-stop-btn" id="researchStopBtn">⏹ Parar</button>
            </div>
            <div class="research-status" id="researchStatus">Iniciando pesquisa sobre "${escapeHtml(topic)}"...</div>
            <div class="research-progress" id="researchProgress"></div>
            <div class="research-facts" id="researchFacts"></div>
            <div class="research-summary" id="researchSummary" style="display:none;"></div>
        </div>
    `;
    messagesEl.appendChild(container);
    messagesEl.scrollTop = messagesEl.scrollHeight;

    // Disable controls during research
    researchBtn.disabled = true;
    sendBtn.disabled = true;
    researchBtn.classList.add("active-research");

    // Start SSE
    const params = new URLSearchParams({ topic, max_rounds: 10 });
    // Use fetch with POST for SSE since EventSource only supports GET
    fetch(`${API_BASE}/web/research`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ topic, max_rounds: 10 }),
    }).then(response => {
        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let buffer = "";

        function processStream() {
            reader.read().then(({ done, value }) => {
                if (done) {
                    onResearchEnd();
                    return;
                }
                buffer += decoder.decode(value, { stream: true });
                const lines = buffer.split("\n");
                buffer = lines.pop(); // keep incomplete line

                let currentEvent = "";
                for (const line of lines) {
                    if (line.startsWith("event: ")) {
                        currentEvent = line.substring(7).trim();
                    } else if (line.startsWith("data: ")) {
                        const dataStr = line.substring(6);
                        try {
                            const data = JSON.parse(dataStr);
                            handleResearchEvent(currentEvent, data);
                        } catch (_) {}
                    }
                }
                processStream();
            }).catch(err => {
                logError("Research", "Stream error:", err);
                onResearchEnd();
            });
        }
        // Get research ID from header
        activeResearchId = response.headers.get("X-Research-Id");
        document.getElementById("researchStopBtn").addEventListener("click", stopDeepResearch);
        processStream();
    }).catch(err => {
        logError("Research", "Fetch error:", err);
        onResearchEnd();
    });

    log("Research", `Pesquisa profunda iniciada: "${topic}"`);
}

function handleResearchEvent(event, data) {
    const statusEl = document.getElementById("researchStatus");
    const progressEl = document.getElementById("researchProgress");
    const factsEl = document.getElementById("researchFacts");
    const summaryEl = document.getElementById("researchSummary");

    switch (event) {
        case "status":
            if (statusEl) statusEl.textContent = data.message;
            break;

        case "queries":
            if (statusEl) statusEl.textContent = `${data.total} sub-perguntas geradas. Iniciando buscas...`;
            break;

        case "searching":
            if (statusEl) statusEl.innerHTML = `🔍 Rodada ${data.round}/${data.total}: <em>${escapeHtml(data.query)}</em>`;
            if (progressEl) {
                const pct = Math.round((data.round / data.total) * 100);
                progressEl.innerHTML = `<div class="research-bar"><div class="research-bar-fill" style="width:${pct}%"></div></div>`;
            }
            break;

        case "found":
            if (statusEl) statusEl.innerHTML = `📄 ${data.count} resultados encontrados para "${escapeHtml(data.query)}"`;
            break;

        case "no_results":
            if (statusEl) statusEl.innerHTML = `⚠️ Sem resultados para "${escapeHtml(data.query)}"`;
            break;

        case "learned":
            if (factsEl) {
                data.facts.forEach(fact => {
                    const el = document.createElement("div");
                    el.className = "research-fact-item";
                    el.innerHTML = `<span class="research-fact-icon">💡</span><span>${escapeHtml(fact)}</span>`;
                    factsEl.appendChild(el);
                });
                // Update counter
                if (statusEl) {
                    statusEl.innerHTML += ` — <strong>${data.total_facts} fatos aprendidos</strong>`;
                }
            }
            messagesEl.scrollTop = messagesEl.scrollHeight;
            break;

        case "summary":
            if (summaryEl) {
                summaryEl.style.display = "block";
                summaryEl.innerHTML = `<div class="research-summary-title">📋 Resumo da Pesquisa</div><div class="research-summary-text">${data.summary.replace(/\n/g, "<br>")}</div>`;
            }
            // Save to conversation
            const conv = getActiveConv();
            if (conv) {
                conv.messages.push({ role: "ai", content: `🔬 Pesquisa Profunda concluída!\n\n${data.summary}` });
                saveConversations();
            }
            break;

        case "stopped":
            if (statusEl) statusEl.textContent = `⏹ ${data.message}`;
            break;

        case "error":
            if (statusEl) statusEl.innerHTML = `❌ ${escapeHtml(data.message)}`;
            logError("Research", "Erro do servidor:", data.message);
            break;

        case "done":
            if (statusEl) statusEl.innerHTML = `✅ Pesquisa concluída! ${data.total_facts} fatos aprendidos em ${data.rounds} rodadas.`;
            if (progressEl) {
                progressEl.innerHTML = `<div class="research-bar"><div class="research-bar-fill" style="width:100%"></div></div>`;
            }
            break;
    }
    messagesEl.scrollTop = messagesEl.scrollHeight;
}

function stopDeepResearch() {
    if (activeResearchId) {
        fetch(`${API_BASE}/web/research/stop/${activeResearchId}`, { method: "POST" })
            .catch(() => {});
        log("Research", `Parando pesquisa ${activeResearchId}`);
    }
}

function onResearchEnd() {
    activeResearchId = null;
    researchBtn.disabled = false;
    sendBtn.disabled = false;
    researchBtn.classList.remove("active-research");
    loadMemoryStats();
    const stopBtn = document.getElementById("researchStopBtn");
    if (stopBtn) {
        stopBtn.textContent = "✅ Finalizada";
        stopBtn.disabled = true;
    }
    log("Research", "Pesquisa profunda finalizada");
}

researchBtn.addEventListener("click", startDeepResearch);
