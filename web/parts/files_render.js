// نمایش فهرست فایل‌ها و دسته‌بندی‌ها.
    async function fetchInfo() {
        const res = await fetch('/api/info', { credentials: 'include' });
        const info = await res.json();
        settingsState = { ...settingsState, ...(info.settings || {}) };
        serverUrl.textContent = info.manualUrl || info.serverUrl;
        serverNameHeading.textContent = settingsState.serverName || info.appName || 'Transfer';
        connectedDeviceText.textContent = currentDeviceName || '';
        fillSettings();
        const sslCard = document.getElementById('sslCard');
        if (sslCard && info.useHttps) {
            sslCard.style.display = 'grid';
        }
    }

    async function fetchQr() {
        const res = await fetch('/api/qr', { credentials: 'include' });
        qrMount.innerHTML = await res.text();
    }

    async function registerDevice(name) {
        if (window._bootApi) window._bootApi('POST /api/register-client ...');
        await csrfReady;
        currentDeviceName = name.trim();
        localStorage.setItem('negan-device-name', currentDeviceName);
        const payload = {
            deviceName: currentDeviceName,
            browser: navigator.userAgent,
            platform: navigator.platform || '',
            model: '',
            mobile: /Android|iPhone|iPad|Mobile/i.test(navigator.userAgent),
        };
        const res = await fetch('/api/register-client', {
            method: 'POST',
            credentials: 'include',
            headers: { 'Content-Type': 'application/json', ...csrfHeaders() },
            body: JSON.stringify(payload),
        });
        if (window._bootApi) window._bootApi('POST /api/register-client → ' + res.status);
        if (!res.ok) throw new Error('register failed');
        connectedDeviceText.textContent = currentDeviceName;
    }

    function renderCategories() {
        fileCategories.innerHTML = '';
        CATEGORY_ORDER.forEach((category) => {
            const btn = document.createElement('button');
            btn.type = 'button';
            btn.className = `category-btn${currentCategory === category ? ' active' : ''}`;
            btn.textContent = t(`category_${category}`);
            btn.addEventListener('click', () => {
                currentCategory = category;
                renderCategories();
                renderFiles(category);
            });
            fileCategories.appendChild(btn);
        });
    }

    function renderFiles(category) {
        receivedList.innerHTML = '';
        let list = allFiles[category] || [];

        if (searchQuery) {
            const q = searchQuery.toLowerCase();
            list = list.filter(f => f.name.toLowerCase().includes(q) || f.relativePath.toLowerCase().includes(q));
        }

        list = [...list].sort((a, b) => {
            switch (sortMode) {
                case 'date-desc': return new Date(b.modified) - new Date(a.modified);
                case 'date-asc': return new Date(a.modified) - new Date(b.modified);
                case 'name-asc': return a.name.localeCompare(b.name, currentLanguage === 'fa' ? 'fa' : 'en');
                case 'name-desc': return b.name.localeCompare(a.name, currentLanguage === 'fa' ? 'fa' : 'en');
                case 'size-desc': return b.size - a.size;
                case 'size-asc': return a.size - b.size;
                default: return 0;
            }
        });

        updateCounts();
        if (!list.length) {
            const empty = document.createElement('div');
            empty.className = 'empty-state';
            empty.textContent = t('noFiles');
            receivedList.appendChild(empty);
            return;
        }
        list.forEach((file) => {
            const row = document.createElement('div');
            row.className = 'file-row';
            const checkbox = document.createElement('input');
            checkbox.type = 'checkbox';
            checkbox.checked = selectedItems.has(file.relativePath);
            checkbox.addEventListener('change', () => {
                if (checkbox.checked) selectedItems.add(file.relativePath);
                else selectedItems.delete(file.relativePath);
            });

            const thumb = document.createElement('div');
            thumb.className = 'file-thumb';
            if (file.category === 'images') {
                thumb.innerHTML = `<img src="${file.downloadUrl}" alt="" loading="lazy" />`;
            } else if (file.category === 'videos') {
                thumb.innerHTML = `<span class="thumb-icon">${ICONS.videos}</span>`;
            } else if (file.category === 'music') {
                thumb.innerHTML = `<span class="thumb-icon">${ICONS.music}</span>`;
            } else if (file.category === 'documents') {
                thumb.innerHTML = `<span class="thumb-icon">${ICONS.documents}</span>`;
            } else if (file.category === 'archives') {
                thumb.innerHTML = `<span class="thumb-icon">${ICONS.archives}</span>`;
            } else if (file.category === 'code') {
                thumb.innerHTML = `<span class="thumb-icon">${ICONS.code}</span>`;
            } else {
                thumb.innerHTML = `<span class="thumb-icon">${ICONS.others}</span>`;
            }

            const meta = document.createElement('div');
            meta.className = 'file-meta';
            const nameStrong = document.createElement('strong');
            nameStrong.textContent = file.name;
            const sizeSpan = document.createElement('span');
            sizeSpan.textContent = `${formatBytes(file.size)} - ${formatDate(file.modified)}`;
            meta.append(nameStrong, sizeSpan);

            const actions = document.createElement('div');
            actions.className = 'file-actions';

            if (file.category === 'videos' || file.category === 'music') {
                const playBtn = document.createElement('button');
                playBtn.className = 'ghost-btn';
                playBtn.innerHTML = ICONS.play;
                playBtn.title = t('play');
                playBtn.addEventListener('click', () => openMediaPlayer(file));
                actions.appendChild(playBtn);
            }

            const shareBtn = document.createElement('button');
            shareBtn.className = 'ghost-btn';
            shareBtn.innerHTML = ICONS.share;
            shareBtn.title = t('shareLink');
            shareBtn.addEventListener('click', () => createShareLink(file));
            actions.appendChild(shareBtn);

            const renameBtn = document.createElement('button');
            renameBtn.className = 'ghost-btn';
            renameBtn.innerHTML = ICONS.rename;
            renameBtn.title = t('rename');
            renameBtn.addEventListener('click', () => promptRename(file));
            actions.appendChild(renameBtn);

            const deleteBtn = document.createElement('button');
            deleteBtn.className = 'ghost-btn delete-btn';
            deleteBtn.innerHTML = ICONS.trash;
            deleteBtn.title = t('delete');
            deleteBtn.addEventListener('click', () => deleteFile(file));
            actions.appendChild(deleteBtn);

            const link = document.createElement('a');
            link.className = 'download-link';
            link.href = file.downloadUrl;
            link.textContent = t('download');
            actions.appendChild(link);

            row.append(checkbox, thumb, meta, actions);
            receivedList.appendChild(row);
        });
    }
