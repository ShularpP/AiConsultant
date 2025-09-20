// main.js
// Moved from index.html <script> section

// Avatar swap logic: alternate between image and video every 4 seconds
window.addEventListener('DOMContentLoaded', () => {
    const img = document.getElementById('bot-avatar-img');
    const vid = document.getElementById('bot-avatar-video');
    let showVideo = false;
    setInterval(() => {
        showVideo = !showVideo;
        if (showVideo) {
            img.style.display = 'none';
            vid.style.display = '';
            vid.currentTime = 0;
            vid.play();
        } else {
            vid.pause();
            vid.style.display = 'none';
            img.style.display = '';
        }
    }, 4000);
});

const form = document.getElementById('input-form');
const input = document.getElementById('input');
const messages = document.getElementById('messages');
const contextInput = document.getElementById('context-input');
const clearContextBtn = document.getElementById('clear-context');
const tokenCount = document.getElementById('token-count');
const resetChatBtn = document.getElementById('reset-chat');
const saveChatBtn = document.getElementById('save-chat');
let totalTokens = 0;
let chatHistory = [];
let lastExtractedData = null;
let inputHistory = [];
let inputHistoryIndex = -1;

// Initial greeting message when page loads
window.addEventListener('DOMContentLoaded', () => {
    addMessage('สวัสดีครับ ผมเป็นผู้ช่วยทางการเงินของคุณ รบกวนเพิ่มงบการเงินที่ต้องการวิเคราะห์ ทางด้านขวาครับ', 'bot');

    // --- File upload logic ---
    const uploadForm = document.getElementById('upload-form');
    const fileInput = document.getElementById('file-upload');
    const uploadStatus = document.getElementById('upload-status');
    uploadForm.onsubmit = async (e) => {
        e.preventDefault();
        if (!fileInput.files.length) {
            uploadStatus.textContent = 'กรุณาเลือกไฟล์ก่อนอัปโหลด';
            return;
        }
        const file = fileInput.files[0];
        const formData = new FormData();
        formData.append('file', file);
        uploadStatus.textContent = 'กำลังอัปโหลด...';
        try {
            const res = await fetch('/extract-financial', {
                method: 'POST',
                body: formData
            });
            const data = await res.json();
            if (data.error) {
                uploadStatus.textContent = 'เกิดข้อผิดพลาด: ' + data.error;
            } else {
                uploadStatus.textContent = 'อัปโหลดสำเร็จ!';
                // Replace the uploadForm.onsubmit success block with a more robust table rendering
                if (!data.error) {
                    uploadStatus.textContent = 'อัปโหลดสำเร็จ!';
                    renderFinancialTables(data);
                    showFinancialModalWithTabs(data);
                    document.getElementById('modal-context-content').textContent = JSON.stringify(data, null, 2);
                } else {
                    uploadStatus.textContent = 'เกิดข้อผิดพลาดในการอัปโหลดไฟล์';
                }
                // อัปเดต context input (ถ้ามี)
                if (contextInput) {
                    contextInput.value = JSON.stringify(data, null, 2);
                }
            }
        } catch (err) {
            uploadStatus.textContent = 'เกิดข้อผิดพลาดในการอัปโหลดไฟล์';
        }
    };
});

function addMessage(text, sender, isTyping = false) {
    // Create row container
    const row = document.createElement('div');
    row.className = sender === 'bot' ? 'bot-msg-row' : 'user-msg-row';
    row.style.display = 'flex';
    row.style.alignItems = 'flex-start';
    row.style.marginBottom = '14px';
    if (sender === 'user') {
        row.style.justifyContent = 'flex-end';
    }

    // Avatar
    const avatar = document.createElement('div');
    avatar.className = sender === 'bot' ? 'bot-avatar' : 'user-avatar';
    avatar.style.width = '32px';
    avatar.style.height = '32px';
    avatar.style.flexShrink = '0';
    avatar.style.display = 'flex';
    avatar.style.alignItems = 'center';
    avatar.style.justifyContent = 'center';
    avatar.style.marginTop = '2px';
    if (sender === 'user') {
        avatar.style.marginLeft = '10px';
        avatar.style.marginRight = '0';
        avatar.innerHTML = `<svg xmlns='http://www.w3.org/2000/svg' width='28' height='28' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'><path d='M8 7a4 4 0 1 1 8 0 4 4 0 0 1-8 0Z'/><path d='M20 21a8 8 0 0 0-16 0'/></svg>`;
    } else if (sender === 'bot') {
        avatar.style.marginRight = '10px';
        avatar.style.marginLeft = '0';
        avatar.innerHTML = `<svg xmlns='http://www.w3.org/2000/svg' width='28' height='28' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'><rect width='18' height='10' x='3' y='11' rx='2'/><circle cx='12' cy='5' r='2'/><path d='M12 7v4'/><path d='M8 16v2'/><path d='M16 16v2'/></svg>`;
    }

    // Bubble
    const bubble = document.createElement('div');
    // Use Bootstrap card and utility classes for bubble
    bubble.className = sender === 'bot'
        ? 'card shadow-sm border-primary bot-bubble mb-2'
        : 'card shadow-sm border-info user-bubble mb-2';
    bubble.style.borderRadius = '1rem';
    bubble.style.minWidth = '120px';
    bubble.style.maxWidth = '80vw';
    bubble.style.wordBreak = 'break-word';
    bubble.style.fontSize = '1em';
    bubble.style.boxShadow = '0 2px 12px 0 rgba(25, 118, 210, 0.10)';
    bubble.style.padding = '';
    // Card body for content
    const cardBody = document.createElement('div');
    cardBody.className = 'card-body px-3 py-2';
    if (isTyping) {
        bubble.classList.add('typing');
        cardBody.innerHTML = '<span class="typing-dots">กำลังพิมพ์...</span>';
    } else {
        if (sender === 'bot') {
            cardBody.innerHTML = sanitizeAIHTML(text);
        } else {
            cardBody.innerHTML = text;
        }
    }
    // Set background color for user/bot
    if (sender === 'user') {
        bubble.style.background = 'linear-gradient(145deg, #e3f2fd 0%, #bbdefb 100%)';
    } else {
        bubble.style.background = '#fff';
    }
    bubble.appendChild(cardBody);

    if (sender === 'user') {
        // User: bubble left, icon right
        row.appendChild(bubble);
        row.appendChild(avatar);
    } else {
        // Bot: icon left, bubble right
        row.appendChild(avatar);
        row.appendChild(bubble);
    }
    messages.appendChild(row);
    messages.scrollTop = messages.scrollHeight;

    // เพิ่มข้อความลงในประวัติการคุย (เฉพาะข้อความจริง ไม่ใช่ typing)
    if (!isTyping) {
        chatHistory.push({
            sender: sender,
            text: text,
            timestamp: new Date().toLocaleString('th-TH')
        });
    }

    return bubble;
}

// ...existing code...
// (Move all remaining <script> code from index.html here)
