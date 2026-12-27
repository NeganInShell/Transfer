// احراز هویت، CSRF و راه‌اندازی برنامه. (اسکریپت defer؛ DOM هنگام اجرا آماده است.)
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
    const authSetupError = document.getElementById('authSetupError');
    const dashboard = document.getElementById('dashboard');
    const deviceForm = document.getElementById('deviceForm');
    const deviceNameField = document.getElementById('deviceNameField');
    const langToggleBtn = document.getElementById('langToggleBtn');
    const langToggleBtn2 = document.getElementById('langToggleBtn2');
    const langToggleBtn3 = document.getElementById('langToggleBtn3');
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
        // بدون سشن معتبر، /api/csrf عمداً 403 می‌دهد (برای جلوگیری از
        // سوءاستفاده از سشن‌های بی‌رمز). فقط وقتی سشن معتبر است یا رمز
        // تعریف نشده، CSRF بگیر.
        try {
            const status = await checkAuthStatus();
            if (status.passwordRequired && !status.sessionValid) {
                if (window._bootApi) window._bootApi('SKIP /api/csrf: unauthenticated');
                return;
            }
        } catch (_e) {
            return;
        }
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

    async function _authRequest(path, password) {
        try {
            const res = await fetch(path, {
                method: 'POST',
                credentials: 'include',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ password }),
            });
            try {
                return { ok: res.ok, status: res.status, data: await res.json() };
            } catch (_e) {
                return { ok: false, status: res.status, data: {} };
            }
        } catch (_e) {
            return { ok: false, status: 0, data: {} };
        }
    }

    async function handleSetPassword(password) {
        const { status, data } = await _authRequest('/api/auth/set-password', password);
        if (data.status === 'ok') return true;
        // Error must be shown on the setup screen itself (authError lives
        // inside the hidden login form and was invisible here).
        if (authSetupError) {
            authSetupError.textContent = status === 429 ? 'Too many attempts. Try again later.' : (data.message || 'Failed');
            authSetupError.style.display = 'block';
        }
        return false;
    }

    async function handleLogin(password) {
        const { status, data } = await _authRequest('/api/auth/login', password);
        if (data.status === 'ok') return true;
        // 400 "No password set." means the owner has not set a password yet:
        // switch to the setup screen instead of leaving the user stuck on login.
        if (status === 400 && data.message === 'No password set.') {
            authSetup.classList.remove('hidden');
            authLogin.classList.add('hidden');
            return false;
        }
        // 401 = wrong password (expected rejection, not a crash); 429 = lockout.
        authError.textContent = status === 429 ? 'Too many attempts. Try again later.' : (data.message || 'Failed');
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
