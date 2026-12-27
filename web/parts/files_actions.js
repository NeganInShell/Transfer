// حذف، تغییر نام، پیش‌نمایش و اشتراک فایل.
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
