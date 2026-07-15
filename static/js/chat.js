/* ============================================================
   Chat Application - Real-time functionality
   ============================================================ */

(function() {
    'use strict';

    // CSRF helper
    function getCookie(name) {
        const value = `; ${document.cookie}`;
        const parts = value.split(`; ${name}=`);
        if (parts.length === 2) return parts.pop().split(';').shift();
        return null;
    }

    function csrfHeaders() {
        return { 'X-CSRFToken': getCookie('csrftoken') };
    }

    // --------------------------------------------------------
    // Utility functions
    // --------------------------------------------------------

    function formatTime(iso) {
        try {
            const d = new Date(iso);
            return d.toLocaleTimeString('es-ES', { hour: '2-digit', minute: '2-digit' });
        } catch (e) { return ''; }
    }

    function formatDaySeparator(iso) {
        try {
            const d = new Date(iso);
            const today = new Date();
            const yesterday = new Date();
            yesterday.setDate(today.getDate() - 1);
            if (d.toDateString() === today.toDateString()) return 'Hoy';
            if (d.toDateString() === yesterday.toDateString()) return 'Ayer';
            return d.toLocaleDateString('es-ES', { day: 'numeric', month: 'long', year: 'numeric' });
        } catch (e) { return ''; }
    }

    function escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    function sameDay(a, b) {
        const da = new Date(a), db = new Date(b);
        return da.toDateString() === db.toDateString();
    }

    // --------------------------------------------------------
    // Conversation list preview refresh
    // --------------------------------------------------------

    function updateConversationPreview(convId, content, sender, timestamp) {
        const items = document.querySelectorAll(`[data-conv-id="${convId}"]`);
        items.forEach(item => {
            const previewText = item.querySelector('.preview-text');
            const timeEl = item.querySelector('.conversation-time');
            if (previewText) {
                const prefix = sender === 'me' ? '' : sender + ': ';
                previewText.textContent = prefix + content;
            }
            if (timeEl) {
                timeEl.textContent = formatTime(timestamp);
            }
        });
    }

    // --------------------------------------------------------
    // Chat class
    // --------------------------------------------------------

    class ChatSocket {
        constructor(conversationId, currentUserId) {
            this.conversationId = conversationId;
            this.currentUserId = currentUserId;
            this.socket = null;
            this.typingTimer = null;
            this.typingSent = false;
            this.reconnectAttempts = 0;
            this.maxReconnect = 5;
        }

        connect() {
            const wsScheme = window.location.protocol === 'https:' ? 'wss' : 'ws';
            const url = `${wsScheme}://${window.location.host}/ws/chat/${this.conversationId}/`;
            this.socket = new WebSocket(url);

            this.socket.onopen = () => {
                console.log('WebSocket connected');
                this.reconnectAttempts = 0;
            };

            this.socket.onmessage = (event) => {
                const data = JSON.parse(event.data);
                if (data.type === 'message') {
                    this.handleIncomingMessage(data.message);
                } else if (data.type === 'typing') {
                    this.handleTyping(data);
                }
            };

            this.socket.onclose = (event) => {
                console.log('WebSocket closed', event);
                if (event.code !== 1000 && this.reconnectAttempts < this.maxReconnect) {
                    this.reconnectAttempts++;
                    const delay = Math.min(1000 * Math.pow(2, this.reconnectAttempts), 10000);
                    setTimeout(() => this.connect(), delay);
                }
            };

            this.socket.onerror = (err) => {
                console.error('WebSocket error', err);
            };
        }

        sendMessage(content) {
            if (this.socket && this.socket.readyState === WebSocket.OPEN) {
                this.socket.send(JSON.stringify({
                    type: 'message',
                    content: content,
                }));
                // Stop typing indicator
                if (this.typingSent) {
                    this.sendTyping(false);
                    this.typingSent = false;
                }
            }
        }

        sendTyping(isTyping) {
            if (this.socket && this.socket.readyState === WebSocket.OPEN) {
                this.socket.send(JSON.stringify({
                    type: 'typing',
                    is_typing: isTyping,
                }));
            }
        }

        handleIncomingMessage(msg) {
            const messagesContainer = document.getElementById('messages-container');
            if (!messagesContainer) return;

            const isOwn = msg.sender_id === this.currentUserId;
            msg.is_own = isOwn;

            appendMessage(msg, messagesContainer, this.currentUserId);

            // Mark as read if incoming and window is focused
            if (!isOwn && document.hasFocus()) {
                markRead(this.conversationId);
            }

            // Update conversation preview in sidebar
            updateConversationPreview(
                this.conversationId,
                msg.content,
                isOwn ? 'me' : msg.sender_username,
                msg.timestamp
            );
        }

        handleTyping(data) {
            const typingEl = document.getElementById('typing-indicator');
            const headerStatus = document.getElementById('chat-header-status');
            if (!typingEl) return;

            if (data.is_typing) {
                typingEl.classList.remove('hidden');
                if (headerStatus && !headerStatus.dataset.originalText) {
                    headerStatus.dataset.originalText = headerStatus.innerHTML;
                    headerStatus.innerHTML = `<span class="typing">${escapeHtml(data.username)} está escribiendo...</span>`;
                }
            } else {
                typingEl.classList.add('hidden');
                if (headerStatus && headerStatus.dataset.originalText) {
                    headerStatus.innerHTML = headerStatus.dataset.originalText;
                    delete headerStatus.dataset.originalText;
                }
            }
        }

        close() {
            if (this.socket) {
                this.socket.close(1000);
                this.socket = null;
            }
        }
    }

    // --------------------------------------------------------
    // Message rendering
    // --------------------------------------------------------

    function getLastMessage(messagesContainer) {
        const rows = messagesContainer.querySelectorAll('.message-row');
        return rows.length > 0 ? rows[rows.length - 1] : null;
    }

    function appendMessage(msg, container, currentUserId) {
        const isOwn = msg.is_own;
        const lastRow = getLastMessage(container);

        // Check if we need a day separator
        const lastBubbleTime = lastRow ? lastRow.dataset.timestamp : null;
        if (lastBubbleTime && !sameDay(lastBubbleTime, msg.timestamp)) {
            const sep = document.createElement('div');
            sep.className = 'message-day-separator';
            sep.innerHTML = `<span>${formatDaySeparator(msg.timestamp)}</span>`;
            container.appendChild(sep);
        } else if (!lastBubbleTime) {
            const sep = document.createElement('div');
            sep.className = 'message-day-separator';
            sep.innerHTML = `<span>${formatDaySeparator(msg.timestamp)}</span>`;
            container.appendChild(sep);
        }

        // Check if consecutive
        const isConsecutive = lastRow &&
            lastRow.classList.contains(isOwn ? 'outgoing' : 'incoming') &&
            lastBubbleTime &&
            sameDay(lastBubbleTime, msg.timestamp) &&
            (new Date(msg.timestamp) - new Date(lastBubbleTime)) < 60000;

        const row = document.createElement('div');
        row.className = `message-row ${isOwn ? 'outgoing' : 'incoming'}${isConsecutive ? ' consecutive' : ''}`;
        row.dataset.timestamp = msg.timestamp;
        row.dataset.senderId = msg.sender_id;

        // Avatar (only for incoming)
        if (!isOwn && !isConsecutive) {
            const avatar = document.createElement('div');
            avatar.className = 'avatar';
            avatar.style.background = msg.sender_color || '#007AFF';
            avatar.textContent = msg.sender_initials || '?';
            row.appendChild(avatar);
        } else if (!isOwn && isConsecutive) {
            const avatar = document.createElement('div');
            avatar.className = 'avatar';
            row.appendChild(avatar); // empty placeholder for alignment
        }

        const bubble = document.createElement('div');
        bubble.className = 'message-bubble';
        bubble.textContent = msg.content;
        row.appendChild(bubble);

        // Meta (time)
        if (!isConsecutive) {
            const meta = document.createElement('div');
            meta.className = 'message-meta';
            meta.textContent = formatTime(msg.timestamp);
            if (isOwn) {
                meta.textContent = formatTime(msg.timestamp);
            }
            row.appendChild(meta);
        }

        container.appendChild(row);
        container.scrollTop = container.scrollHeight;
    }

    function markRead(conversationId) {
        fetch(`/api/chat/${conversationId}/mark-read/`, {
            method: 'POST',
            headers: csrfHeaders(),
        }).catch(err => console.error('markRead error', err));
    }

    // --------------------------------------------------------
    // Page initialization
    // --------------------------------------------------------

    let chat = null;

    function initChat() {
        const chatPanel = document.getElementById('chat-panel-active');
        if (!chatPanel) return;

        const conversationId = chatPanel.dataset.conversationId;
        const currentUserId = parseInt(chatPanel.dataset.currentUserId, 10);
        if (!conversationId) return;

        chat = new ChatSocket(parseInt(conversationId, 10), currentUserId);
        chat.connect();

        // Composer
        const form = document.getElementById('composer-form');
        const input = document.getElementById('composer-input');
        const sendBtn = document.getElementById('composer-send');

        if (form) {
            form.addEventListener('submit', (e) => {
                e.preventDefault();
                const content = input.value.trim();
                if (!content) return;
                chat.sendMessage(content);
                input.value = '';
                input.style.height = 'auto';
                sendBtn.disabled = true;
                input.focus();
            });
        }

        if (input) {
            input.addEventListener('input', () => {
                // Auto-resize
                input.style.height = 'auto';
                input.style.height = Math.min(input.scrollHeight, 120) + 'px';
                if (sendBtn) sendBtn.disabled = !input.value.trim();

                // Typing indicator
                if (input.value.trim().length > 0) {
                    if (!chat.typingSent) {
                        chat.sendTyping(true);
                        chat.typingSent = true;
                    }
                    clearTimeout(chat.typingTimer);
                    chat.typingTimer = setTimeout(() => {
                        chat.sendTyping(false);
                        chat.typingSent = false;
                    }, 2000);
                } else {
                    if (chat.typingSent) {
                        chat.sendTyping(false);
                        chat.typingSent = false;
                    }
                }
            });

            // Enter to send (without shift)
            input.addEventListener('keydown', (e) => {
                if (e.key === 'Enter' && !e.shiftKey) {
                    e.preventDefault();
                    form.dispatchEvent(new Event('submit'));
                }
            });

            input.focus();
        }

        // Scroll to bottom
        const container = document.getElementById('messages-container');
        if (container) {
            container.scrollTop = container.scrollHeight;
        }
    }

    // --------------------------------------------------------
    // Search filter on conversation list
    // --------------------------------------------------------

    function initSidebarSearch() {
        const search = document.getElementById('sidebar-search');
        if (!search) return;
        search.addEventListener('input', (e) => {
            const q = e.target.value.toLowerCase().trim();
            document.querySelectorAll('.conversation-item').forEach(item => {
                const name = item.dataset.name || '';
                if (!q || name.toLowerCase().includes(q)) {
                    item.classList.remove('hidden');
                } else {
                    item.classList.add('hidden');
                }
            });
        });
    }

    // --------------------------------------------------------
    // Profile color picker
    // --------------------------------------------------------

    function initColorPicker() {
        const picker = document.querySelector('.color-picker');
        if (!picker) return;
        const input = document.getElementById('avatar-color-input');
        picker.querySelectorAll('.color-swatch').forEach(swatch => {
            swatch.addEventListener('click', () => {
                picker.querySelectorAll('.color-swatch').forEach(s => s.classList.remove('selected'));
                swatch.classList.add('selected');
                if (input) input.value = swatch.dataset.color;
                const bigAvatar = document.getElementById('profile-avatar');
                if (bigAvatar) bigAvatar.style.background = swatch.dataset.color;
            });
        });
    }

    // --------------------------------------------------------
    // Live search in new chat / group pages
    // --------------------------------------------------------

    function initLiveUserSearch() {
        const searchInput = document.getElementById('user-search');
        if (!searchInput) return;
        const listEl = document.getElementById('user-search-results');
        if (!listEl) return;
        let timer = null;

        searchInput.addEventListener('input', (e) => {
            clearTimeout(timer);
            const q = e.target.value.trim();
            timer = setTimeout(() => {
                fetch(`/api/search-users/?q=${encodeURIComponent(q)}`)
                    .then(r => r.json())
                    .then(data => {
                        listEl.innerHTML = '';
                        if (data.users.length === 0) {
                            listEl.innerHTML = '<div class="empty-list"><p>No se encontraron usuarios.</p></div>';
                            return;
                        }
                        data.users.forEach(u => {
                            const a = document.createElement('a');
                            a.href = `/chat/start/${u.id}/`;
                            a.className = 'user-list-item';
                            a.innerHTML = `
                                <div class="avatar" style="background:${u.color}">${u.initials}</div>
                                <div class="user-list-info">
                                    <div class="user-list-name">${escapeHtml(u.full_name)}</div>
                                    <div class="user-list-username">@${escapeHtml(u.username)}</div>
                                </div>
                                <div class="user-list-action">
                                    Mensaje
                                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12h14M12 5l7 7-7 7"/></svg>
                                </div>
                            `;
                            listEl.appendChild(a);
                        });
                    });
            }, 250);
        });
    }

    // --------------------------------------------------------
    // Checkbox grid for new group
    // --------------------------------------------------------

    function initCheckboxGrid() {
        const grid = document.querySelector('.checkbox-grid');
        if (!grid) return;
        grid.querySelectorAll('.checkbox-item').forEach(item => {
            const checkbox = item.querySelector('input[type="checkbox"]');
            item.addEventListener('click', (e) => {
                if (e.target !== checkbox) {
                    checkbox.checked = !checkbox.checked;
                }
                item.classList.toggle('selected', checkbox.checked);
            });
        });
    }

    // --------------------------------------------------------
    // Last seen heartbeat
    // --------------------------------------------------------

    function initHeartbeat() {
        setInterval(() => {
            fetch('/api/last-seen/', { method: 'GET' }).catch(() => {});
        }, 30000);
        window.addEventListener('beforeunload', () => {
            fetch('/api/last-seen/', { method: 'GET' }).catch(() => {});
        });
    }

    // --------------------------------------------------------
    // Toast notifications
    // --------------------------------------------------------

    function showToasts() {
        document.querySelectorAll('.toast').forEach(toast => {
            setTimeout(() => {
                toast.style.transition = 'opacity 0.5s, transform 0.5s';
                toast.style.opacity = '0';
                toast.style.transform = 'translateX(20px)';
                setTimeout(() => toast.remove(), 500);
            }, 3500);
        });
    }

    // --------------------------------------------------------
    // Init
    // --------------------------------------------------------

    document.addEventListener('DOMContentLoaded', () => {
        initChat();
        initSidebarSearch();
        initColorPicker();
        initLiveUserSearch();
        initCheckboxGrid();
        initHeartbeat();
        showToasts();
    });

    window.addEventListener('beforeunload', () => {
        if (chat) chat.close();
    });

})();
