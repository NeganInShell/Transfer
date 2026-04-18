window.addEventListener('DOMContentLoaded', () => {
    const translations = window.NEGAN_TRANSLATIONS || {};
    const CATEGORY_ORDER = ['images', 'videos', 'music', 'documents', 'archives', 'code', 'others'];
    const NAV_ITEMS = ['transfer', 'files', 'devices', 'settings'];
    const MAX_PARALLEL_UPLOADS = 3;

    const welcomeScreen = document.getElementById('welcomeScreen');
    const dashboard = document.getElementById('dashboard');
    const deviceForm = document.getElementById('deviceForm');
    const deviceNameField = document.getElementById('deviceNameField');
    const langToggleBtn = document.getElementById('langToggleBtn');
    const serverUrl = document.getElementById('serverUrl');
    const copyUrlBtn = document.getElementById('copyUrlBtn');
    const serverNameHeading = document.getElementById('serverNameHeading');
    const connectedDeviceText = document.getElementById('connectedDeviceText');
    const desktopNav = document.getElementById('desktopNav');
    const mobileNav = document.getElementById('mobileNav');
    const mobileSidebar = document.getElementById('mobileSidebar');
    const sidebarBackdrop = document.getElementById('sidebarBackdrop');
    const openSidebarBtn = document.getElementById('openSidebarBtn');
    const closeSidebarBtn = document.getElementById('closeSidebarBtn');
    const sidebarDeviceName = document.getElementById('sidebarDeviceName');
    const drop = document.getElementById('drop');
    const input = document.getElementById('fileInput');
    const folderInput = document.getElementById('folderInput');
    const uploadList = document.getElementById('uploadList');
    const uploadSummary = document.getElementById('uploadSummary');
    const fileCategories = document.getElementById('fileCategories');
    const receivedList = document.getElementById('receivedList');
    const fileCount = document.getElementById('fileCount');
    const refreshBtn = document.getElementById('refreshBtn');
    const downloadZipBtn = document.getElementById('downloadZipBtn');
    const clientList = document.getElementById('clientList');
    const peerList = document.getElementById('peerList');
    const settingsForm = document.getElementById('settingsForm');
    const serverNameInput = document.getElementById('serverNameInput');
    const defaultLanguageSelect = document.getElementById('defaultLanguageSelect');
    const refreshIntervalInput = document.getElementById('refreshIntervalInput');
    const preferredPortInput = document.getElementById('preferredPortInput');
    const settingsStatus = document.getElementById('settingsStatus');
    const disconnectBtn = document.getElementById('disconnectBtn');
    const qrMount = document.getElementById('qrMount');

    let currentLanguage = localStorage.getItem('negan-language') || 'fa';
    let currentCategory = 'images';
    let currentView = 'transfer';
    let allFiles = {};
    let selectedItems = new Set();
    let activeUploads = 0;
    let peersCache = [];
    let clientsCache = [];
    let currentDeviceName = localStorage.getItem('negan-device-name') || '';
    let settingsState = { serverName: 'Negan Transfer', defaultLanguage: currentLanguage, refreshInterval: 5000, preferredPort: 8000 };
    let refreshTimer = null;
    let peerTimer = null;

    function t(key, vars = {}) {
        const dictionary = translations[currentLanguage] || translations.fa || {};
        let value = dictionary[key] || translations.fa?.[key] || key;
        for (const [name, item] of Object.entries(vars)) {
            value = value.replace(`{${name}}`, item);
        }
        return value;
    }

    function applyTranslations() {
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

    function renderNav() {
        const render = (container, mobile = false) => {
            container.innerHTML = '';
            NAV_ITEMS.forEach((item) => {
                const btn = document.createElement('button');
                btn.type = 'button';
                btn.className = `nav-btn${currentView === item ? ' active' : ''}`;
                btn.textContent = t(`nav_${item}`);
                btn.addEventListener('click', () => {
                    if (mobile) closeSidebar();
                    switchView(item);
                });
                container.appendChild(btn);
            });
        };
        render(desktopNav, false);
        render(mobileNav, true);
    }

    function switchView(view) {
        currentView = view;
        document.querySelectorAll('.view-section').forEach((section) => {
            section.classList.toggle('hidden', section.id !== `section-${view}`);
            section.classList.toggle('active', section.id === `section-${view}`);
        });
        closeSidebar();
        renderNav();
    }

    function openSidebar() {
        mobileSidebar.classList.add('open');
        sidebarBackdrop.classList.remove('hidden');
        requestAnimationFrame(() => sidebarBackdrop.classList.add('visible'));
    }

    function closeSidebar() {
        mobileSidebar.classList.remove('open');
        sidebarBackdrop.classList.remove('visible');
        setTimeout(() => {
            if (!mobileSidebar.classList.contains('open')) {
                sidebarBackdrop.classList.add('hidden');
            }
        }, 220);
    }

    function updateUploadSummary() {
        uploadSummary.textContent = activeUploads > 0 ? t('runningUploads', { count: activeUploads }) : t('uploadReady');
    }

    function updateCounts() {
        const totalFiles = Object.values(allFiles).reduce((sum, items) => sum + items.length, 0);
        fileCount.textContent = t('fileCount', { count: totalFiles });
    }

    function fillSettings() {
        serverNameInput.value = settingsState.serverName || 'Negan Transfer';
        defaultLanguageSelect.value = settingsState.defaultLanguage || currentLanguage;
        refreshIntervalInput.value = settingsState.refreshInterval || 5000;
        preferredPortInput.value = settingsState.preferredPort || 8000;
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
        serverNameHeading.textContent = settingsState.serverName || info.appName || 'Negan Transfer';
        connectedDeviceText.textContent = currentDeviceName || '';
        sidebarDeviceName.textContent = currentDeviceName || '';
        fillSettings();
    }

    async function fetchQr() {
        const res = await fetch('/api/qr', { credentials: 'include' });
        qrMount.innerHTML = await res.text();
    }

    async function registerDevice(name) {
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
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload),
        });
        if (!res.ok) throw new Error('register failed');
        connectedDeviceText.textContent = currentDeviceName;
        sidebarDeviceName.textContent = currentDeviceName;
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
        const list = allFiles[category] || [];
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
            const meta = document.createElement('div');
            meta.className = 'file-meta';
            meta.innerHTML = `<strong>${file.relativePath}</strong><span>${formatBytes(file.size)} - ${formatDate(file.modified)}</span>`;
            const link = document.createElement('a');
            link.className = 'download-link';
            link.href = file.downloadUrl;
            link.textContent = t('download');
            row.append(checkbox, meta, link);
            receivedList.appendChild(row);
        });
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
            row.innerHTML = `<strong>${peer.name}</strong><span>${peer.ip}</span>`;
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
            row.innerHTML = `<strong>${client.deviceName || 'Device'}</strong><span>${client.platform || ''}</span>`;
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

    function uploadFileXHR(file, relativePath, progressNode, speedNode) {
        return new Promise((resolve, reject) => {
            const xhr = new XMLHttpRequest();
            xhr.withCredentials = true;
            let lastLoaded = 0;
            let lastTime = performance.now();
            xhr.upload.onprogress = (event) => {
                if (!event.lengthComputable) return;
                const now = performance.now();
                const deltaLoaded = event.loaded - lastLoaded;
                const deltaSeconds = Math.max((now - lastTime) / 1000, 0.001);
                lastLoaded = event.loaded;
                lastTime = now;
                progressNode.value = (event.loaded / event.total) * 100;
                speedNode.textContent = `${formatBytes(deltaLoaded / deltaSeconds)}/s`;
            };
            xhr.onload = () => {
                if (xhr.status >= 200 && xhr.status < 300) {
                    speedNode.textContent = t('uploadComplete');
                    resolve();
                    return;
                }
                reject(new Error(xhr.responseText || 'upload failed'));
            };
            xhr.onerror = () => reject(new Error('network error'));
            xhr.open('POST', '/upload');
            const form = new FormData();
            form.append('relativePath', relativePath || file.webkitRelativePath || file.name);
            form.append('file', file, file.name);
            xhr.send(form);
        });
    }

    async function processUpload(file) {
        const relativePath = file.relativePath || file.webkitRelativePath || file.name;
        const row = document.createElement('div');
        row.className = 'upload-row';
        const meta = document.createElement('div');
        meta.className = 'file-meta';
        meta.innerHTML = `<strong>${relativePath}</strong><span>${formatBytes(file.size)}</span>`;
        const progress = document.createElement('progress');
        progress.max = 100;
        progress.value = 0;
        const speed = document.createElement('span');
        speed.className = 'muted';
        speed.textContent = t('waiting');
        row.append(meta, progress, speed);
        uploadList.prepend(row);

        activeUploads += 1;
        updateUploadSummary();
        try {
            await uploadFileXHR(file, relativePath, progress, speed);
        } catch (error) {
            speed.textContent = t('uploadFailed');
            row.classList.add('error');
            throw error;
        } finally {
            activeUploads -= 1;
            updateUploadSummary();
        }
    }

    async function uploadFiles(fileList) {
        const files = Array.from(fileList || []);
        if (!files.length) return;
        const queue = [...files];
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
        if (!dataTransfer.items?.length) return Array.from(dataTransfer.files || []);
        const files = [];
        for (const item of Array.from(dataTransfer.items)) {
            const entry = item.webkitGetAsEntry ? item.webkitGetAsEntry() : null;
            if (entry) {
                const extracted = await readEntry(entry);
                files.push(...extracted);
            } else {
                const file = item.getAsFile?.();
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

    async function enterDashboard() {
        welcomeScreen.classList.add('hidden');
        dashboard.classList.remove('hidden');
        await fetchInfo();
        await fetchQr();
        await Promise.all([loadFiles(), fetchPeers(), fetchClients()]);
        startPolling();
        switchView('transfer');
    }

    deviceForm.addEventListener('submit', async (event) => {
        event.preventDefault();
        const name = deviceNameField.value.trim();
        if (!name) return;
        await registerDevice(name);
        await enterDashboard();
    });

    langToggleBtn.addEventListener('click', () => {
        currentLanguage = currentLanguage === 'fa' ? 'en' : 'fa';
        localStorage.setItem('negan-language', currentLanguage);
        applyTranslations();
    });

    openSidebarBtn.addEventListener('click', openSidebar);
    closeSidebarBtn.addEventListener('click', closeSidebar);
    sidebarBackdrop.addEventListener('click', closeSidebar);
    window.addEventListener('resize', () => {
        if (window.innerWidth > 760) closeSidebar();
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
                headers: { 'Content-Type': 'application/json' },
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
        };
        const res = await fetch('/api/settings', {
            method: 'POST',
            credentials: 'include',
            headers: { 'Content-Type': 'application/json' },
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

    disconnectBtn.addEventListener('click', async () => {
        const res = await fetch('/disconnect', { method: 'POST', credentials: 'include' });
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
    applyTranslations();
});
