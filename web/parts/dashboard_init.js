// ورود به داشبورد و رویدادهای راه‌اندازی.
    async function enterDashboard() {
        if (window._boot) window._boot('enterDashboard() → showing dashboard');
        welcomeScreen.classList.add('hidden');
        dashboard.classList.remove('hidden');
        if (window._bootApi) window._bootApi('GET /api/info ...');
        await runStartupTask('fetchInfo', fetchInfo);
        if (window._bootApi) window._bootApi('GET /api/info OK');
        await runStartupTask('fetchQr', fetchQr);
        if (window._boot) window._boot('fetching files/peers/clients...');
        await Promise.all([
            runStartupTask('loadFiles', loadFiles),
            runStartupTask('fetchPeers', fetchPeers),
            runStartupTask('fetchClients', fetchClients),
            runStartupTask('loadHardwareInfo', loadHardwareInfo),
            runStartupTask('fetchStorageInfo', fetchStorageInfo),
            runStartupTask('loadChatMessages', loadChatMessages),
            runStartupTask('loadAdminDevices', loadAdminDevices),
        ]);
        if (window._boot) window._boot('all data loaded');
        renderTransferLog();
        startPolling();
        connectWebSocket();
        switchView('transfer');
        if (window._boot) window._boot('DASHBOARD READY');
        finishBoot();
    }

    deviceForm.addEventListener('submit', async (event) => {
        event.preventDefault();
        const name = deviceNameField.value.trim();
        if (!name) return;
        if (window._boot) window._boot('deviceForm submitted: ' + name);
        try {
            await registerDevice(name);
            if (window._boot) window._boot('registerDevice OK');
            await enterDashboard();
        } catch (e) {
            if (window._bootErr) window._bootErr('submit CRASH: ' + e.message);
            showNotification(t('sessionExpired'));
        }
    });

    // همه دکمه‌های تغییر زبان باید یک رفتار واحد داشته باشند:
    // قبلاً فقط langToggleBtn شنونده داشت و دکمه‌های صفحه ورود/راه‌اندازی
    // هیچ کاری نمی‌کردند.
    function toggleLanguage() {
        currentLanguage = currentLanguage === 'fa' ? 'en' : 'fa';
        localStorage.setItem('negan-language', currentLanguage);
        applyTranslations();
    }
    [langToggleBtn, langToggleBtn2, langToggleBtn3].forEach((btn) => {
        if (btn) btn.addEventListener('click', toggleLanguage);
    });

    drop.addEventListener('dragover', (event) => {
        event.preventDefault();
        drop.classList.add('drag-over');
    });
    drop.addEventListener('dragleave', () => drop.classList.remove('drag-over'));
    drop.addEventListener('drop', async (event) => {
        event.preventDefault();
        drop.classList.remove('drag-over');
        const files = await extractDroppedFiles(event.dataTransfer);
        await uploadFiles(files);
    });
    drop.addEventListener('click', () => input.click());
    input.addEventListener('change', async (event) => {
        await uploadFiles(event.target.files);
        input.value = '';
    });
    folderInput.addEventListener('change', async (event) => {
        await uploadFiles(event.target.files);
        folderInput.value = '';
    });

    refreshBtn.addEventListener('click', async () => {
        await loadFiles();
        await fetchClients();
    });

    createFolderBtn.addEventListener('click', async () => {
        const name = prompt(t('folderName'));
        if (!name || !name.trim()) return;
        try {
            const res = await fetch('/create-folder', {
                method: 'POST',
                credentials: 'include',
                headers: { 'Content-Type': 'application/json', ...csrfHeaders() },
                body: JSON.stringify({ name: name.trim() }),
            });
            if (!res.ok) {
                const data = await res.json();
                alert(data.detail || t('renameFailed'));
                return;
            }
            await loadFiles();
        } catch (_error) {}
    });

    fileSearchInput.addEventListener('input', (e) => {
        searchQuery = e.target.value;
        renderFiles(currentCategory);
    });

    fileSortSelect.addEventListener('change', (e) => {
        sortMode = e.target.value;
        renderFiles(currentCategory);
    });

    if (selectAllBtn) {
        selectAllBtn.addEventListener('click', () => {
            const list = allFiles[currentCategory] || [];
            const allSelected = list.every(f => selectedItems.has(f.relativePath));
            if (allSelected) {
                selectedItems.clear();
            } else {
                list.forEach(f => selectedItems.add(f.relativePath));
            }
            renderFiles(currentCategory);
        });
    }

    if (deleteSelectedBtn) {
        deleteSelectedBtn.addEventListener('click', async () => {
            if (!selectedItems.size) return;
            if (!confirm(t('deleteSelectedConfirm', { count: selectedItems.size }))) return;
            for (const path of selectedItems) {
                try {
                    await fetch('/delete-file', {
                        method: 'POST',
                        credentials: 'include',
                        headers: { 'Content-Type': 'application/json', ...csrfHeaders() },
                        body: JSON.stringify({ path }),
                    });
                } catch (_e) {}
            }
            selectedItems.clear();
            await loadFiles();
        });
    }

    if (downloadSelectedBtn) {
        downloadSelectedBtn.addEventListener('click', () => {
            if (!selectedItems.size) return;
            downloadZipBtn.click();
        });
    }

    copyUrlBtn.addEventListener('click', async () => {
        try {
            await navigator.clipboard.writeText(serverUrl.textContent);
            copyUrlBtn.textContent = t('copied');
            setTimeout(() => { copyUrlBtn.textContent = t('copy'); }, 1200);
        } catch (_error) {
            copyUrlBtn.textContent = t('copyFailed');
            setTimeout(() => { copyUrlBtn.textContent = t('copy'); }, 1200);
        }
    });

    downloadZipBtn.addEventListener('click', async () => {
        if (!selectedItems.size) {
            alert(t('zipNeedSelection'));
            return;
        }
        const oldText = downloadZipBtn.textContent;
        downloadZipBtn.textContent = t('zipPreparing');
        try {
            const res = await fetch('/download-zip', {
                method: 'POST',
                credentials: 'include',
                headers: { 'Content-Type': 'application/json', ...csrfHeaders() },
                body: JSON.stringify({ items: Array.from(selectedItems) }),
            });
            if (!res.ok) throw new Error('zip failed');
            const payload = await res.json();
            const link = document.createElement('a');
            link.href = payload.url;
            link.download = payload.name || 'bundle.zip';
            document.body.appendChild(link);
            link.click();
            link.remove();
        } catch (_error) {
            alert(t('zipFailed'));
        } finally {
            downloadZipBtn.textContent = oldText;
        }
    });

    settingsForm.addEventListener('submit', async (event) => {
        event.preventDefault();
        const payload = {
            serverName: serverNameInput.value.trim(),
            defaultLanguage: defaultLanguageSelect.value,
            refreshInterval: Number(refreshIntervalInput.value || 5000),
            preferredPort: Number(preferredPortInput.value || 8000),
            uploadSpeedLimit: Number((uploadSpeedLimitInput && uploadSpeedLimitInput.value) || 0),
            downloadSpeedLimit: Number((downloadSpeedLimitInput && downloadSpeedLimitInput.value) || 0),
        };
        const res = await fetch('/api/settings', {
            method: 'POST',
            credentials: 'include',
            headers: { 'Content-Type': 'application/json', ...csrfHeaders() },
            body: JSON.stringify(payload),
        });
        const data = await res.json();
        settingsState = { ...settingsState, ...(data.settings || {}) };
        currentLanguage = settingsState.defaultLanguage || currentLanguage;
        localStorage.setItem('negan-language', currentLanguage);
        settingsStatus.textContent = data.restartRequired ? t('settingsRestart') : t('settingsSaved');
        await fetchInfo();
        applyTranslations();
        startPolling();
    });

    clearHistoryBtn.addEventListener('click', async () => {
        if (!confirm(t('clearHistoryConfirm'))) return;
        try {
            const res = await fetch('/clear-history', {
                method: 'POST',
                credentials: 'include',
                headers: csrfHeaders(),
            });
            if (!res.ok) throw new Error('clear failed');
            settingsStatus.textContent = t('clearHistorySuccess');
            await loadFiles();
        } catch (_error) {
            settingsStatus.textContent = t('clearHistoryFailed');
        }
    });

    async function loadHardwareInfo() {
        try {
            const res = await fetch('/api/hardware', { credentials: 'include' });
            if (!res.ok) return;
            const data = await res.json();
            renderHardwareInfo(data);
        } catch (_error) {}
    }

    function renderHardwareInfo(info) {
        const settingsSection = document.getElementById('section-settings');
        let hardwareCard = document.getElementById('hardwareCard');
        if (!hardwareCard) {
            hardwareCard = document.createElement('div');
            hardwareCard.id = 'hardwareCard';
            hardwareCard.className = 'section-card';
            settingsSection.appendChild(hardwareCard);
        }
        const system = info.system || {};
        const cpu = info.cpu || {};
        const memory = info.memory || {};
        const disks = info.disks || [];
        const network = info.network || {};
        const battery = info.battery || {};
        const gpu = info.gpu || {};

        let html = `<div class="section-head"><h3>${escapeHtml(t('hardware'))}</h3></div>`;
        html += `<div class="hardware-grid">`;
        html += `<div class="hardware-item"><strong>${escapeHtml(t('cpu'))}</strong><span>${escapeHtml(cpu.brand || 'N/A')} (${cpu.cores_logical || 0} cores)</span><span>${cpu.usage_percent || 0}%</span></div>`;
        html += `<div class="hardware-item"><strong>${escapeHtml(t('memory'))}</strong><span>${memory.total_gb || 0} GB</span><span>${memory.used_percent || 0}%</span></div>`;
        html += `<div class="hardware-item"><strong>${escapeHtml(t('network'))}</strong><span>${escapeHtml(network.hostname || 'N/A')}</span><span>${escapeHtml(network.ip || 'N/A')}</span></div>`;
        if (battery.present) {
            html += `<div class="hardware-item"><strong>${escapeHtml(t('battery'))}</strong><span>${battery.percent}%</span><span>${battery.charging ? ICONS.battery : ''}</span></div>`;
        }
        if (gpu.available) {
            gpu.devices.forEach(device => {
                html += `<div class="hardware-item"><strong>${escapeHtml(t('gpu'))}</strong><span>${escapeHtml(device.description)}</span></div>`;
            });
        }
        disks.forEach(disk => {
            html += `<div class="hardware-item"><strong>${escapeHtml(t('disks'))}</strong><span>${escapeHtml(disk.mountpoint)}</span><span>${disk.free_gb}GB free / ${disk.total_gb}GB</span></div>`;
        });
        html += `</div>`;
        hardwareCard.innerHTML = html;
    }

    disconnectBtn.addEventListener('click', async () => {
        const res = await fetch('/disconnect', { method: 'POST', credentials: 'include', headers: csrfHeaders() });
        if (!res.ok) {
            alert(t('disconnectFailed'));
            return;
        }
        localStorage.removeItem('negan-device-name');
        window.location.reload();
    });

    currentDeviceName = localStorage.getItem('negan-device-name') || '';
    if (currentDeviceName) {
        deviceNameField.value = currentDeviceName;
    }
    // بدون تم ذخیره‌شده باید تم سیستم (auto) اعمال شود، نه dark ثابت؛
    // وگرنه ذخیره شدن dark در initThemeSelector را کامل می‌کند.
    if (localStorage.getItem('negan-theme')) {
        applyTheme(currentTheme);
    } else {
        applySystemTheme(true);
    }
    applyCustomBackground();
    initThemeSelector();
    initBackgroundCustomizer();
    applyTranslations();

    authSetupForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const pw = authSetupPassword.value;
        if (!pw) return;
        if (window._bootApi) window._bootApi('POST /api/auth/set-password ...');
        const ok = await handleSetPassword(pw);
        if (window._bootApi) window._bootApi('set-password result: ' + ok);
        if (ok) {
            window.location.reload();
        }
    });

    authLoginForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const pw = authLoginPassword.value;
        if (!pw) return;
        if (window._bootApi) window._bootApi('POST /api/auth/login ...');
        const ok = await handleLogin(pw);
        if (window._bootApi) window._bootApi('login result: ' + ok);
        if (ok) {
            window.location.reload();
        }
    });

    (async () => {
        if (window._boot) window._boot('async init starting');
        try {
            const loggedIn = await initAuth();
            if (window._boot) window._boot('initAuth returned: ' + loggedIn);
            if (loggedIn) {
                welcomeScreen.classList.remove('hidden');
                if (window._boot) window._boot('welcomeScreen shown (session valid)');
                finishBoot();
            }
        } catch (e) {
            if (window._bootErr) window._bootErr('initAuth CRASH: ' + e.message);
        }
    })();

    document.addEventListener('keydown', (e) => {
        if (e.ctrlKey || e.metaKey) {
            switch (e.key) {
                case 'f':
                    e.preventDefault();
                    switchView('files');
                    setTimeout(() => fileSearchInput && fileSearchInput.focus(), 100);
                    break;
                case 'u':
                    e.preventDefault();
                    switchView('transfer');
                    setTimeout(() => input.click(), 100);
                    break;
                case '1':
                    e.preventDefault();
                    switchView('transfer');
                    break;
                case '2':
                    e.preventDefault();
                    switchView('files');
                    break;
                case '3':
                    e.preventDefault();
                    switchView('devices');
                    break;
                case '4':
                    e.preventDefault();
                    switchView('remote');
                    break;
                case '5':
                    e.preventDefault();
                    switchView('settings');
                    break;
            }
        }
        if (e.key === 'Escape') {
            const modal = document.querySelector('.media-modal');
            if (modal) modal.remove();
        }
        if (e.key === '/' && !e.ctrlKey && !e.metaKey) {
            const active = document.activeElement;
            if (active && (active.tagName === 'INPUT' || active.tagName === 'TEXTAREA' || active.tagName === 'SELECT')) return;
            e.preventDefault();
            switchView('files');
            setTimeout(() => fileSearchInput && fileSearchInput.focus(), 100);
        }
    });
