// ترجمه، ناوبری و ابزارهای عمومی.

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
        // همه دکمه‌های تغییر زبان (صفحه ورود، راه‌اندازی و ورود بدون رمز)
        // باید هم‌زمان به‌روز شوند؛ در غیر این صورت فقط دکمه اول کار می‌کرد.
        const langLabel = currentLanguage === 'fa' ? 'English' : 'فارسی';
        [langToggleBtn, langToggleBtn2, langToggleBtn3].forEach((btn) => {
            if (btn) btn.textContent = langLabel;
        });
        document.querySelectorAll('[data-i18n]').forEach((node) => {
            node.textContent = t(node.dataset.i18n);
        });
        document.querySelectorAll('[data-i18n-placeholder]').forEach((node) => {
            node.placeholder = t(node.dataset.i18nPlaceholder);
        });
        if (copyUrlBtn) copyUrlBtn.textContent = t('copy');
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
