// چت و ابزارهای مدیریت.
    async function loadChatMessages() {
        try {
            const res = await fetch('/api/chat/messages', { credentials: 'include' });
            const data = await res.json();
            if (!chatMessages) return;
            chatMessages.innerHTML = '';
            (data.messages || []).forEach(msg => {
                const div = document.createElement('div');
                div.className = 'log-entry';
                const sender = document.createElement('span');
                sender.className = 'log-action';
                sender.textContent = msg.sender;
                const text = document.createElement('div');
                text.textContent = msg.text;
                text.style.color = 'var(--text)';
                const time = document.createElement('div');
                time.className = 'log-time';
                time.textContent = formatDate(msg.timestamp * 1000);
                div.append(sender, text, time);
                chatMessages.appendChild(div);
            });
            chatMessages.scrollTop = chatMessages.scrollHeight;
        } catch (_e) {}
    }

    if (chatSendBtn && chatInput) {
        chatSendBtn.addEventListener('click', async () => {
            const text = chatInput.value.trim();
            if (!text) return;
            try {
                await fetch('/api/chat/send', {
                    method: 'POST',
                    credentials: 'include',
                    headers: { 'Content-Type': 'application/json', ...csrfHeaders() },
                    body: JSON.stringify({ text }),
                });
                chatInput.value = '';
                await loadChatMessages();
            } catch (_e) {}
        });
        chatInput.addEventListener('keydown', (e) => {
            if (e.key === 'Enter') chatSendBtn.click();
        });
    }

    async function loadAdminDevices() {
        try {
            const res = await fetch('/api/clients', { credentials: 'include' });
            if (!res.ok) return;
            const data = await res.json();
            const list = document.getElementById('adminDeviceList');
            if (!list) return;
            list.innerHTML = '';
            (data.clients || []).forEach(client => {
                const row = document.createElement('div');
                row.className = 'device-card';
                const name = document.createElement('strong');
                name.textContent = client.deviceName || 'Unknown';
                const info = document.createElement('span');
                info.textContent = `${client.platform || ''} ${client.browser ? '- ' + client.browser.substring(0, 30) : ''}`;
                row.append(name, info);
                list.appendChild(row);
            });
            if (!data.clients || !data.clients.length) {
                list.innerHTML = `<div class="empty-state">${t('clientsEmpty')}</div>`;
            }
        } catch (_e) {}
    }
