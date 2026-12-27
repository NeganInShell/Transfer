// اتصال WebRTC برای دوربین و صفحه نمایش.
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
