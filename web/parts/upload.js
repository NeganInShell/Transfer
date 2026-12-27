// آپلود سریع با قطعه‌های موازی و بازگشت خودکار.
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
