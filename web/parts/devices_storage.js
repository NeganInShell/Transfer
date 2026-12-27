// هم‌پی‌ها، دستگاه‌ها، فضای ذخیره و تاریخچه.
    function renderPeers() {
        peerList.innerHTML = '';
        if (!peersCache.length) {
            peerList.innerHTML = `<div class="empty-state">${t('peersEmpty')}</div>`;
            return;
        }
        peersCache.forEach((peer) => {
            const row = document.createElement('div');
            row.className = 'device-card';
            const nameStrong = document.createElement('strong');
            nameStrong.textContent = peer.name;
            const ipSpan = document.createElement('span');
            ipSpan.textContent = peer.ip;
            row.append(nameStrong, ipSpan);
            peerList.appendChild(row);
        });
    }

    function renderClients() {
        clientList.innerHTML = '';
        if (!clientsCache.length) {
            clientList.innerHTML = `<div class="empty-state">${t('clientsEmpty')}</div>`;
            return;
        }
        clientsCache.forEach((client) => {
            const row = document.createElement('div');
            row.className = 'device-card';
            const nameStrong = document.createElement('strong');
            nameStrong.textContent = client.deviceName || 'Device';
            const platformSpan = document.createElement('span');
            platformSpan.textContent = client.platform || '';
            row.append(nameStrong, platformSpan);
            clientList.appendChild(row);
        });
    }

    async function loadFiles() {
        try {
            const res = await fetch('/files', { credentials: 'include', cache: 'no-store' });
            if (!res.ok) throw new Error('files failed');
            allFiles = await res.json();
            if (!(allFiles[currentCategory] || []).length) {
                currentCategory = CATEGORY_ORDER.find((category) => (allFiles[category] || []).length > 0) || 'images';
            }
            renderCategories();
            renderFiles(currentCategory);
        } catch (_error) {
            receivedList.innerHTML = `<div class="empty-state">${t('loadFailed')}</div>`;
        }
    }

    async function fetchPeers() {
        const res = await fetch('/api/peers', { credentials: 'include', cache: 'no-store' });
        const payload = await res.json();
        peersCache = payload.peers || [];
        renderPeers();
    }

    async function fetchClients() {
        const res = await fetch('/api/clients', { credentials: 'include', cache: 'no-store' });
        if (!res.ok) return;
        const payload = await res.json();
        clientsCache = payload.clients || [];
        renderClients();
    }

    async function fetchStorageInfo() {
        try {
            const res = await fetch('/api/storage', { credentials: 'include' });
            if (!res.ok) return;
            const data = await res.json();
            renderStorageInfo(data);
        } catch (_error) {}
    }

    function renderStorageInfo(info) {
        const bar = document.getElementById('storageBar');
        const text = document.getElementById('storageText');
        if (!bar || !text) return;
        const usedGB = (info.totalSize / (1024 ** 3)).toFixed(2);
        const freeGB = (info.diskFree / (1024 ** 3)).toFixed(2);
        const totalGB = (info.diskTotal / (1024 ** 3)).toFixed(2);
        const usedPercent = info.diskTotal > 0 ? Math.round((info.totalSize / info.diskTotal) * 100) : 0;
        bar.style.width = `${Math.min(usedPercent, 100)}%`;
        text.textContent = t('storageInfo', { files: info.fileCount, used: usedGB, free: freeGB });
        if (usedPercent > 90) {
            bar.style.background = 'linear-gradient(90deg, #f87171, #ef4444)';
        }
    }

    function renderTransferLog() {
        const list = document.getElementById('transferLogList');
        if (!list) return;
        list.innerHTML = '';
        if (!transferLog.length) {
            list.innerHTML = `<div class="empty-state">${t('logEmpty')}</div>`;
            return;
        }
        transferLog.slice(0, 50).forEach(entry => {
            const div = document.createElement('div');
            div.className = 'log-entry';
            let actionText = '';
            if (entry.action === 'upload') actionText = t('logUpload', { name: entry.name, size: formatBytes(entry.size || 0) });
            else if (entry.action === 'download') actionText = t('logDownload', { name: entry.name });
            else if (entry.action === 'delete') actionText = t('logDelete', { name: entry.name });
            const actionSpan = document.createElement('span');
            actionSpan.className = 'log-action';
            actionSpan.textContent = actionText;
            const timeDiv = document.createElement('div');
            timeDiv.className = 'log-time';
            timeDiv.textContent = formatDate(entry.time);
            div.append(actionSpan, timeDiv);
            list.appendChild(div);
        });
    }

    // --- WebRTC remote streaming (server only relays signaling; video is P2P over LAN) ---
