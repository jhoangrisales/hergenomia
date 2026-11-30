/**
 * OSHA Ergonomics Suite - Main Application Controller
 * Entry point orchestrating HUD, Live Camera/Video Streaming, Recording, and Telemetry.
 */

import { ErgonomicsAPI } from './api.js';
import { HUDCanvasRenderer } from './hud_canvas.js';
import { TelemetryManager } from './telemetry.js?v=20261124_v6';
import { ChatbotController } from './chatbot.js';
import { StretchBreakTimer } from './stretch_timer.js?v=20261124_v6';
import { speak, cancelSpeech } from './voice_engine.js';

class AppController {
  constructor() {
    this.api = new ErgonomicsAPI();
    this.telemetry = new TelemetryManager();
    this.chatbot = new ChatbotController(this.api);

    const canvasEl = document.getElementById('hud-overlay-canvas');
    this.hud = canvasEl ? new HUDCanvasRenderer(canvasEl) : null;

    this.isPlaying = true;
    this.isRecording = false;
    this.recordingInterval = null;
    this.recordingSeconds = 0;
    this.activeSource = 'demo-warehouse';
    this.voiceAlertsEnabled = true;
    this.lastSpokenViolationId = null;
    this.toastTimeout = null;
    this.stretchTimer = null;

    this.init();
  }

  async init() {
    this.bindEvents();
    this.startHUDLoop();
    await this.refreshData();
    await this.populateCameraOptions();

    // Periodic telemetry & audit logs polling
    setInterval(() => this.pollLiveMetrics(), 1000);

    // 2-hour stretch break timer
    this.stretchTimer = new StretchBreakTimer(2 * 60 * 60 * 1000);
  }

  bindEvents() {
    // Activate Computer Webcam Quick Button
    const btnUseWebcam = document.getElementById('btn-use-webcam');
    if (btnUseWebcam) {
      btnUseWebcam.addEventListener('click', async () => {
        const sel = document.getElementById('select-video-source');
        if (sel) sel.value = 'webcam';
        this.activeSource = 'webcam';
        await this.handleSourceChange('webcam');
      });
    }

    // Open DroidCam Modal Button
    const btnOpenDroidcam = document.getElementById('btn-open-droidcam');
    if (btnOpenDroidcam) {
      btnOpenDroidcam.addEventListener('click', () => this.toggleDroidCamModal(true));
    }

    // Toggle Camera Mirror Mode Button
    const btnMirror = document.getElementById('btn-toggle-mirror');
    if (btnMirror) {
      btnMirror.addEventListener('click', async () => {
        try {
          const res = await this.api.toggleMirror();
          const isMirror = Boolean(res.mirror);
          btnMirror.classList.toggle('active', isMirror);
          const lbl = document.getElementById('label-mirror');
          if (lbl) lbl.textContent = isMirror ? 'Espejo: Activado' : 'Espejo: Desactivado';
          this.telemetry.showToast(
            isMirror ? 'Orientación en espejo activada (natural)' : 'Orientación en espejo desactivada',
            'info'
          );
        } catch (err) {
          console.error('[Mirror Toggle Error]', err);
        }
      });
    }

    // Close DroidCam Modal Button
    const btnCloseDroidcam = document.getElementById('btn-close-droidcam-modal');
    if (btnCloseDroidcam) {
      btnCloseDroidcam.addEventListener('click', () => this.toggleDroidCamModal(false));
    }

    // Modal Backdrop Click Outside
    const modalDroidcam = document.getElementById('modal-droidcam');
    if (modalDroidcam) {
      modalDroidcam.addEventListener('click', (e) => {
        if (e.target === modalDroidcam) {
          this.toggleDroidCamModal(false);
        }
      });
    }

    // Submit DroidCam Connection
    const btnSubmitDroidcam = document.getElementById('btn-submit-droidcam');
    const inputDroidcam = document.getElementById('input-droidcam-ip');
    if (btnSubmitDroidcam && inputDroidcam) {
      btnSubmitDroidcam.addEventListener('click', () => this.handleConnectDroidCam());
      inputDroidcam.addEventListener('keydown', (e) => {
        if (e.key === 'Enter') {
          e.preventDefault();
          this.handleConnectDroidCam();
        }
      });
    }

    // Refresh Camera Devices Button
    const btnRefreshCams = document.getElementById('btn-refresh-cameras');
    if (btnRefreshCams) {
      btnRefreshCams.addEventListener('click', async () => {
        btnRefreshCams.classList.add('rotating');
        await this.populateCameraOptions();
        setTimeout(() => btnRefreshCams.classList.remove('rotating'), 600);
      });
    }

    // Voice Alert Toggle Button
    const btnToggleVoice = document.getElementById('btn-toggle-voice');
    if (btnToggleVoice) {
      btnToggleVoice.addEventListener('click', () => {
        this.voiceAlertsEnabled = !this.voiceAlertsEnabled;
        btnToggleVoice.classList.toggle('active', this.voiceAlertsEnabled);
        btnToggleVoice.classList.toggle('muted', !this.voiceAlertsEnabled);
        const label = document.getElementById('voice-btn-label');
        if (label) {
          label.textContent = this.voiceAlertsEnabled ? 'Voz: Activada' : 'Voz: Silenciada';
        }
        if (!this.voiceAlertsEnabled && 'speechSynthesis' in window) {
          window.speechSynthesis.cancel();
        }
      });
    }

    // Manual Instant Snapshot Button
    const btnManualSnap = document.getElementById('btn-manual-snapshot');
    if (btnManualSnap) {
      btnManualSnap.addEventListener('click', async () => {
        const res = await this.api.triggerSnapshot();
        if (res.status === 'OK') {
          const telem = await this.api.getTelemetry();
          const violationData = (telem && telem.latest_violation) ? telem.latest_violation : {
            id: Date.now(),
            timestamp: res.timestamp || new Date().toLocaleString(),
            snapshot_url: res.url,
            risk_level: (telem && telem.risk_level) || 'HIGH RISK',
            violation_reason: 'Captura Instantánea Solicitada',
            diagnosis: 'Fotograma registrado para auditoría biomecánica.',
            health_risk: 'Evaluación postural activa.',
            corrective_action: 'Consulte las métricas en pantalla para corregir la postura.',
            spoken_summary: 'Foto capturada exitosamente.',
          };
          this.telemetry.updateSnapshotCard(violationData);
          this.showViolationToast(violationData);
          const logs = await this.api.getAuditLogs(10);
          this.telemetry.renderAuditTable(logs);
        } else {
          alert(res.message || 'No se pudo tomar la foto.');
        }
      });
    }

    // Close Toast Alert
    const btnCloseToast = document.getElementById('btn-close-toast');
    const toastEl = document.getElementById('violation-toast');
    if (btnCloseToast && toastEl) {
      btnCloseToast.addEventListener('click', () => {
        toastEl.classList.add('hidden');
        if (this.toastTimeout) clearTimeout(this.toastTimeout);
      });
    }

    // Play / Pause Button
    const btnPlay = document.getElementById('btn-play-pause');
    if (btnPlay) {
      btnPlay.addEventListener('click', () => {
        this.isPlaying = !this.isPlaying;
        btnPlay.classList.toggle('playing', this.isPlaying);
        const icon = btnPlay.querySelector('img');
        if (icon) {
          icon.src = this.isPlaying ? 'assets/icons/pause.svg' : 'assets/icons/play.svg';
          icon.alt = this.isPlaying ? 'Pause' : 'Play';
        }
      });
    }

    // Record Button (Camera or Video)
    const btnRecord = document.getElementById('btn-record');
    if (btnRecord) {
      btnRecord.addEventListener('click', () => this.toggleRecording());
    }

    // Upload Video Button & Input
    const btnUpload = document.getElementById('btn-upload-video');
    const inputVideo = document.getElementById('input-video-file');
    if (btnUpload && inputVideo) {
      btnUpload.addEventListener('click', () => inputVideo.click());
      inputVideo.addEventListener('change', (e) => this.handleVideoUpload(e));
    }

    // Source Selector
    const selSource = document.getElementById('select-video-source');
    if (selSource) {
      selSource.addEventListener('change', (e) => {
        this.activeSource = e.target.value;
        this.handleSourceChange(this.activeSource);
      });
    }

    // Toggle: Ghost Avatar
    const toggleGhost = document.getElementById('toggle-ghost-avatar');
    if (toggleGhost) {
      toggleGhost.addEventListener('change', async (e) => {
        await this.api.updateSettings({ enable_ghost: e.target.checked });
        this.refreshActiveFeed();
      });
    }

    // Toggle: Back Angle Wedge
    const toggleWedge = document.getElementById('toggle-back-wedge');
    if (toggleWedge) {
      toggleWedge.addEventListener('change', async (e) => {
        await this.api.updateSettings({ enable_wedge: e.target.checked });
        this.refreshActiveFeed();
      });
    }

    // Toggle: Viewfinder Brackets
    const toggleBrackets = document.getElementById('toggle-brackets');
    if (toggleBrackets) {
      toggleBrackets.addEventListener('change', async (e) => {
        if (this.hud) this.hud.showBrackets = e.target.checked;
        await this.api.updateSettings({ enable_brackets: e.target.checked });
        this.refreshActiveFeed();
      });
    }

    // Sidebar Stretch Break Trigger
    const btnSidebarStretch = document.getElementById('btn-trigger-stretch-sidebar');
    if (btnSidebarStretch) {
      btnSidebarStretch.addEventListener('click', () => {
        if (this.stretchTimer) {
          this.stretchTimer._triggerBreak();
        } else {
          document.getElementById('btn-stretch-now')?.click();
        }
      });
    }

    // Dual-Zone Segmented Navigation & Vision Settings Popover
    this._bindZoneNavigation();
    this._bindVisionSettingsPopover();
  }

  _bindZoneNavigation() {
    const tabOperator = document.getElementById('tab-zone-operator');
    const tabAuditor = document.getElementById('tab-zone-auditor');
    const zoneOperator = document.getElementById('zone-operator');
    const zoneAuditor = document.getElementById('zone-auditor');

    if (!tabOperator || !tabAuditor || !zoneOperator || !zoneAuditor) return;

    const switchZone = (target) => {
      const isOperator = target === 'operator';
      tabOperator.classList.toggle('active', isOperator);
      tabAuditor.classList.toggle('active', !isOperator);
      zoneOperator.classList.toggle('active-zone', isOperator);
      zoneAuditor.classList.toggle('active-zone', !isOperator);
    };

    tabOperator.addEventListener('click', () => switchZone('operator'));
    tabAuditor.addEventListener('click', () => switchZone('auditor'));
  }

  _bindVisionSettingsPopover() {
    const btnToggle = document.getElementById('btn-toggle-vision-settings');
    const popover = document.getElementById('popover-vision-settings');
    if (!btnToggle || !popover) return;

    btnToggle.addEventListener('click', (e) => {
      e.stopPropagation();
      const isOpen = popover.classList.toggle('open');
      btnToggle.setAttribute('aria-expanded', isOpen ? 'true' : 'false');
    });

    document.addEventListener('click', (e) => {
      if (popover.classList.contains('open') && !popover.contains(e.target) && e.target !== btnToggle) {
        popover.classList.remove('open');
        btnToggle.setAttribute('aria-expanded', 'false');
      }
    });

    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && popover.classList.contains('open')) {
        popover.classList.remove('open');
        btnToggle.setAttribute('aria-expanded', 'false');
      }
    });
  }

  refreshActiveFeed() {
    const videoEl = document.getElementById('main-video-feed');
    if (!videoEl) return;
    if (this.activeSource.startsWith('demo-')) {
      videoEl.src = `/render-demo?source=${this.activeSource}&t=${Date.now()}`;
    }
  }

  async toggleRecording() {
    const btnRecord = document.getElementById('btn-record');
    const recordText = document.getElementById('record-btn-text');
    const downloadBar = document.getElementById('recording-download-bar');

    if (!this.isRecording) {
      // START RECORDING
      const res = await this.api.startRecording();
      if (res.status === 'RECORDING_STARTED' || res.status === 'ALREADY_RECORDING') {
        this.isRecording = true;
        this.recordingSeconds = 0;
        btnRecord.classList.add('recording');
        if (downloadBar) downloadBar.classList.add('hidden');

        this.recordingInterval = setInterval(() => {
          this.recordingSeconds++;
          const mins = String(Math.floor(this.recordingSeconds / 60)).padStart(2, '0');
          const secs = String(this.recordingSeconds % 60).padStart(2, '0');
          if (recordText) recordText.textContent = `REC ${mins}:${secs}`;
        }, 1000);
      }
    } else {
      // STOP RECORDING
      clearInterval(this.recordingInterval);
      const res = await this.api.stopRecording();
      this.isRecording = false;
      btnRecord.classList.remove('recording');
      if (recordText) recordText.textContent = 'Grabar';

      if (res.status === 'RECORDING_STOPPED' && downloadBar) {
        const desc = document.getElementById('recording-download-desc');
        const dlBtn = document.getElementById('btn-download-recording');
        if (desc) desc.textContent = `${res.filename} (${res.duration_s}s · ${res.frame_count} frames)`;
        if (dlBtn) {
          dlBtn.href = res.url;
          dlBtn.setAttribute('download', res.filename);
        }
        downloadBar.classList.remove('hidden');
      }
    }
  }

  async handleVideoUpload(event) {
    const file = event.target.files[0];
    if (!file) return;

    const btnUpload = document.getElementById('btn-upload-video');
    const spanText = btnUpload.querySelector('span');
    if (spanText) spanText.textContent = 'Procesando...';

    try {
      const res = await this.api.uploadVideo(file);
      if (res.status === 'UPLOAD_SUCCESS') {
        // Switch feed to live MJPEG stream of uploaded video
        const videoEl = document.getElementById('main-video-feed');
        if (videoEl) {
          videoEl.src = `/video-feed?t=${Date.now()}`;
        }
        // Update selector text
        const sel = document.getElementById('select-video-source');
        if (sel) {
          let opt = sel.querySelector('option[value="uploaded"]');
          if (!opt) {
            opt = document.createElement('option');
            opt.value = 'uploaded';
            sel.appendChild(opt);
          }
          opt.textContent = `Video: ${file.name}`;
          sel.value = 'uploaded';
        }
      }
    } catch (err) {
      console.error('[Upload] Error:', err);
    } finally {
      if (spanText) spanText.textContent = 'Subir Video';
    }
  }

  toggleDroidCamModal(open) {
    const modal = document.getElementById('modal-droidcam');
    const input = document.getElementById('input-droidcam-ip');
    const statusBox = document.getElementById('droidcam-status-message');

    if (modal) {
      modal.classList.toggle('hidden', !open);
      if (open) {
        if (statusBox) statusBox.classList.add('hidden');
        if (input) setTimeout(() => input.focus(), 150);
      }
    }
  }

  updateCameraButtonsActiveState() {
    const btnWebcam = document.getElementById('btn-use-webcam');
    if (btnWebcam) {
      const isWebcam = (this.activeSource === 'webcam' || this.activeSource === 'cam:0');
      btnWebcam.classList.toggle('active-cam', isWebcam);
    }
  }

  async populateCameraOptions() {
    const optgroup = document.getElementById('optgroup-detected-cameras');
    if (!optgroup) return;

    try {
      const data = await this.api.getAvailableCameras();
      const cameras = data.cameras || [];
      optgroup.innerHTML = '';

      if (cameras.length === 0) {
        const opt = document.createElement('option');
        opt.value = 'webcam';
        opt.textContent = 'Cámara 0: Principal / Integrada';
        optgroup.appendChild(opt);
      } else {
        cameras.forEach((cam) => {
          const opt = document.createElement('option');
          // For primary camera (index 0), allow both 'webcam' and 'cam:0'
          opt.value = cam.index === 0 ? 'webcam' : cam.id;
          opt.textContent = cam.name;
          optgroup.appendChild(opt);
        });
      }

      // If active source is a camera, sync dropdown and button state
      const sel = document.getElementById('select-video-source');
      if (sel) {
        if (this.activeSource === 'cam:0' || this.activeSource === 'webcam') {
          sel.value = 'webcam';
        } else if (this.activeSource.startsWith('cam:')) {
          sel.value = this.activeSource;
        }
      }
      this.updateCameraButtonsActiveState();
    } catch (err) {
      console.warn('[Cameras] Could not enumerate devices:', err);
    }
  }

  async handleConnectDroidCam() {
    const input = document.getElementById('input-droidcam-ip');
    const statusBox = document.getElementById('droidcam-status-message');
    const btnSubmit = document.getElementById('btn-submit-droidcam');
    if (!input || !statusBox) return;

    const val = input.value.trim();
    if (!val) {
      statusBox.className = 'modal-status-box status-error';
      statusBox.textContent = 'Por favor escribe la IP o URL del flujo de video o celular.';
      statusBox.classList.remove('hidden');
      return;
    }

    statusBox.className = 'modal-status-box status-info';
    statusBox.textContent = 'Conectando con la cámara de red / celular... Por favor espera.';
    statusBox.classList.remove('hidden');
    if (btnSubmit) btnSubmit.disabled = true;

    try {
      const res = await this.api.connectCameraStream(val);
      if (res.status === 'OK') {
        statusBox.className = 'modal-status-box status-success';
        statusBox.textContent = '¡Cámara conectada con éxito! Iniciando análisis biomecánico...';

        this.activeSource = res.source;

        // Add or select option in dropdown
        const sel = document.getElementById('select-video-source');
        if (sel) {
          let opt = sel.querySelector(`option[value="${res.source}"]`);
          if (!opt) {
            opt = document.createElement('option');
            opt.value = res.source;
            sel.appendChild(opt);
          }
          opt.textContent = `Cámara Red: ${res.url}`;
          sel.value = res.source;
        }

        // Update video feed element
        const videoEl = document.getElementById('main-video-feed');
        if (videoEl) {
          videoEl.src = `/video-feed?source=${encodeURIComponent(res.source)}&t=${Date.now()}`;
        }

        setTimeout(() => {
          this.toggleDroidCamModal(false);
          statusBox.classList.add('hidden');
        }, 1200);

      } else {
        statusBox.className = 'modal-status-box status-error';
        statusBox.textContent = res.message || 'No se pudo conectar a la cámara. Verifica la IP, puerto y red.';
      }
    } catch (err) {
      statusBox.className = 'modal-status-box status-error';
      statusBox.textContent = 'Error de comunicación: ' + err.message;
    } finally {
      if (btnSubmit) btnSubmit.disabled = false;
    }
  }

  async handleSourceChange(source) {
    this.activeSource = source;
    this.updateCameraButtonsActiveState();

    const videoEl = document.getElementById('main-video-feed');
    if (!videoEl) return;

    if (source === 'droidcam-ip') {
      this.toggleDroidCamModal(true);
      return;
    }

    if (source === 'webcam' || source.startsWith('cam:')) {
      const res = await this.api.setSource(source);
      if (res.status === 'OK') {
        videoEl.src = `/video-feed?source=${encodeURIComponent(source)}&t=${Date.now()}`;
      } else {
        alert(res.message || 'No se pudo abrir la cámara seleccionada.');
      }
    } else if (source.startsWith('url:') || source.startsWith('http')) {
      await this.api.setSource(source);
      videoEl.src = `/video-feed?source=${encodeURIComponent(source)}&t=${Date.now()}`;
    } else if (source === 'demo-warehouse') {
      await this.api.setSource('demo-warehouse');
      videoEl.src = `/render-demo?source=demo-warehouse&t=${Date.now()}`;
    } else if (source === 'demo-grid') {
      await this.api.setSource('demo-grid');
      videoEl.src = `/render-demo?source=demo-grid&t=${Date.now()}`;
    }
  }

  startHUDLoop() {
    if (!this.hud) return;

    const render = () => {
      this.hud.clear();
      this.hud.drawViewfinder();
      requestAnimationFrame(render);
    };

    requestAnimationFrame(render);
  }

  async refreshData() {
    const logs = await this.api.getAuditLogs(10);
    this.telemetry.renderAuditTable(logs);

    this.telemetry.updateMetrics({
      reba_score: 8,
      reba_action: 'Action Level 3 (High)',
      trunk_angle_deg: 31.4,
      knee_angle_deg: 114.0,
      neck_angle_deg: 75.9,
      elbow_angle_deg: 112.0,
      l5s1_torque_nm: 114.8,
      compressive_load_n: 2799,
      risk_level: 'HIGH RISK',
    });
  }

  async pollLiveMetrics() {
    // Poll telemetry from live engine if active
    const telem = await this.api.getTelemetry();
    if (telem && Object.keys(telem).length > 0) {
      this.telemetry.updateMetrics(telem);

      // Check if engine registered a bad posture violation
      if (telem.latest_violation) {
        this.telemetry.updateSnapshotCard(telem.latest_violation);

        // Check if this is a newly triggered violation event to alert and speak
        if (telem.latest_violation.id && telem.latest_violation.id !== this.lastSpokenViolationId) {
          this.lastSpokenViolationId = telem.latest_violation.id;
          this.showViolationToast(telem.latest_violation);
          this.speakViolation(telem.latest_violation);
        }
      }
    }

    const logs = await this.api.getAuditLogs(10);
    this.telemetry.renderAuditTable(logs);
  }

  showViolationToast(violation) {
    const toast = document.getElementById('violation-toast');
    if (!toast) return;

    const thumb = document.getElementById('toast-thumbnail');
    const badge = document.getElementById('toast-risk-badge');
    const reason = document.getElementById('toast-reason');
    const explanation = document.getElementById('toast-explanation');
    const timeEl = document.getElementById('toast-time');

    if (thumb && violation.snapshot_url) {
      thumb.src = `${violation.snapshot_url}?t=${Date.now()}`;
      thumb.onclick = () => this.telemetry.openSnapshotModal(violation);
    }
    if (badge) {
      const riskClass = (violation.risk_level || 'HIGH RISK').toLowerCase().replace(/\s+/g, '-');
      badge.className = `badge badge-${riskClass}`;
      badge.textContent = violation.risk_level || 'HIGH RISK';
    }
    if (reason) {
      reason.textContent = violation.violation_reason || 'Infracción Postural';
    }
    if (explanation) {
      explanation.textContent = violation.spoken_summary || violation.diagnosis || 'Postura fuera de rango ergonómico.';
    }
    if (timeEl) {
      timeEl.textContent = violation.timestamp ? violation.timestamp.split(' ')[1] : 'Ahora';
    }

    toast.classList.remove('hidden');

    if (this.toastTimeout) clearTimeout(this.toastTimeout);
    this.toastTimeout = setTimeout(() => {
      toast.classList.add('hidden');
    }, 7000);
  }

  speakViolation(violation) {
    if (!this.voiceAlertsEnabled) return;
    const text = violation.spoken_summary ||
      `Oye, cuidado con la postura. ${violation.violation_reason || 'Algo no está bien'}. Corrígela para no lastimarte.`;
    speak(text);
  }
}

// Bootstrap on DOM ready
document.addEventListener('DOMContentLoaded', () => {
  window.__APP__ = new AppController();
});
