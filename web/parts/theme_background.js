// تم‌ها، پس‌زمینه و ناوبری.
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

    function applyTheme(theme, isAuto = false) {
        // قبلاً برای dark هیچ کلاس اضافه نمی‌شد و اتکا بر :root بود؛ حالا
        // هر تم با کلاس صریح اعمال می‌شود تا تداخل/نبودن کلاس رخ ندهد.
        const themeClasses = ['theme-dark', 'theme-dark-polished', 'theme-space', 'theme-iran', 'theme-light'];
        themeClasses.forEach(cls => document.body.classList.remove(cls));
        document.body.classList.add(`theme-${theme}`);
        const activeKey = isAuto ? 'auto' : theme;
        document.querySelectorAll('.theme-option').forEach(opt => {
            opt.classList.toggle('active', opt.dataset.theme === activeKey);
        });
        currentTheme = theme;
        if (isAuto) {
            localStorage.removeItem('negan-theme');
        } else {
            localStorage.setItem('negan-theme', theme);
        }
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
        requestAnimationFrame(() => toast.classList.add('visible'));
        setTimeout(() => {
            toast.classList.remove('visible');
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
                applySystemTheme(true);
            });
            document.getElementById('themeSelector').prepend(autoOption);
        }
        if (!localStorage.getItem('negan-theme')) {
            applySystemTheme(true);
        }
    }

    function applySystemTheme(isAuto = false) {
        if (window.matchMedia && window.matchMedia('(prefers-color-scheme: light)').matches) {
            applyTheme('light', isAuto);
        } else {
            applyTheme('dark', isAuto);
        }
    }

    if (window.matchMedia) {
        const darkModeQuery = window.matchMedia('(prefers-color-scheme: dark)');
        const handleSystemThemeChange = () => {
            if (!localStorage.getItem('negan-theme')) {
                applySystemTheme(true);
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
            zone.classList.add('drag-over');
            zone.style.borderColor = 'var(--accent)';
        });

        zone.addEventListener('dragleave', () => {
            zone.classList.remove('drag-over');
            zone.style.borderColor = '';
        });

        zone.addEventListener('drop', (e) => {
            e.preventDefault();
            zone.classList.remove('drag-over');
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
