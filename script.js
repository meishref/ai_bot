/**
 * NeuralChat — AI Chatbot Script
 * Handles: chat UI, send/receive, sidebar, suggestion chips, auto-resize
 */

// ── DOM References ──────────────────────────────────────────────
const chatBox = document.getElementById('chat-box');
const emptyState = document.getElementById('empty-state');
const userInput = document.getElementById('user-input');
const sendBtn = document.getElementById('send-btn');
const resetChatBtn = document.getElementById('reset-chat-btn');
const modelSelect = document.getElementById('model');
const toolToggle = document.getElementById('use-tools');
const newChatBtn = document.getElementById('new-chat-btn');
const statusLabel = document.getElementById('chat-status');
const statusDot = document.querySelector('.status-dot');
const sidebar = document.getElementById('sidebar');
const sidebarOpenBtn = document.getElementById('sidebar-open-btn');
const sidebarCloseBtn = document.getElementById('sidebar-close-btn');

// ── State ────────────────────────────────────────────────────────
let chatHistory = [];
let conversationId = null;
let isTyping = false;

// ── Sidebar Toggle ───────────────────────────────────────────────
sidebarOpenBtn?.addEventListener('click', () => {
    sidebar?.classList.remove('hidden');
});
sidebarCloseBtn?.addEventListener('click', () => {
    sidebar?.classList.add('hidden');
});

// ── Status setter ────────────────────────────────────────────────
function setStatus(text, color = '#22c55e') {
    if (statusLabel) statusLabel.textContent = text;
    if (statusDot) statusDot.style.background = color;
}

function setStatusBusy() { setStatus('Thinking…', '#f59e0b'); }
function setStatusReady() { setStatus('Ready', '#22c55e'); }
function setStatusError() { setStatus('Error', '#ef4444'); }

// ── Empty state visibility ───────────────────────────────────────
function updateEmptyState() {
    if (emptyState) {
        emptyState.style.display = chatHistory.length === 0 ? 'block' : 'none';
    }
}

// ── Render messages ──────────────────────────────────────────────
function renderMessages() {
    // Remove all previous message rows (keep empty state)
    const rows = chatBox.querySelectorAll('.chat-row');
    rows.forEach(r => r.remove());

    chatHistory.forEach(item => {
        const row = buildMessageRow(item.role, item.content);
        chatBox.appendChild(row);
    });

    chatBox.scrollTop = chatBox.scrollHeight;
    updateEmptyState();
}

function buildMessageRow(role, content) {
    const row = document.createElement('div');
    row.className = `chat-row ${role}`;

    const avatar = document.createElement('div');
    avatar.className = 'avatar';
    avatar.textContent = role === 'user' ? 'U' : 'AI';

    const bubble = document.createElement('div');
    bubble.className = 'chat-bubble';
    bubble.textContent = content;

    row.appendChild(avatar);
    row.appendChild(bubble);
    return row;
}

// ── Typing indicator ─────────────────────────────────────────────
let typingRow = null;

function showTyping() {
    if (typingRow) return;
    typingRow = document.createElement('div');
    typingRow.className = 'chat-row assistant';
    typingRow.id = 'typing-row';

    const avatar = document.createElement('div');
    avatar.className = 'avatar';
    avatar.textContent = 'AI';

    const bubble = document.createElement('div');
    bubble.className = 'typing-bubble';
    bubble.innerHTML = `
        <div class="typing-dot"></div>
        <div class="typing-dot"></div>
        <div class="typing-dot"></div>
    `;

    typingRow.appendChild(avatar);
    typingRow.appendChild(bubble);
    chatBox.appendChild(typingRow);
    chatBox.scrollTop = chatBox.scrollHeight;
}

function hideTyping() {
    if (typingRow) {
        typingRow.remove();
        typingRow = null;
    }
}

// ── Send message ─────────────────────────────────────────────────
async function sendMessage(text) {
    const userText = (text || userInput.value).trim();
    if (!userText || isTyping) return;

    // Push user message
    chatHistory.push({ role: 'user', content: userText });
    renderMessages();

    userInput.value = '';
    userInput.style.height = 'auto';
    updateSendBtn();

    isTyping = true;
    sendBtn.disabled = true;
    setStatusBusy();
    showTyping();

    try {
        const res = await fetch('http://127.0.0.1:5000/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                message: userText,
                model: modelSelect?.value || 'openai',
                history: chatHistory,
                conversation_id: conversationId,
                use_tools: toolToggle?.checked || false,
            }),
        });

        const data = await res.json();

        if (!res.ok) {
            const errMsg = typeof data.error === 'string' ? data.error : JSON.stringify(data.error);
            throw new Error(errMsg);
        }

        conversationId = data.conversation_id || conversationId;
        chatHistory.push({ role: 'assistant', content: data.reply || 'No response' });
        setStatus(`Connected${data.used_model ? ` · ${data.used_model}` : ''}`, '#22c55e');

    } catch (err) {
        chatHistory.push({ role: 'assistant', content: `⚠️ ${err.message}` });
        setStatusError();
        console.error('Chat error:', err);
    } finally {
        hideTyping();
        renderMessages();
        isTyping = false;
        updateSendBtn();
        userInput.focus();
    }
}

// ── Reset chat ───────────────────────────────────────────────────
function resetChat() {
    chatHistory = [];
    conversationId = null;
    hideTyping();
    renderMessages();
    setStatusReady();
}

// ── Send button state ────────────────────────────────────────────
function updateSendBtn() {
    if (sendBtn) {
        sendBtn.disabled = userInput.value.trim() === '' || isTyping;
    }
}

// ── Auto-resize textarea ─────────────────────────────────────────
function autoResize() {
    userInput.style.height = 'auto';
    userInput.style.height = Math.min(userInput.scrollHeight, 160) + 'px';
    updateSendBtn();
}

// ── Suggestion chips ─────────────────────────────────────────────
document.querySelectorAll('.chip').forEach(chip => {
    chip.addEventListener('click', () => {
        const prompt = chip.getAttribute('data-prompt');
        if (prompt) {
            updateEmptyState();
            sendMessage(prompt);
        }
    });
});

// ── Event Listeners ──────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
    setStatusReady();
    updateEmptyState();
    updateSendBtn();

    sendBtn?.addEventListener('click', () => sendMessage());

    resetChatBtn?.addEventListener('click', resetChat);
    newChatBtn?.addEventListener('click', resetChat);

    userInput?.addEventListener('input', autoResize);

    userInput?.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendMessage();
        }
    });
});