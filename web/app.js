window.addEventListener('DOMContentLoaded', () => {
    window._appBooted = true;
    if (window._boot) window._boot('DOMContentLoaded fired');
    const translations = window.NEGAN_TRANSLATIONS || {};
    if (window._boot) window._boot('translations loaded: ' + (typeof translations.fa === 'object' ? 'OK' : 'MISSING'));
    const CATEGORY_ORDER = ['images', 'videos', 'music', 'documents', 'archives', 'code', 'others'];
    const NAV_ITEMS = ['transfer', 'files', 'devices', 'remote', 'admin', 'settings'];
    const MAX_PARALLEL_UPLOADS = 3;

    const ICONS = {
        videos: '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="2" y="4" width="20" height="16" rx="3"/><path d="M9 8l5 4-5 4"/></svg>',
        music: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 18V5l11-2v13"/><circle cx="6.5" cy="18" r="2.5"/><circle cx="17.5" cy="16" r="2.5"/></svg>',
        documents: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6"/><path d="M9 13h6M9 17h6"/></svg>',
        archives: '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="7" width="18" height="14" rx="2"/><path d="M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/><circle cx="12" cy="14" r="3"/></svg>',
        code: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 6l-4 6 4 6"/><path d="M16 6l4 6-4 6"/><path d="M13 4l-3 16"/></svg>',
        others: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 6a2 2 0 0 1 2-2h6l2 2h8a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/></svg>',
        play: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5l12 7-12 7z"/></svg>',
        share: '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="6" cy="12" r="2.5"/><circle cx="17" cy="6" r="2.5"/><circle cx="17" cy="18" r="2.5"/><path d="M8.3 10.8l6.4-3.6M8.3 13.2l6.4 3.6"/></svg>',
        rename: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z"/></svg>',
        trash: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 7h16"/><path d="M10 11v6M14 11v6"/><path d="M6 7l1.5-2h9L18 7"/><path d="M9 20h6M12 20v-9"/></svg>',
        close: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg>',
        menu: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 6h16M4 12h16M4 18h16"/></svg>',
        camera: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 8h3l2-3h6l2 3h3a1 1 0 0 1 1 1v10a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V9a1 1 0 0 1 1-1z"/><circle cx="12" cy="13" r="4"/></svg>',
        display: '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="2" y="5" width="20" height="13" rx="2"/><path d="M8 20h8M12 18v2"/></svg>',
        flash: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M13 2L4 14h6l-1 8 9-12h-6z"/></svg>',
        stop: '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="6" y="5" width="12" height="14" rx="2"/></svg>',
        battery: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 7h14a1 1 0 0 1 1 1v10a1 1 0 0 1-1 1H3a1 1 0 0 1-1-1V8a1 1 0 0 1 1-1z"/><path d="M18 10h2v4h-2z"/><path d="M8 10h3M11 13h5M8 16h3"/></svg>'
    };

    const welcomeScreen = document.getElementById('welcomeScreen');
    const authScreen = document.getElementById('authScreen');
    const authSetup = document.getElementById('authSetup');
    const authLogin = document.getElementById('authLogin');
    const authSetupForm = document.getElementById('authSetupForm');
    const authSetupPassword = document.getElementById('authSetupPassword');
    const authLoginForm = document.getElementById('authLoginForm');
    const authLoginPassword = document.getElementById('authLoginPassword');
    const authError = document.getElementById('authError');
    const dashboard = document.getElementById('dashboard');
    const deviceForm = document.getElementById('deviceForm');
    const deviceNameField = document.getElementById('deviceNameField');
    const langToggleBtn = document.getElementById('langToggleBtn');
    const serverUrl = document.getElementById('serverUrl');
    const copyUrlBtn = document.getElementById('copyUrlBtn');
    const serverNameHeading = document.getElementById('serverNameHeading');
    const connectedDeviceText = document.getElementById('connectedDeviceText');
    const desktopNav = document.getElementById('desktopNav');
    const bottomNav = document.getElementById('bottomNav');
    const drop = document.getElementById('drop');
    const input = document.getElementById('fileInput');
    const folderInput = document.getElementById('folderInput');
    const uploadList = document.getElementById('uploadList');
    const uploadSummary = document.getElementById('uploadSummary');
    const fileCategories = document.getElementById('fileCategories');
    const receivedList = document.getElementById('receivedList');
    const fileCount = document.getElementById('fileCount');
    const refreshBtn = document.getElementById('refreshBtn');
    const createFolderBtn = document.getElementById('createFolderBtn');
    const downloadZipBtn = document.getElementById('downloadZipBtn');
    const selectAllBtn = document.getElementById('selectAllBtn');
    const deleteSelectedBtn = document.getElementById('deleteSelectedBtn');
    const downloadSelectedBtn = document.getElementById('downloadSelectedBtn');
    const fileSearchInput = document.getElementById('fileSearchInput');
    const fileSortSelect = document.getElementById('fileSortSelect');
    const clientList = document.getElementById('clientList');
    const peerList = document.getElementById('peerList');
    const settingsForm = document.getElementById('settingsForm');
    const serverNameInput = document.getElementById('serverNameInput');
    const defaultLanguageSelect = document.getElementById('defaultLanguageSelect');
    const refreshIntervalInput = document.getElementById('refreshIntervalInput');
    const preferredPortInput = document.getElementById('preferredPortInput');
    const uploadSpeedLimitInput = document.getElementById('uploadSpeedLimitInput');
    const downloadSpeedLimitInput = document.getElementById('downloadSpeedLimitInput');
    const settingsStatus = document.getElementById('settingsStatus');
    const clearHistoryBtn = document.getElementById('clearHistoryBtn');
    const disconnectBtn = document.getElementById('disconnectBtn');
    const qrMount = document.getElementById('qrMount');
    if (window._boot) window._boot('DOM elements found: ' + (authScreen ? 'authScreen OK' : 'authScreen MISSING'));

    let currentLanguage = localStorage.getItem('negan-language') || 'fa';
    let currentCategory = 'images';
    let currentView = 'transfer';
    let allFiles = {};
    let selectedItems = new Set();
    let activeUploads = 0;
    let peersCache = [];
    let clientsCache = [];
    let currentDeviceName = localStorage.getItem('negan-device-name') || '';
    let settingsState = { serverName: 'Transfer', defaultLanguage: currentLanguage, refreshInterval: 5000, preferredPort: 8000 };
    let refreshTimer = null;
    let peerTimer = null;
    let ws = null;
    let wsReconnectTimer = null;
    let wsReconnectAttempts = 0;
    const WS_MAX_RECONNECT = 10;
    let currentTheme = localStorage.getItem('negan-theme') || 'dark';
    let customBg = localStorage.getItem('negan-custom-bg') || '';
    let searchQuery = '';
    let sortMode = 'date-desc';
    let transferLog = [];
    try {
        const savedTransferLog = localStorage.getItem('negan-transfer-log');
        transferLog = savedTransferLog ? JSON.parse(savedTransferLog) : [];
    } catch (_error) {
        transferLog = [];
    }
    let csrfToken = '';

    async function fetchCsrfToken() {
        if (window._bootApi) window._bootApi('GET /api/csrf ...');
        try {
            const res = await fetch('/api/csrf', { credentials: 'include' });
            if (window._bootApi) window._bootApi('GET /api/csrf → ' + res.status);
            if (res.ok) {
                const data = await res.json();
                csrfToken = data.csrfToken || '';
            }
        } catch (e) {
            if (window._bootApi) window._bootApi('GET /api/csrf FAILED: ' + e.message);
        }
    }

    function csrfHeaders() {
        return csrfToken ? { 'X-CSRF-Token': csrfToken } : {};
    }

    async function checkAuthStatus() {
        if (window._bootApi) window._bootApi('GET /api/auth/status ...');
        try {
            const res = await fetch('/api/auth/status', { credentials: 'include' });
            const data = await res.json();
            if (window._bootApi) window._bootApi('GET /api/auth/status → ' + res.status + ' pw=' + data.passwordRequired + ' sess=' + data.sessionValid);
            return data;
        } catch (e) {
            if (window._bootApi) window._bootApi('GET /api/auth/status FAILED: ' + e.message);
            return { passwordRequired: false, sessionValid: false };
        }
    }

    async function handleSetPassword(password) {
        const res = await fetch('/api/auth/set-password', {
            method: 'POST',
            credentials: 'include',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ password }),
        });
        const data = await res.json();
        if (data.status === 'ok') return true;
        authError.textContent = data.message || 'Failed';
        authError.style.display = 'block';
        return false;
    }

    async function handleLogin(password) {
        const res = await fetch('/api/auth/login', {
            method: 'POST',
            credentials: 'include',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ password }),
        });
        const data = await res.json();
        if (data.status === 'ok') return true;
        authError.textContent = data.message || 'Failed';
        authError.style.display = 'block';
        return false;
    }

    async function initAuth() {
        authScreen.classList.add('hidden');
        if (window._boot) window._boot('initAuth() called');
        const status = await checkAuthStatus();
        if (window._boot) window._boot('auth status: pw=' + status.passwordRequired + ' sess=' + status.sessionValid);
        if (!status.passwordRequired) {
            authScreen.classList.remove('hidden');
            authSetup.classList.remove('hidden');
            authLogin.classList.add('hidden');
            if (window._boot) window._boot('showing auth setup screen');
            finishBoot();
            return false;
        }
        if (status.sessionValid) {
            if (window._boot) window._boot('session valid → welcome screen');
            return true;
        }
        authScreen.classList.remove('hidden');
        authSetup.classList.add('hidden');
        authLogin.classList.remove('hidden');
        if (window._boot) window._boot('showing login screen');
        finishBoot();
        return false;
    }

    function finishBoot() {
        if (window._bootFailsafe) window._bootFailsafe();
        else {
            const overlay = document.getElementById('bootOverlay');
            if (overlay) overlay.remove();
        }
    }

    async function runStartupTask(name, task) {
        try {
            await task();
        } catch (error) {
            if (window._bootErr) window._bootErr(`${name} failed: ${error.message}`);
        }
    }

    if (window._boot) window._boot('calling fetchCsrfToken()');
    const csrfReady = fetchCsrfToken();

    function t(key, vars = {}) {
        const dictionary = translations[currentLanguage] || translations.fa || {};
        const fallbackDictionary = translations.fa || {};
        let value = dictionary[key] || fallbackDictionary[key] || key;
        for (const [name, item] of Object.entries(vars)) {
            value = value.replace(`{${name}}`, item);
        }
        return value;
    }

    function escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    function applyTranslations() {
        if (window._boot) window._boot('applyTranslations()');
        document.documentElement.lang = currentLanguage;
        document.documentElement.dir = t('dir');
        document.body.classList.toggle('rtl', currentLanguage === 'fa');
        document.title = t('title');
        langToggleBtn.textContent = currentLanguage === 'fa' ? 'English' : 'فارسی';
        document.querySelectorAll('[data-i18n]').forEach((node) => {
            node.textContent = t(node.dataset.i18n);
        });
        copyUrlBtn.textContent = t('copy');
        renderNav();
        renderCategories();
        renderFiles(currentCategory);
        renderPeers();
        renderClients();
        updateUploadSummary();
        updateCounts();
    }

    // Icons for the mobile bottom nav (desktop nav is text-only and unchanged).
    const NAV_ICONS = {
        transfer: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 15v-10M12 5l4 4M12 5l-4 4M5 19h14"/></svg>',
        files: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6M9 13h6M9 17h6"/></svg>',
        devices: '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="2" y="5" width="20" height="13" rx="2"/><path d="M8 20h8M12 18v2"/></svg>',
        remote: '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="7" y="2" width="10" height="20" rx="2"/><path d="M10 7h4M10 11h4M10 15h4"/></svg>',
        admin: '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="8" r="4"/><path d="M4 21c0-4 3.6-7 8-7s8 3 8 7"/></svg>',
        settings: '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3M5 5l2 2M17 17l2 2M19 5l-2 2M7 17l-2 2"/></svg>',
    };

    function renderNav() {
        // Desktop nav: text-only buttons (unchanged layout).
        desktopNav.innerHTML = '';
        NAV_ITEMS.forEach((item) => {
            const btn = document.createElement('button');
            btn.type = 'button';
            btn.className = `nav-btn${currentView === item ? ' active' : ''}`;
            btn.textContent = t(`nav_${item}`);
            btn.addEventListener('click', () => switchView(item));
            desktopNav.appendChild(btn);
        });

        // Mobile bottom nav: icon + label buttons (shown only under 768px).
        bottomNav.innerHTML = '';
        NAV_ITEMS.forEach((item) => {
            const btn = document.createElement('button');
            btn.type = 'button';
            btn.className = `nav-btn${currentView === item ? ' active' : ''}`;
            btn.innerHTML = NAV_ICONS[item] || '';
            const label = document.createElement('span');
            label.textContent = t(`nav_${item}`);
            btn.appendChild(label);
            btn.addEventListener('click', () => switchView(item));
            bottomNav.appendChild(btn);
        });
    }

    function switchView(view) {
        currentView = view;
        document.querySelectorAll('.view-section').forEach((section) => {
            section.classList.toggle('hidden', section.id !== `section-${view}`);
            section.classList.toggle('active', section.id === `section-${view}`);
        });
        renderNav();
    }

    function updateUploadSummary() {
        uploadSummary.textContent = activeUploads > 0 ? t('runningUploads', { count: activeUploads }) : t('uploadReady');
    }

    function updateCounts() {
        const totalFiles = Object.values(allFiles).reduce((sum, items) => sum + items.length, 0);
        fileCount.textContent = t('fileCount', { count: totalFiles });
    }

    function fillSettings() {
        serverNameInput.value = settingsState.serverName || 'Transfer';
        defaultLanguageSelect.value = settingsState.defaultLanguage || currentLanguage;
        refreshIntervalInput.value = settingsState.refreshInterval || 5000;
        preferredPortInput.value = settingsState.preferredPort || 8000;
        if (uploadSpeedLimitInput) uploadSpeedLimitInput.value = settingsState.uploadSpeedLimit || 0;
        if (downloadSpeedLimitInput) downloadSpeedLimitInput.value = settingsState.downloadSpeedLimit || 0;
    }

    function formatBytes(bytes) {
        if (!Number.isFinite(bytes) || bytes < 1024) return `${bytes || 0} B`;
        const units = ['KB', 'MB', 'GB', 'TB'];
        let value = bytes;
        let unit = -1;
        while (value >= 1024 && unit < units.length - 1) {
            value /= 1024;
            unit += 1;
        }
        return `${value.toFixed(value >= 100 ? 0 : 1)} ${units[unit]}`;
    }

    function formatDate(value) {
        if (!value) return t('unknownTime');
        const date = new Date(value);
        if (Number.isNaN(date.getTime())) return value;
        return date.toLocaleString(currentLanguage === 'fa' ? 'fa-IR' : 'en-US');
    }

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

    async function deleteFile(file) {
        if (!confirm(t('deleteConfirm', { name: file.name }))) return;
        try {
            const res = await fetch('/delete-file', {
                method: 'POST',
                credentials: 'include',
                headers: { 'Content-Type': 'application/json', ...csrfHeaders() },
                body: JSON.stringify({ path: file.relativePath }),
            });
            if (!res.ok) throw new Error('delete failed');
            await loadFiles();
        } catch (_error) {}
    }

    async function promptRename(file) {
        const newName = prompt(t('renamePrompt'), file.name);
        if (!newName || newName === file.name) return;
        try {
            const res = await fetch('/rename-file', {
                method: 'POST',
                credentials: 'include',
                headers: { 'Content-Type': 'application/json', ...csrfHeaders() },
                body: JSON.stringify({ oldPath: file.relativePath, newName: newName }),
            });
            if (!res.ok) {
                const data = await res.json();
                alert(data.detail || t('renameFailed'));
                return;
            }
            await loadFiles();
        } catch (_error) {
            alert(t('renameFailed'));
        }
    }

    function openMediaPlayer(file) {
        if (file.category === 'documents') {
            openDocPreview(file);
            return;
        }
        const modal = document.createElement('div');
        modal.className = 'media-modal';
        modal.addEventListener('click', (e) => {
            if (e.target === modal) modal.remove();
        });

        const content = document.createElement('div');
        content.className = 'media-modal-content';

        const closeBtn = document.createElement('button');
        closeBtn.className = 'media-close';
        closeBtn.innerHTML = ICONS.close;
        closeBtn.addEventListener('click', () => modal.remove());
        content.appendChild(closeBtn);

        if (file.category === 'videos') {
            const video = document.createElement('video');
            video.src = file.downloadUrl;
            video.controls = true;
            video.autoplay = true;
            video.style.maxWidth = '90vw';
            video.style.maxHeight = '80vh';
            content.appendChild(video);
        } else if (file.category === 'music') {
            const audio = document.createElement('audio');
            audio.src = file.downloadUrl;
            audio.controls = true;
            audio.autoplay = true;
            content.appendChild(audio);

            const title = document.createElement('p');
            title.textContent = file.name;
            title.style.color = 'var(--text)';
            title.style.marginTop = '16px';
            content.appendChild(title);
        }

        modal.appendChild(content);
        document.body.appendChild(modal);
    }

    async function openDocPreview(file) {
        const modal = document.createElement('div');
        modal.className = 'media-modal';
        modal.addEventListener('click', (e) => {
            if (e.target === modal) modal.remove();
        });

        const content = document.createElement('div');
        content.className = 'doc-preview-content';

        const closeBtn = document.createElement('button');
        closeBtn.className = 'media-close';
        closeBtn.innerHTML = ICONS.close;
        closeBtn.addEventListener('click', () => modal.remove());
        content.appendChild(closeBtn);

        const nameEl = document.createElement('h3');
        nameEl.textContent = file.name;
        nameEl.style.margin = '0 0 12px';
        nameEl.style.color = 'var(--text)';
        content.appendChild(nameEl);

        const ext = file.name.split('.').pop().toLowerCase();

        if (ext === 'pdf') {
            const iframe = document.createElement('iframe');
            iframe.src = file.downloadUrl;
            iframe.style.cssText = 'width:100%;height:70vh;border:none;border-radius:12px;';
            content.appendChild(iframe);
        } else if (['txt', 'md', 'csv', 'json', 'py', 'js', 'ts', 'html', 'css', 'c', 'cpp', 'java', 'go', 'rs', 'kt', 'sh'].includes(ext)) {
            try {
                const res = await fetch(file.downloadUrl, { credentials: 'include' });
                const text = await res.text();
                const pre = document.createElement('pre');
                pre.textContent = text;
                pre.style.cssText = 'overflow:auto;max-height:70vh;padding:16px;border-radius:12px;background:rgba(0,0,0,0.3);color:var(--text);font-size:0.85rem;direction:ltr;text-align:left;';
                content.appendChild(pre);
            } catch (_e) {
                const err = document.createElement('p');
                err.textContent = 'Cannot preview this file';
                err.style.color = 'var(--muted)';
                content.appendChild(err);
            }
        } else {
            const info = document.createElement('p');
            info.textContent = `Preview not available for .${ext} files. Use download instead.`;
            info.style.color = 'var(--muted)';
            content.appendChild(info);

            const dlBtn = document.createElement('a');
            dlBtn.href = file.downloadUrl;
            dlBtn.className = 'primary-btn';
            dlBtn.textContent = t('download');
            dlBtn.style.cssText = 'display:inline-block;text-decoration:none;margin-top:12px;';
            content.appendChild(dlBtn);
        }

        modal.appendChild(content);
        document.body.appendChild(modal);
    }

    async function createShareLink(file) {
        try {
            const res = await fetch('/share-link', {
                method: 'POST',
                credentials: 'include',
                headers: { 'Content-Type': 'application/json', ...csrfHeaders() },
                body: JSON.stringify({ path: file.relativePath, expiresHours: 24 }),
            });
            if (!res.ok) throw new Error('share failed');
            const data = await res.json();

            const shareUrl = `${window.location.origin}/s/${data.token}`;

            const modal = document.createElement('div');
            modal.className = 'media-modal';
            modal.addEventListener('click', (e) => {
                if (e.target === modal) modal.remove();
            });

            const content = document.createElement('div');
            content.className = 'share-modal-content';

            const title = document.createElement('h3');
            title.textContent = t('shareLinkTitle');
            content.appendChild(title);

            const hint = document.createElement('p');
            hint.className = 'muted';
            hint.textContent = t('shareLinkHint');
            content.appendChild(hint);

            const linkInput = document.createElement('input');
            linkInput.type = 'text';
            linkInput.value = shareUrl;
            linkInput.readOnly = true;
            linkInput.style.marginTop = '12px';
            content.appendChild(linkInput);

            const expiry = document.createElement('p');
            expiry.className = 'muted';
            expiry.style.fontSize = '0.85rem';
            expiry.style.marginTop = '8px';
            expiry.textContent = t('linkExpiry', { hours: data.expiresHours });
            content.appendChild(expiry);

            const copyBtn = document.createElement('button');
            copyBtn.className = 'primary-btn';
            copyBtn.style.marginTop = '16px';
            copyBtn.textContent = t('copy');
            copyBtn.addEventListener('click', async () => {
                try {
                    await navigator.clipboard.writeText(shareUrl);
                    copyBtn.textContent = t('linkCopied');
                    setTimeout(() => modal.remove(), 1000);
                } catch (_error) {
                    linkInput.select();
                }
            });
            content.appendChild(copyBtn);

            modal.appendChild(content);
            document.body.appendChild(modal);
        } catch (_error) {}
    }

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
    let rtcStream = null;            // captured MediaStream (source device)
    let rtcSessionId = null;         // active RTC session id (source)
    let rtcSourcePcs = new Map();    // viewerToken -> RTCPeerConnection (source)
    let rtcViewerPc = null;          // RTCPeerConnection (viewer device)
    let rtcViewerSessionId = null;   // session id being viewed
    let rtcViewerSourceToken = null; // source token of the session being viewed
    let rtcViewerStream = null;      // MediaStream built from received tracks (viewer)

    function sendWsMessage(msg) {
        if (ws && ws.readyState === WebSocket.OPEN) {
            ws.send(JSON.stringify(msg));
        }
    }

    // Add an ICE candidate, supporting both the standard `addCandidate` and the
    // legacy `addIceCandidate` (older/restricted WebRTC builds only expose the
    // legacy name). Swallowed failures are non-fatal.
    function addIceCandidateSafe(pc, candidate) {
        if (typeof pc.addCandidate === 'function') {
            pc.addCandidate(candidate).catch(() => {});
        } else if (typeof pc.addIceCandidate === 'function') {
            pc.addIceCandidate(candidate);
        }
    }

    function showRemotePreview(stream) {
        const video = document.getElementById('remoteVideo');
        const container = document.getElementById('remoteVideoContainer');
        const stopBtn = document.getElementById('remoteStopBtn');
        video.srcObject = stream;
        container.classList.remove('hidden');
        stopBtn.classList.remove('hidden');
        const track = stream.getVideoTracks()[0];
        const settings = track.getSettings();
        document.getElementById('remoteInfo').textContent = `${settings.width || '?'}x${settings.height || '?'} | ${track.label}`;
    }

    function hideRemotePreview() {
        const video = document.getElementById('remoteVideo');
        const container = document.getElementById('remoteVideoContainer');
        const stopBtn = document.getElementById('remoteStopBtn');
        if (video) video.srcObject = null;
        if (container) container.classList.add('hidden');
        if (stopBtn) stopBtn.classList.add('hidden');
    }

    function updateViewerCount() {
        const el = document.getElementById('remoteViewerCount');
        if (el) el.textContent = t('remoteViewerCount', { n: rtcSourcePcs.size });
    }

    function createRtcPeerForViewer(viewerToken) {
        const pc = new RTCPeerConnection({ iceServers: [] });
        rtcSourcePcs.set(viewerToken, pc);

        pc.onicecandidate = (event) => {
            if (event.candidate) {
                sendWsMessage({ type: 'rtc', to: viewerToken, data: { candidate: event.candidate.toJSON() } });
            }
        };
        pc.onconnectionstatechange = () => {
            if (['disconnected', 'failed'].includes(pc.connectionState)) {
                rtcSourcePcs.delete(viewerToken);
                pc.onconnectionstatechange = null;
                pc.close();
                updateViewerCount();
            }
        };

        (async () => {
            try {
                // Attach the captured stream so the viewer actually receives video.
                if (rtcStream) {
                    rtcStream.getTracks().forEach(track => pc.addTrack(track));
                }
                const offer = await pc.createOffer();
                await pc.setLocalDescription(offer);
                sendWsMessage({ type: 'rtc', to: viewerToken, data: { sdp: offer.sdp } });
            } catch (e) {
                rtcSourcePcs.delete(viewerToken);
                pc.close();
                updateViewerCount();
            }
        })();
    }

    function handleRtcViewers(sessionId, viewerTokens) {
        rtcSessionId = sessionId;
        for (const token of viewerTokens) {
            if (!rtcSourcePcs.has(token)) {
                createRtcPeerForViewer(token);
            }
        }
        updateViewerCount();
    }

    // getUserMedia/getDisplayMedia only exist in a secure context (https:// or
    // localhost). When served over plain HTTP to a phone the APIs are absent.
    function isMediaCaptureAvailable() {
        return !!(navigator && navigator.mediaDevices && navigator.mediaDevices.getUserMedia);
    }

    async function startRemoteCamera() {
        if (!isMediaCaptureAvailable()) {
            showNotification(t('remoteSecureContext'));
            return;
        }
        try {
            const constraints = { video: { facingMode: 'environment', width: { ideal: 1280 }, height: { ideal: 720 } }, audio: false };
            const stream = await navigator.mediaDevices.getUserMedia(constraints);
            showRemotePreview(stream);
            rtcStream = stream;
            sendWsMessage({ type: 'rtc_start', mediaType: 'camera' });
        } catch (e) {
            showNotification('Camera access denied: ' + e.message);
        }
    }

    async function startRemoteScreen() {
        if (!isMediaCaptureAvailable()) {
            showNotification(t('remoteSecureContext'));
            return;
        }
        try {
            const stream = await navigator.mediaDevices.getDisplayMedia({ video: true, audio: false });
            showRemotePreview(stream);
            rtcStream = stream;
            stream.getVideoTracks()[0].onended = () => stopRemote();
            sendWsMessage({ type: 'rtc_start', mediaType: 'screen' });
        } catch (e) {
            showNotification('Screen share denied: ' + e.message);
        }
    }

    function stopRemote() {
        if (rtcStream) {
            rtcStream.getTracks().forEach(track => track.stop());
            rtcStream = null;
        }
        for (const pc of rtcSourcePcs.values()) {
            pc.onicecandidate = null;
            pc.onconnectionstatechange = null;
            pc.close();
        }
        rtcSourcePcs.clear();
        if (rtcSessionId) {
            sendWsMessage({ type: 'rtc_stop', sessionId: rtcSessionId });
            rtcSessionId = null;
        }
        if (rtcViewerPc) {
            rtcViewerPc.onicecandidate = null;
            rtcViewerPc.onconnectionstatechange = null;
            rtcViewerPc.ontrack = null;
            rtcViewerPc.close();
            rtcViewerPc = null;
        }
        if (rtcViewerStream) {
            rtcViewerStream.getTracks().forEach(track => track.stop());
            rtcViewerStream = null;
        }
        if (rtcViewerSessionId) {
            sendWsMessage({ type: 'rtc_leave', sessionId: rtcViewerSessionId });
        }
        rtcViewerSessionId = null;
        rtcViewerSourceToken = null;
        hideRemotePreview();
        const joinBox = document.getElementById('remoteJoinBox');
        if (joinBox) joinBox.classList.add('hidden');
        updateViewerCount();
    }

    function showRtcJoinBox(sessionId, mediaType, sourceToken) {
        if (rtcViewerPc) return; // already viewing something
        const box = document.getElementById('remoteJoinBox');
        const text = document.getElementById('remoteJoinText');
        const btn = document.getElementById('remoteJoinBtn');
        if (!box) return;
        text.textContent = mediaType === 'screen' ? t('remoteJoinScreenHint') : t('remoteJoinCameraHint');
        btn.textContent = t('remoteJoin');
        box.classList.remove('hidden');
        btn.onclick = () => joinRtcSession(sessionId, sourceToken);
    }

    function hideRtcJoinBox() {
        const box = document.getElementById('remoteJoinBox');
        if (box) box.classList.add('hidden');
    }

    async function joinRtcSession(sessionId, sourceToken) {
        hideRtcJoinBox();
        sendWsMessage({ type: 'rtc_join', sessionId });
        rtcViewerSessionId = sessionId;
        rtcViewerSourceToken = sourceToken;
        const pc = new RTCPeerConnection({ iceServers: [] });
        rtcViewerPc = pc;
        pc.onicecandidate = (event) => {
            if (event.candidate) {
                sendWsMessage({ type: 'rtc', to: sourceToken, data: { candidate: event.candidate.toJSON() } });
            }
        };
        pc.onconnectionstatechange = () => {
            if (pc.connectionState === 'failed' && rtcViewerPc === pc) {
                showNotification(t('remoteStreamLost'));
                stopRemote();
            }
        };
        // Collect incoming tracks into a single MediaStream. Using `ontrack`
        // (the modern API) works when the source sends tracks via addTrack; the
        // legacy getRemoteStreams() returns empty in that case.
        pc.ontrack = (event) => {
            if (!event.track) return;
            if (!rtcViewerStream) rtcViewerStream = new MediaStream();
            rtcViewerStream.addTrack(event.track);
            const video = document.getElementById('remoteVideo');
            if (video) video.srcObject = rtcViewerStream;
            const videoTrack = rtcViewerStream.getVideoTracks()[0];
            if (videoTrack) {
                const settings = videoTrack.getSettings();
                document.getElementById('remoteInfo').textContent =
                    `${settings.width || '?'}x${settings.height || '?'} | ${videoTrack.label}`;
            }
        };
        const container = document.getElementById('remoteVideoContainer');
        const stopBtn = document.getElementById('remoteStopBtn');
        container.classList.remove('hidden');
        stopBtn.classList.remove('hidden');
        document.getElementById('remoteInfo').textContent = t('remoteConnecting');
        // The source will send an offer via the 'rtc' signaling message.
    }

    async function runSpeedTest() {
        showNotification(t('speedTestRun') + '...');
        try {
            const testData = 'x'.repeat(10 * 1024 * 1024);
            const start = performance.now();
            const res = await fetch('/api/speed-test', {
                method: 'POST',
                credentials: 'include',
                headers: { 'Content-Type': 'application/json', ...csrfHeaders() },
                body: JSON.stringify({ sizeMb: 10 }),
            });
            const result = await res.json();
            showNotification(t('speedTestResult', { speed: `${result.speedMbps} Mbps` }));
        } catch (e) {
            showNotification('Speed test failed');
        }
    }

    const remoteCameraBtn = document.getElementById('remoteCameraBtn');
    const remoteScreenBtn = document.getElementById('remoteScreenBtn');
    const remoteFlashBtn = document.getElementById('remoteFlashBtn');
    const remoteStopBtn = document.getElementById('remoteStopBtn');

    if (remoteCameraBtn) remoteCameraBtn.addEventListener('click', startRemoteCamera);
    if (remoteScreenBtn) remoteScreenBtn.addEventListener('click', startRemoteScreen);
    if (remoteFlashBtn) remoteFlashBtn.addEventListener('click', () => {
        showNotification(t('remoteFlashUnsupported'));
    });
    if (remoteStopBtn) remoteStopBtn.addEventListener('click', stopRemote);

    const speedTestBtn = document.getElementById('speedTestBtn');
    const speedTestResult = document.getElementById('speedTestResult');
    const chatInput = document.getElementById('chatInput');
    const chatSendBtn = document.getElementById('chatSendBtn');
    const chatMessages = document.getElementById('chatMessages');

    if (speedTestBtn) {
        speedTestBtn.addEventListener('click', async () => {
            speedTestBtn.disabled = true;
            speedTestBtn.textContent = t('remoteConnecting');
            try {
                const start = performance.now();
                const res = await fetch('/api/speed-download?sizeMb=10', { credentials: 'include' });
                const blob = await res.blob();
                const elapsed = (performance.now() - start) / 1000;
                const speedMbps = ((blob.size * 8) / (elapsed * 1000000)).toFixed(2);
                speedTestResult.textContent = t('speedTestResult', { speed: `${speedMbps} Mbps (${(blob.size/1024/1024).toFixed(0)}MB in ${elapsed.toFixed(2)}s)` });
            } catch (e) {
                speedTestResult.textContent = 'Test failed';
            }
            speedTestBtn.disabled = false;
            speedTestBtn.textContent = t('speedTestRun');
        });
    }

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

    const UPLOAD_CHUNK_SIZE = 8 * 1024 * 1024; // 8MB per chunk
    const UPLOAD_RETRIES = 5; // max attempts per chunk (with backoff)
    const UPLOAD_CHUNK_CONCURRENCY = 4; // parallel chunks per file

    // Initialize the upload session on the server side and return a session
    // state object describing the file and its chunks.
    async function initUploadSession(file, relativePath) {
        const initRes = await fetch('/upload/init', {
            method: 'POST',
            credentials: 'include',
            headers: { 'Content-Type': 'application/json', ...csrfHeaders() },
            body: JSON.stringify({
                relativePath: relativePath || file.webkitRelativePath || file.name,
                name: file.name,
                size: file.size,
                chunkSize: UPLOAD_CHUNK_SIZE,
            }),
        });
        if (!initRes.ok) throw new Error('failed to init upload');
        const init = await initRes.json();
        const sessionId = init.sessionId;
        const chunkSize = init.chunkSize || UPLOAD_CHUNK_SIZE;
        const totalSize = file.size;
        const totalChunks = Math.ceil(totalSize / chunkSize);
        const session = {
            sessionId,
            chunkSize,
            totalSize,
            totalChunks,
            // Chunks uploaded successfully. A failed chunk is retried in place and
            // a resume continues from here instead of restarting from the beginning.
            doneChunks: new Set(),
            // Cache of chunk bytes so parallel/retried sends reuse the same data.
            chunkCache: {},
            bytesUploaded: 0,
            lastTime: performance.now(),
        };
        session.getChunkData = async (index) => {
            if (session.chunkCache[index]) return session.chunkCache[index];
            const start = index * chunkSize;
            const end = Math.min(start + chunkSize, totalSize);
            const chunk = file.slice(start, end);
            const data = await chunk.arrayBuffer();
            session.chunkCache[index] = data;
            return data;
        };
        return session;
    }

    // Upload a single chunk, retrying with exponential backoff on failure.
    // Returns true on success, false if it exhausts all retries.
    async function sendChunk(session, index, progressNode, speedNode) {
        const chunkData = await session.getChunkData(index);
        const chunkByteSize = chunkData.byteLength;
        for (let attempt = 0; attempt < UPLOAD_RETRIES; attempt++) {
            try {
                const res = await fetch(
                    `/upload/chunk?sessionId=${session.sessionId}&chunkIndex=${index}&chunkSize=${chunkByteSize}`,
                    {
                        method: 'POST',
                        credentials: 'include',
                        headers: { 'X-CSRF-Token': csrfToken, 'Content-Type': 'application/octet-stream' },
                        body: new Blob([chunkData]),
                    },
                );
                if (res.ok) {
                    const data = await res.json();
                    const prevUploaded = session.bytesUploaded;
                    session.bytesUploaded = data.received || session.bytesUploaded + chunkByteSize;
                    const now = performance.now();
                    const deltaLoaded = session.bytesUploaded - prevUploaded;
                    const deltaSeconds = Math.max((now - session.lastTime) / 1000, 0.001);
                    session.lastTime = now;
                    progressNode.value = (session.bytesUploaded / session.totalSize) * 100;
                    if (deltaLoaded > 0 && deltaSeconds > 0) {
                        speedNode.textContent = `${formatBytes(deltaLoaded / deltaSeconds)}/s`;
                    }
                    session.doneChunks.add(index);
                    return true;
                }
                // Non-ok response: fall through to retry.
            } catch (_e) {
                // Network error: fall through to retry.
            }
            if (attempt < UPLOAD_RETRIES - 1) {
                // Exponential backoff: 0.5s, 1s, 2s, 4s (capped at 8s).
                await new Promise((resolve) => setTimeout(resolve, Math.min(500 * 2 ** attempt, 8000)));
            }
        }
        return false;
    }

    // Send all chunks that have not been uploaded yet (in parallel, bounded
    // concurrency). Returns true if every chunk succeeded, false otherwise.
    async function sendRemainingChunks(session, progressNode, speedNode) {
        const pending = [];
        for (let i = 0; i < session.totalChunks; i++) {
            if (!session.doneChunks.has(i)) pending.push(i);
        }
        let nextIndex = 0;
        let failedChunk = null;
        async function worker() {
            while (nextIndex < pending.length) {
                const index = pending[nextIndex];
                nextIndex += 1;
                if (!(await sendChunk(session, index, progressNode, speedNode))) {
                    failedChunk = index;
                    return;
                }
            }
        }
        const workers = Array.from({ length: Math.min(UPLOAD_CHUNK_CONCURRENCY, pending.length) }, () => worker());
        await Promise.all(workers);
        if (failedChunk !== null) {
            session.failedChunk = failedChunk;
            return false;
        }
        return true;
    }

    // Finalize the upload on the server side.
    async function completeUpload(session, speedNode) {
        const completeRes = await fetch('/upload/complete', {
            method: 'POST',
            credentials: 'include',
            headers: { 'Content-Type': 'application/json', ...csrfHeaders() },
            body: JSON.stringify({ sessionId: session.sessionId }),
        });
        if (!completeRes.ok) throw new Error('failed to complete upload');
        const complete = await completeRes.json();
        speedNode.textContent = t('uploadComplete');
        return complete;
    }

    // Check whether an existing session is still alive on the server (i.e. we can
    // resume from the last successful chunk) or whether it has expired.
    async function sessionIsActive(sessionId) {
        try {
            const res = await fetch('/upload/status', {
                method: 'POST',
                credentials: 'include',
                headers: { 'Content-Type': 'application/json', ...csrfHeaders() },
                body: JSON.stringify({ sessionId }),
            });
            return res.ok;
        } catch (_e) {
            return false;
        }
    }

    async function checkDuplicate(file) {
        try {
            const res = await fetch('/check-duplicate', {
                method: 'POST',
                credentials: 'include',
                headers: { 'Content-Type': 'application/json', ...csrfHeaders() },
                body: JSON.stringify({ name: file.name, size: file.size }),
            });
            if (!res.ok) return null;
            const data = await res.json();
            return data.duplicate ? data.existingFile : null;
        } catch (_error) {
            return null;
        }
    }

    async function processUpload(file) {
        const relativePath = file.relativePath || file.webkitRelativePath || file.name;
        const row = document.createElement('div');
        row.className = 'upload-row';
        const meta = document.createElement('div');
        meta.className = 'file-meta';
        const nameStrong = document.createElement('strong');
        nameStrong.textContent = relativePath;
        const sizeSpan = document.createElement('span');
        sizeSpan.textContent = formatBytes(file.size);
        meta.append(nameStrong, sizeSpan);
        const progress = document.createElement('progress');
        progress.max = 100;
        progress.value = 0;
        const speed = document.createElement('span');
        speed.className = 'muted';
        speed.textContent = t('waiting');
        const retryBtn = document.createElement('button');
        retryBtn.type = 'button';
        retryBtn.className = 'retry-btn hidden';
        retryBtn.textContent = t('retryUpload');
        row.append(meta, progress, speed, retryBtn);
        uploadList.prepend(row);

        activeUploads += 1;
        updateUploadSummary();
        try {
            let uploadFile = file;
            if (file.size > 10 * 1024 * 1024 && file.type && file.type.startsWith('image/')) {
                speed.textContent = t('compressing');
                try {
                    uploadFile = await compressImage(file);
                    speed.textContent = t('waiting');
                } catch (_e) {}
            }

            const session = await initUploadSession(uploadFile, relativePath);
            if (await sendRemainingChunks(session, progress, speed)) {
                await completeUpload(session, speed);
                addLogEntry('upload', file.name, file.size);
                row.classList.add('done');
                return;
            }

            // Failed: keep the server-side session alive so the user can resume
            // from the last successful chunk via the retry button (instead of
            // restarting the whole file from the beginning).
            speed.textContent = t('uploadFailed');
            row.classList.add('error');
            retryBtn.classList.remove('hidden');
            retryBtn.onclick = async () => {
                retryBtn.classList.add('hidden');
                speed.textContent = t('waiting');
                row.classList.remove('error');
                activeUploads += 1;
                updateUploadSummary();
                try {
                    if (await sessionIsActive(session.sessionId)) {
                        // Resume: only send the chunks that have not been uploaded yet.
                        if (await sendRemainingChunks(session, progress, speed)) {
                            await completeUpload(session, speed);
                            addLogEntry('upload', file.name, file.size);
                            row.classList.add('done');
                        } else {
                            speed.textContent = t('uploadFailed');
                            row.classList.add('error');
                            retryBtn.classList.remove('hidden');
                        }
                    } else {
                        // Session expired on the server: start a fresh session and upload from the beginning.
                        const fresh = await initUploadSession(uploadFile, relativePath);
                        if (await sendRemainingChunks(fresh, progress, speed)) {
                            await completeUpload(fresh, speed);
                            addLogEntry('upload', file.name, file.size);
                            row.classList.add('done');
                        } else {
                            speed.textContent = t('uploadFailed');
                            row.classList.add('error');
                            retryBtn.classList.remove('hidden');
                        }
                    }
                } catch (_e) {
                    speed.textContent = t('uploadFailed');
                    row.classList.add('error');
                    retryBtn.classList.remove('hidden');
                } finally {
                    activeUploads -= 1;
                    updateUploadSummary();
                }
            };
        } catch (error) {
            speed.textContent = t('uploadFailed');
            row.classList.add('error');
            throw error;
        } finally {
            activeUploads -= 1;
            updateUploadSummary();
        }
    }

    function compressImage(file) {
        return new Promise((resolve) => {
            const img = new Image();
            const url = URL.createObjectURL(file);
            img.onload = () => {
                const canvas = document.createElement('canvas');
                const maxDim = 2048;
                let w = img.width;
                let h = img.height;
                if (w > maxDim || h > maxDim) {
                    if (w > h) { h = Math.round(h * maxDim / w); w = maxDim; }
                    else { w = Math.round(w * maxDim / h); h = maxDim; }
                }
                canvas.width = w;
                canvas.height = h;
                const ctx = canvas.getContext('2d');
                ctx.drawImage(img, 0, 0, w, h);
                canvas.toBlob((blob) => {
                    URL.revokeObjectURL(url);
                    if (blob && blob.size < file.size) {
                        resolve(new File([blob], file.name, { type: 'image/jpeg' }));
                    } else {
                        resolve(file);
                    }
                }, 'image/jpeg', 0.85);
            };
            img.onerror = () => { URL.revokeObjectURL(url); resolve(file); };
            img.src = url;
        });
    }

    async function uploadFiles(fileList) {
        const files = Array.from(fileList || []);
        if (!files.length) return;
        const queue = [];
        for (const file of files) {
            const existing = await checkDuplicate(file);
            if (existing) {
                if (!confirm(t('duplicateFound') + '\n' + existing.name)) continue;
            }
            queue.push(file);
        }
        if (!queue.length) return;
        const workers = Array.from({ length: Math.min(MAX_PARALLEL_UPLOADS, queue.length) }, async () => {
            while (queue.length) {
                const next = queue.shift();
                try {
                    await processUpload(next);
                } catch (_error) {}
            }
        });
        await Promise.all(workers);
        await loadFiles();
    }

    function readEntry(entry, basePath = '') {
        return new Promise((resolve) => {
            if (entry.isFile) {
                entry.file((file) => {
                    file.relativePath = `${basePath}${file.name}`;
                    resolve([file]);
                });
                return;
            }
            if (entry.isDirectory) {
                const reader = entry.createReader();
                const all = [];
                const readBatch = () => {
                    reader.readEntries(async (entries) => {
                        if (!entries.length) {
                            resolve(all);
                            return;
                        }
                        for (const child of entries) {
                            const nested = await readEntry(child, `${basePath}${entry.name}/`);
                            all.push(...nested);
                        }
                        readBatch();
                    });
                };
                readBatch();
                return;
            }
            resolve([]);
        });
    }

    async function extractDroppedFiles(dataTransfer) {
        if (!dataTransfer.items || !dataTransfer.items.length) return Array.from(dataTransfer.files || []);
        const files = [];
        for (const item of Array.from(dataTransfer.items)) {
            const entry = item.webkitGetAsEntry ? item.webkitGetAsEntry() : null;
            if (entry) {
                const extracted = await readEntry(entry);
                files.push(...extracted);
            } else {
                const file = item.getAsFile ? item.getAsFile() : null;
                if (file) files.push(file);
            }
        }
        return files;
    }

    function startPolling() {
        if (refreshTimer) clearInterval(refreshTimer);
        if (peerTimer) clearInterval(peerTimer);
        refreshTimer = setInterval(loadFiles, settingsState.refreshInterval || 5000);
        peerTimer = setInterval(async () => {
            await fetchPeers();
            await fetchClients();
        }, 4000);
    }

    function connectWebSocket() {
        if (ws && (ws.readyState === WebSocket.OPEN || ws.readyState === WebSocket.CONNECTING)) {
            return;
        }
        if (!csrfToken) {
            if (window._bootWs) window._bootWs('SKIP: no csrfToken');
            return;
        }
        if (wsReconnectAttempts >= WS_MAX_RECONNECT) {
            if (window._bootWs) window._bootWs('STOP: max reconnects reached');
            return;
        }
        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        if (window._bootWs) window._bootWs('connecting ' + protocol + '//' + window.location.host + '/ws ...');
        ws = new WebSocket(`${protocol}//${window.location.host}/ws`);

        ws.onopen = () => {
            wsReconnectAttempts = 0;
            if (window._bootWs) window._bootWs('OPEN');
            if (wsReconnectTimer) {
                clearTimeout(wsReconnectTimer);
                wsReconnectTimer = null;
            }
            startWebSocketPing();
        };

        ws.onmessage = (event) => {
            try {
                const data = JSON.parse(event.data);
                handleWebSocketMessage(data);
            } catch (_error) {}
        };

        ws.onclose = () => {
            stopWebSocketPing();
            wsReconnectAttempts++;
            if (window._bootWs) window._bootWs('CLOSED (attempt ' + wsReconnectAttempts + ')');
            wsReconnectTimer = setTimeout(connectWebSocket, Math.min(3000 * wsReconnectAttempts, 30000));
        };

        ws.onerror = () => {
            if (window._bootWs) window._bootWs('ERROR');
            ws.close();
        };
    }

    let wsPingInterval = null;

    function startWebSocketPing() {
        stopWebSocketPing();
        wsPingInterval = setInterval(() => {
            if (ws && ws.readyState === WebSocket.OPEN) {
                ws.send(JSON.stringify({ type: 'ping' }));
            }
        }, 30000);
    }

    function stopWebSocketPing() {
        if (wsPingInterval) {
            clearInterval(wsPingInterval);
            wsPingInterval = null;
        }
    }

    function applyTheme(theme) {
        const themeClasses = ['theme-dark', 'theme-dark-polished', 'theme-space', 'theme-iran', 'theme-light'];
        themeClasses.forEach(cls => document.body.classList.remove(cls));
        if (theme !== 'dark') {
            document.body.classList.add(`theme-${theme}`);
        }
        document.querySelectorAll('.theme-option').forEach(opt => {
            opt.classList.toggle('active', opt.dataset.theme === theme);
        });
        currentTheme = theme;
        localStorage.setItem('negan-theme', theme);
    }

    function applyCustomBackground() {
        const overlay = document.getElementById('customBgOverlay');
        if (!overlay) return;
        if (customBg) {
            overlay.style.backgroundImage = `url(${customBg})`;
            overlay.classList.add('has-bg');
        } else {
            overlay.style.backgroundImage = '';
            overlay.classList.remove('has-bg');
        }
    }

    function showNotification(message) {
        if (!('Notification' in window)) return;
        if (Notification.permission === 'granted') {
            new Notification('Transfer', { body: message, icon: '/favicon.ico' });
        } else if (Notification.permission !== 'denied') {
            Notification.requestPermission().then(perm => {
                if (perm === 'granted') {
                    new Notification('Transfer', { body: message, icon: '/favicon.ico' });
                }
            });
        }
        const toast = document.createElement('div');
        toast.className = 'toast-notification';
        toast.textContent = message;
        document.body.appendChild(toast);
        requestAnimationFrame(() => toast.classList.add('show'));
        setTimeout(() => {
            toast.classList.remove('show');
            setTimeout(() => toast.remove(), 300);
        }, 3000);
    }

    function addLogEntry(action, name, size) {
        const entry = {
            action,
            name: name || '',
            size: size || 0,
            time: new Date().toISOString(),
        };
        transferLog.unshift(entry);
        if (transferLog.length > 100) transferLog = transferLog.slice(0, 100);
        localStorage.setItem('negan-transfer-log', JSON.stringify(transferLog));
    }

    function initThemeSelector() {
        document.querySelectorAll('.theme-option').forEach(opt => {
            opt.addEventListener('click', () => {
                applyTheme(opt.dataset.theme);
            });
        });
        const autoBtn = document.querySelector('.theme-option[data-theme="auto"]');
        if (!autoBtn) {
            const autoOption = document.createElement('div');
            autoOption.className = 'theme-option';
            autoOption.dataset.theme = 'auto';
            autoOption.innerHTML = '<div class="theme-swatch swatch-auto"></div><span class="theme-name" data-i18n="themeAuto">خودکار</span>';
            autoOption.addEventListener('click', () => {
                localStorage.removeItem('negan-theme');
                applySystemTheme();
            });
            document.getElementById('themeSelector').prepend(autoOption);
        }
        if (!localStorage.getItem('negan-theme')) {
            applySystemTheme();
        }
    }

    function applySystemTheme() {
        if (window.matchMedia && window.matchMedia('(prefers-color-scheme: light)').matches) {
            applyTheme('light');
        } else {
            applyTheme('dark');
        }
    }

    if (window.matchMedia) {
        const darkModeQuery = window.matchMedia('(prefers-color-scheme: dark)');
        const handleSystemThemeChange = () => {
            if (!localStorage.getItem('negan-theme')) {
                applySystemTheme();
            }
        };
        if (darkModeQuery.addEventListener) {
            darkModeQuery.addEventListener('change', handleSystemThemeChange);
        } else if (darkModeQuery.addListener) {
            darkModeQuery.addListener(handleSystemThemeChange);
        }
    }

    function initBackgroundCustomizer() {
        const zone = document.getElementById('bgUploadZone');
        const fileInput = document.getElementById('bgFileInput');
        const preview = document.getElementById('bgPreview');
        const applyBtn = document.getElementById('bgApplyBtn');
        const clearBtn = document.getElementById('bgClearBtn');

        if (!zone || !fileInput) return;

        zone.addEventListener('click', () => fileInput.click());

        zone.addEventListener('dragover', (e) => {
            e.preventDefault();
            zone.style.borderColor = 'var(--accent)';
        });

        zone.addEventListener('dragleave', () => {
            zone.style.borderColor = '';
        });

        zone.addEventListener('drop', (e) => {
            e.preventDefault();
            zone.style.borderColor = '';
            const file = e.dataTransfer.files[0];
            if (file && file.type.startsWith('image/')) {
                handleBgFile(file);
            }
        });

        fileInput.addEventListener('change', (e) => {
            const file = e.target.files[0];
            if (file) handleBgFile(file);
        });

        function handleBgFile(file) {
            const reader = new FileReader();
            reader.onload = (e) => {
                customBg = e.target.result;
                if (preview) {
                    preview.style.backgroundImage = `url(${customBg})`;
                    preview.style.display = 'block';
                }
            };
            reader.readAsDataURL(file);
        }

        if (applyBtn) {
            applyBtn.addEventListener('click', () => {
                localStorage.setItem('negan-custom-bg', customBg);
                applyCustomBackground();
                settingsStatus.textContent = t('bgApplied');
            });
        }

        if (clearBtn) {
            clearBtn.addEventListener('click', () => {
                customBg = '';
                localStorage.removeItem('negan-custom-bg');
                if (preview) {
                    preview.style.display = 'none';
                    preview.style.backgroundImage = '';
                }
                applyCustomBackground();
                settingsStatus.textContent = t('bgCleared');
            });
        }

        if (customBg && preview) {
            preview.style.backgroundImage = `url(${customBg})`;
            preview.style.display = 'block';
        }
    }

    function handleWebSocketMessage(data) {
        switch (data.type) {
            case 'file_uploaded':
                showNotification(t('fileNotification', { name: data.file && data.file.name ? data.file.name : 'file' }));
                addLogEntry('upload', data.file && data.file.name, data.file && data.file.size);
                loadFiles();
                break;
            case 'file_deleted':
                addLogEntry('delete', data.path);
                loadFiles();
                break;
            case 'history_cleared':
                allFiles = {};
                renderFiles(currentCategory);
                updateCounts();
                break;
            case 'chat_message':
                if (chatMessages) loadChatMessages();
                break;
            case 'chat_cleared':
                if (chatMessages) chatMessages.innerHTML = '';
                break;
            case 'peers_update':
                peersCache = data.peers || [];
                renderPeers();
                break;
            case 'clients_update':
                clientsCache = data.clients || [];
                renderClients();
                break;
            case 'rtc_session_started':
                rtcSessionId = data.sessionId;
                showNotification(t('remoteStreamingStarted'));
                break;
            case 'rtc_start':
                showRtcJoinBox(data.sessionId, data.mediaType, data.sourceToken);
                break;
            case 'rtc_viewers':
                handleRtcViewers(data.sessionId, data.viewers || []);
                break;
            case 'rtc':
                handleRtcSignal(data.from, data.data);
                break;
            case 'pong':
                break;
        }
    }

    function handleRtcSignal(from, data) {
        // As source: answer / ICE candidate from a viewer
        if (rtcSourcePcs.has(from)) {
            const pc = rtcSourcePcs.get(from);
            if (data && data.candidate) {
                addIceCandidateSafe(pc, data.candidate);
            } else if (data && data.sdp) {
                pc.setRemoteDescription(data.sdp).catch(e => showNotification('RTC error: ' + e.message));
            }
            return;
        }
        // As viewer: offer / ICE candidate from the source
        if (rtcViewerPc && from === rtcViewerSourceToken) {
            if (data && data.candidate) {
                addIceCandidateSafe(rtcViewerPc, data.candidate);
            } else if (data && data.sdp) {
                rtcViewerPc.setRemoteDescription(data.sdp)
                    .then(async () => {
                        const answer = await rtcViewerPc.createAnswer();
                        await rtcViewerPc.setLocalDescription(answer);
                        sendWsMessage({ type: 'rtc', to: rtcViewerSourceToken, data: { sdp: answer.sdp } });
                        // Incoming tracks are attached to the <video> via the
                        // pc.ontrack handler set up in joinRtcSession().
                    })
                    .catch(e => showNotification('RTC error: ' + e.message));
            }
        }
    }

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

    langToggleBtn.addEventListener('click', () => {
        currentLanguage = currentLanguage === 'fa' ? 'en' : 'fa';
        localStorage.setItem('negan-language', currentLanguage);
        applyTranslations();
    });

    drop.addEventListener('dragover', (event) => {
        event.preventDefault();
        drop.classList.add('drag');
    });
    drop.addEventListener('dragleave', () => drop.classList.remove('drag'));
    drop.addEventListener('drop', async (event) => {
        event.preventDefault();
        drop.classList.remove('drag');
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
    applyTheme(currentTheme);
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
});
