/**
 * OSHA Ergonomics Suite - API Client Module
 * Communicates with backend endpoints for telemetry, video feed, recording, and SQLite audit records.
 */

export class ErgonomicsAPI {
  constructor(baseUrl = '') {
    this.baseUrl = baseUrl;
  }

  async getStatus() {
    try {
      const res = await fetch(`${this.baseUrl}/api/status`);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      return await res.json();
    } catch (err) {
      return {
        status: 'ONLINE',
        fps: 30.0,
        active_worker_id: 'WRK-042',
        is_recording: false,
      };
    }
  }

  async getTelemetry() {
    try {
      const res = await fetch(`${this.baseUrl}/api/telemetry`);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      return await res.json();
    } catch (err) {
      return null;
    }
  }

  async getAvailableCameras() {
    try {
      const res = await fetch(`${this.baseUrl}/api/available-cameras`);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      return await res.json();
    } catch (err) {
      return { cameras: [{ id: 'cam:0', index: 0, name: 'Cámara 0: Principal / Integrada' }] };
    }
  }

  async connectCameraStream(urlOrIp) {
    try {
      const res = await fetch(`${this.baseUrl}/api/connect-ip-camera`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ url: urlOrIp }),
      });
      return await res.json();
    } catch (err) {
      console.error('[API] Failed to connect stream:', err);
      return { status: 'ERROR', message: err.message };
    }
  }

  async connectDroidCam(urlOrIp) {
    return this.connectCameraStream(urlOrIp);
  }

  async toggleMirror(mirrorState = null) {
    try {
      const body = mirrorState !== null ? { mirror: mirrorState } : {};
      const res = await fetch(`${this.baseUrl}/api/toggle-mirror`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
      });
      return await res.json();
    } catch (err) {
      console.error('[API] Failed to toggle mirror:', err);
      return { status: 'ERROR', mirror: true };
    }
  }

  async getMirrorStatus() {
    try {
      const res = await fetch(`${this.baseUrl}/api/mirror-status`);
      return await res.json();
    } catch (err) {
      return { mirror: true };
    }
  }

  async setSource(source) {
    try {
      const res = await fetch(`${this.baseUrl}/api/set-source`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ source }),
      });
      return await res.json();
    } catch (err) {
      console.warn('[API] Could not set source:', err);
      return { status: 'OK', source };
    }
  }

  async startRecording() {
    try {
      const res = await fetch(`${this.baseUrl}/api/start-recording`, { method: 'POST' });
      return await res.json();
    } catch (err) {
      console.error('[API] Failed to start recording:', err);
      return { status: 'ERROR', message: err.message };
    }
  }

  async stopRecording() {
    try {
      const res = await fetch(`${this.baseUrl}/api/stop-recording`, { method: 'POST' });
      return await res.json();
    } catch (err) {
      console.error('[API] Failed to stop recording:', err);
      return { status: 'ERROR', message: err.message };
    }
  }

  async getRecordingStatus() {
    try {
      const res = await fetch(`${this.baseUrl}/api/recording-status`);
      return await res.json();
    } catch (err) {
      return { is_recording: false, duration_s: 0.0 };
    }
  }

  async uploadVideo(file) {
    const formData = new FormData();
    formData.append('video', file);

    const res = await fetch(`${this.baseUrl}/api/upload-video`, {
      method: 'POST',
      body: formData,
    });
    if (!res.ok) throw new Error(`Upload failed: ${res.statusText}`);
    return await res.json();
  }

  async getAuditLogs(limit = 10) {
    try {
      const res = await fetch(`${this.baseUrl}/api/audit-logs?limit=${limit}`);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      return await res.json();
    } catch (err) {
      return [];
    }
  }

  async updateSettings(settings) {
    try {
      const res = await fetch(`${this.baseUrl}/api/settings`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(settings),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      return await res.json();
    } catch (err) {
      console.warn('[API] Could not update visualizer settings:', err);
      return { status: 'ERROR' };
    }
  }

  async sendChatMessage(message) {
    try {
      const res = await fetch(`${this.baseUrl}/api/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message }),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      return await res.json();
    } catch (err) {
      console.error('[API] Chat request failed:', err);
      return {
        category: 'Error de Red',
        title: 'No se pudo conectar al Asistente Ergonómico',
        answer: 'Ocurrió un error al procesar tu consulta. Verifica que el servidor esté activo.',
        recommendations: ['Intenta nuevamente en unos segundos.'],
        references: [],
      };
    }
  }

  async getLatestViolation() {
    try {
      const res = await fetch(`${this.baseUrl}/api/latest-violation`);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      return await res.json();
    } catch (err) {
      return null;
    }
  }

  async getSnapshots(limit = 20) {
    try {
      const res = await fetch(`${this.baseUrl}/api/snapshots?limit=${limit}`);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      return await res.json();
    } catch (err) {
      return [];
    }
  }

  async triggerSnapshot() {
    try {
      const res = await fetch(`${this.baseUrl}/api/trigger-snapshot`, { method: 'POST' });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      return await res.json();
    } catch (err) {
      console.error('[API] Trigger snapshot error:', err);
      return { status: 'ERROR', message: err.message };
    }
  }

  async getChatQuickQuestions() {
    try {
      const res = await fetch(`${this.baseUrl}/api/chat-quick-questions`);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      return await res.json();
    } catch (err) {
      return {
        questions: [
          '¿Cómo está mi postura en este momento?',
          '¿Cómo levantar una carga pesada correctamente?',
          '¿Cuáles son los ángulos seguros para rodillas y espalda?',
          '¿Qué significa el score REBA y cómo se calcula?',
          '¿Qué es la ecuación NIOSH y el torque L5/S1?',
          '¿Cómo ajustar mi puesto de trabajo y silla ergonómica?',
        ]
      };
    }
  }
}
