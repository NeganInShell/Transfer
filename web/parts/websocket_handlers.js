// پردازش پیام‌های WebSocket.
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
