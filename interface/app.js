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
    messageInput.focus();
}

function deleteConversation(id, ev) {
    if (ev) ev.stopPropagation();
    const conv = conversations.find(c => c.id === id);
    log("Conv", `Deletando conversa "${conv?.title}"`, { id });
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
        const icon = conv.mode === "rag" ? "📚" : conv.mode === "voice" ? "🎙️" : "💬";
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

const MODE_LABELS = { chat: "Chat Geral", rag: "Especialista (RAG)", voice: "Conversa por Voz" };

// ─── Mode Switching ───────────────────────────────
function setMode(mode, updateConv = true) {
    currentMode = mode;
    document.querySelectorAll(".mode-btn").forEach(b => {
        b.classList.toggle("active", b.dataset.mode === mode);
    });
    headerMode.textContent = MODE_LABELS[mode];
    ragSection.style.display = mode === "rag" ? "flex" : "none";

    if (updateConv) {
        const conv = getActiveConv();
        if (conv) {
            conv.mode = mode;
            saveConversations();
            renderConversations();
        }
    }
    log("Mode", `Modo alterado para "${mode}"`);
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
    modalCollectionName.value = pendingFile.name.replace(/\.[^.]+$/, "").replace(/[^a-zA-Z0-9_-]/g, "-").toLowerCase();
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
    if (!conv) {
        addMessage("Olá! Sou sua IA local. Clique em 📎 para anexar um documento ou simplesmente digite sua mensagem.", "ai", false);
        return;
    }
    if (conv.messages.length === 0) {
        if (conv.mode === "rag" && conv.collection) {
            addMessage(`📚 Sou uma IA especializada no documento "${escapeHtml(conv.collection)}".\nPergunte qualquer coisa sobre o conteúdo indexado e eu respondo com base no arquivo!`, "ai", false);
        } else {
            addMessage("Olá! Sou sua IA local. Digite sua mensagem ou clique em 📎 para anexar um documento.", "ai", false);
        }
        return;
    }
    if (conv.mode === "rag" && conv.collection) {
        const header = document.createElement("div");
        header.className = "message ai";
        header.innerHTML = `<div class="avatar">IA</div><div class="bubble">📚 Especialista no documento: <strong>${escapeHtml(conv.collection)}</strong></div>`;
        messagesEl.appendChild(header);
    }
    conv.messages.forEach(m => addMessage(m.content, m.role, false));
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
    addMessage(text, "user");
    messageInput.value = "";
    showTyping();

    log("Send", `Enviando mensagem (mode=${conv?.mode}, collection=${conv?.collection || "none"}): "${text.substring(0, 80)}..."`);

    try {
        let data;
        if (conv && conv.mode === "rag" && conv.collection) {
            log("Send", `→ RAG query na coleção "${conv.collection}"`);
            const res = await fetch(`${API_BASE}/rag/query`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ question: text, collection_name: conv.collection }),
            });
            data = await res.json();
            log("Send", "← Resposta RAG recebida", { answer_length: data.answer?.length });
            hideTyping();
            addMessage(data.answer, "ai");
        } else {
            log("Send", `→ Chat geral (session=${activeSessionId})`);
            const res = await fetch(`${API_BASE}/chat/message`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ message: text, session_id: activeSessionId }),
            });
            data = await res.json();
            log("Send", "← Resposta chat recebida", { response_length: data.response?.length });
            hideTyping();
            addMessage(data.response, "ai");
        }
    } catch (err) {
        hideTyping();
        logError("Send", "Erro ao enviar mensagem:", err);
        addMessage(`Erro ao conectar com a API: ${err.message}`, "ai");
    }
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

// File selected → show attachment + open modal
fileUpload.addEventListener("change", (e) => {
    const file = e.target.files[0];
    if (file) {
        showAttachment(file);
        openCollectionModal();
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
