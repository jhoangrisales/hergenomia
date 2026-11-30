/**
 * OSHA Ergonomics Suite - Telemetry UI Manager
 * Reactive binding between numerical biomechanics data and DOM components.
 */

export class TelemetryManager {
  constructor() {
    // DOM Elements
    this.elRebaScore = document.getElementById('metric-reba-score');
    this.elRebaAction = document.getElementById('metric-reba-action');
    this.elTrunkAngle = document.getElementById('metric-trunk-angle');
    this.elKneeAngle = document.getElementById('metric-knee-angle');
    this.elNeckAngle = document.getElementById('metric-neck-angle');
    this.elElbowAngle = document.getElementById('metric-elbow-angle');
    this.elL5S1Torque = document.getElementById('metric-l5s1-torque');
    this.elCompressiveLoad = document.getElementById('metric-compressive-load');
    this.elGlobalRiskBadge = document.getElementById('global-risk-badge');
    this.elStatusAccent = document.getElementById('telemetry-status-accent');
    this.elGaugePath = document.getElementById('reba-gauge-val');
    this.elAuditTableBody = document.getElementById('audit-table-body');

    // Multi-Pose & Bilateral Joint Elements
    this.elPoseName = document.getElementById('metric-pose-name');
    this.elPoseVerdict = document.getElementById('metric-pose-verdict');
    this.elPoseRec = document.getElementById('metric-pose-rec');
    this.elKneeLeft = document.getElementById('metric-knee-left');
    this.elKneeRight = document.getElementById('metric-knee-right');
    this.elElbowLeft = document.getElementById('metric-elbow-left');
    this.elElbowRight = document.getElementById('metric-elbow-right');
    this.elShoulderLeft = document.getElementById('metric-shoulder-left');
    this.elShoulderRight = document.getElementById('metric-shoulder-right');
    this.elHipLeft = document.getElementById('metric-hip-left');
    this.elHipRight = document.getElementById('metric-hip-right');

    // Automatic Snapshot & Diagnosis Card Elements
    this.elSnapshotCard = document.getElementById('card-latest-snapshot');
    this.elSnapshotCardImg = document.getElementById('snapshot-card-img');
    this.elSnapshotTimestamp = document.getElementById('snap-card-timestamp');
    this.elSnapshotWhy = document.getElementById('snap-card-why');
    this.elSnapshotRisk = document.getElementById('snap-card-risk');
    this.elSnapshotCorrect = document.getElementById('snap-card-correct');
    this.elSnapshotBadge = document.getElementById('snapshot-card-badge');
    this.btnOpenSnapZoom = document.getElementById('btn-open-snap-zoom');

    // Modal Snapshot Elements
    this.modalSnap = document.getElementById('modal-snapshot-viewer');
    this.modalSnapImg = document.getElementById('modal-snap-img');
    this.modalSnapRisk = document.getElementById('modal-snap-risk');
    this.modalSnapTimestamp = document.getElementById('modal-snap-timestamp');
    this.modalSnapWhy = document.getElementById('modal-snap-why');
    this.modalSnapRiskDesc = document.getElementById('modal-snap-risk-desc');
    this.modalSnapCorrect = document.getElementById('modal-snap-correct');
    this.modalSnapPills = document.getElementById('modal-snap-pills');
    this.btnDownloadSnapImg = document.getElementById('btn-download-snap-img');
    this.btnCloseSnapModal = document.getElementById('btn-close-snap-modal');

    // Human-Friendly Traffic Light Card Elements (Zone 1: Modo Operador)
    this.elHumanCard = document.getElementById('card-human-status');
    this.elHumanBadge = document.getElementById('human-status-badge');
    this.elHumanDot = document.getElementById('human-status-dot');
    this.elHumanTitle = document.getElementById('human-status-title');
    this.elHumanSubtitle = document.getElementById('human-status-subtitle');
    this.elHumanAdvice = document.getElementById('human-status-advice');

    this.currentViolation = null;
    this._initModalEvents();
  }

  _initModalEvents() {
    if (this.btnOpenSnapZoom) {
      this.btnOpenSnapZoom.addEventListener('click', () => {
        if (this.currentViolation) {
          this.openSnapshotModal(this.currentViolation);
        }
      });
    }

    if (this.btnCloseSnapModal && this.modalSnap) {
      this.btnCloseSnapModal.addEventListener('click', () => {
        this.modalSnap.classList.add('hidden');
      });

      this.modalSnap.addEventListener('click', (e) => {
        if (e.target === this.modalSnap) {
          this.modalSnap.classList.add('hidden');
        }
      });
    }
  }

  updateSnapshotCard(violation) {
    if (!violation) return;
    this.currentViolation = violation;

    if (this.elSnapshotCardImg && violation.snapshot_url) {
      this.elSnapshotCardImg.src = `${violation.snapshot_url}?t=${Date.now()}`;
    }

    if (this.elSnapshotTimestamp) {
      this.elSnapshotTimestamp.textContent = `${violation.timestamp || 'Ahora'} | Frame #${violation.frame_number || 0}`;
    }

    if (this.elSnapshotWhy) {
      this.elSnapshotWhy.textContent = violation.diagnosis || violation.violation_reason || 'Inclinación forzada de columna.';
    }

    if (this.elSnapshotRisk) {
      this.elSnapshotRisk.textContent = violation.health_risk || 'Sobrecarga en la charnela lumbosacra L5/S1.';
    }

    if (this.elSnapshotCorrect) {
      this.elSnapshotCorrect.textContent = violation.corrective_action || 'Flexione las rodillas y mantenga la espalda erguida.';
    }

    if (this.elSnapshotBadge) {
      const riskClass = (violation.risk_level || 'HIGH RISK').toLowerCase().replace(/\s+/g, '-');
      this.elSnapshotBadge.className = `badge badge-${riskClass}`;
      this.elSnapshotBadge.textContent = violation.risk_level || 'HIGH RISK';
    }
  }

  openSnapshotModal(data) {
    if (!this.modalSnap) return;

    const snapUrl = data.snapshot_path || data.snapshot_url || '';
    if (this.modalSnapImg && snapUrl) {
      this.modalSnapImg.src = snapUrl;
    }

    if (this.modalSnapRisk) {
      const riskClass = (data.risk_level || 'HIGH RISK').toLowerCase().replace(/\s+/g, '-');
      this.modalSnapRisk.className = `badge badge-${riskClass}`;
      this.modalSnapRisk.textContent = data.risk_level || 'HIGH RISK';
    }

    if (this.modalSnapTimestamp) {
      this.modalSnapTimestamp.textContent = `${data.timestamp || 'N/A'} | Frame #${data.frame_number || 0}`;
    }

    if (this.modalSnapWhy) {
      this.modalSnapWhy.textContent = data.diagnosis || data.violation_reason || 'Desviación postural no ergonómica.';
    }

    if (this.modalSnapRiskDesc) {
      this.modalSnapRiskDesc.textContent = data.health_risk || 'Riesgo de tensión mecánica y microtrauma acumulativo en la columna.';
    }

    if (this.modalSnapCorrect) {
      this.modalSnapCorrect.textContent = data.corrective_action || 'Ajuste la postura: doble rodillas y mantenga tronco recto.';
    }

    if (this.btnDownloadSnapImg && snapUrl) {
      this.btnDownloadSnapImg.href = snapUrl;
      this.btnDownloadSnapImg.download = `evidencia_postura_${data.id || 'snap'}.jpg`;
    }

    if (this.modalSnapPills) {
      this.modalSnapPills.innerHTML = `
        <span class="metric-pill">Tronco: ${Number(data.trunk_angle_deg || data.trunk_angle || 0).toFixed(1)}°</span>
        <span class="metric-pill">Rodilla: ${Number(data.knee_angle_deg || data.knee_angle || 0).toFixed(1)}°</span>
        <span class="metric-pill">Torque L5/S1: ${Number(data.l5s1_torque_nm || data.torque_nm || 0).toFixed(1)} Nm</span>
        <span class="metric-pill">REBA: Score ${data.reba_score || 1}</span>
      `;
    }

    this.modalSnap.classList.remove('hidden');
  }

  updateMetrics(data) {
    if (!data) return;

    // Update textual telemetry
    if (this.elRebaScore) this.elRebaScore.textContent = data.reba_score ?? '8';
    if (this.elRebaAction) this.elRebaAction.textContent = data.reba_action ?? 'Action Level 3';

    if (this.elTrunkAngle) this.elTrunkAngle.textContent = `${Number(data.trunk_angle_deg || 31.4).toFixed(1)}°`;
    if (this.elKneeAngle) this.elKneeAngle.textContent = `${Number(data.knee_angle_deg || 114.0).toFixed(1)}°`;
    if (this.elNeckAngle) this.elNeckAngle.textContent = `${Number(data.neck_angle_deg || 42.5).toFixed(1)}°`;
    if (this.elElbowAngle) this.elElbowAngle.textContent = `${Number(data.elbow_angle_deg || 112.0).toFixed(1)}°`;

    // Bilateral Legs
    if (this.elKneeLeft) this.elKneeLeft.textContent = `${Number(data.left_knee_angle_deg || data.knee_angle_deg || 114.0).toFixed(1)}°`;
    if (this.elKneeRight) this.elKneeRight.textContent = `${Number(data.right_knee_angle_deg || data.knee_angle_deg || 112.0).toFixed(1)}°`;
    if (this.elHipLeft) this.elHipLeft.textContent = `${Number(data.left_hip_angle_deg || 110.0).toFixed(1)}°`;
    if (this.elHipRight) this.elHipRight.textContent = `${Number(data.right_hip_angle_deg || 108.0).toFixed(1)}°`;

    // Bilateral Arms
    if (this.elElbowLeft) this.elElbowLeft.textContent = `${Number(data.left_elbow_angle_deg || data.elbow_angle_deg || 112.0).toFixed(1)}°`;
    if (this.elElbowRight) this.elElbowRight.textContent = `${Number(data.right_elbow_angle_deg || data.elbow_angle_deg || 115.0).toFixed(1)}°`;
    if (this.elShoulderLeft) this.elShoulderLeft.textContent = `${Number(data.left_shoulder_angle_deg || 34.0).toFixed(1)}°`;
    if (this.elShoulderRight) this.elShoulderRight.textContent = `${Number(data.right_shoulder_angle_deg || 36.0).toFixed(1)}°`;

    // Multi-Pose Classifier
    if (this.elPoseName) this.elPoseName.textContent = data.pose_name || 'Levantamiento de Carga';
    if (this.elPoseVerdict) this.elPoseVerdict.textContent = data.pose_verdict || 'Análisis en Curso';
    if (this.elPoseRec) this.elPoseRec.textContent = data.pose_recommendation || 'Mantén las piernas flexionadas y la columna erguida.';

    if (this.elL5S1Torque) this.elL5S1Torque.textContent = `${Number(data.l5s1_torque_nm || 114.8).toFixed(1)} Nm`;
    if (this.elCompressiveLoad) {
      const load = Number(data.compressive_load_n || 2799);
      this.elCompressiveLoad.textContent = `${load.toLocaleString()} N`;
    }

    // Update Risk Level & Color States
    const risk = (data.risk_level || 'HIGH RISK').toUpperCase();
    this.applyRiskStyle(risk);

    // Update Gauge Arc
    this.updateGauge(Number(data.reba_score || 8));

    // Update Human-Friendly Traffic Light Card (Zone 1)
    this._updateHumanCard(data);
  }

  _updateHumanCard(data) {
    if (!this.elHumanCard) return;

    const risk = (data.risk_level || 'SAFE').toUpperCase();
    const trunk = Number(data.trunk_angle_deg || 0);
    const reba = Number(data.reba_score || 1);

    let state = 'safe';
    let badgeText = 'POSTURA SEGURA';
    let title = 'Postura Confortable y Segura';
    let subtitle = 'Alineación biomecánica adecuada';
    let advice = 'Excelente alineación corporal. Mantén este ritmo y recuerda realizar una pausa activa cada 2 horas.';
    let borderColor = 'var(--color-safe)';

    if (risk.includes('HIGH') || risk.includes('CRITICAL') || reba >= 8) {
      state = 'critical';
      badgeText = 'RIESGO ALTO';
      title = 'Riesgo de Sobreesfuerzo Biomecánico';
      subtitle = `Inclinación de tronco detectada a ${trunk.toFixed(1)}°`;
      advice = data.pose_recommendation || 'Endereza la espalda de inmediato, acerca el objeto al cuerpo y dobla las rodillas al agacharte.';
      borderColor = 'var(--color-critical)';
    } else if (risk.includes('WARNING') || reba >= 4) {
      state = 'warning';
      badgeText = 'PRECAUCIÓN';
      title = 'Postura Forzada Leve';
      subtitle = `Ángulo articular en vigilancia (${trunk.toFixed(1)}°)`;
      advice = data.pose_recommendation || 'Corrige levemente la posición de la columna o ajusta la altura del puesto de trabajo.';
      borderColor = 'var(--color-warning)';
    }

    this.elHumanCard.style.borderLeftColor = borderColor;

    if (this.elHumanDot) {
      this.elHumanDot.className = `human-traffic-dot dot-${state}`;
    }
    if (this.elHumanBadge) {
      this.elHumanBadge.className = `badge badge-${state === 'critical' ? 'critical' : state}`;
      this.elHumanBadge.textContent = badgeText;
    }
    if (this.elHumanTitle) {
      this.elHumanTitle.textContent = title;
    }
    if (this.elHumanSubtitle) {
      this.elHumanSubtitle.textContent = subtitle;
    }
    if (this.elHumanAdvice) {
      this.elHumanAdvice.textContent = advice;
    }
  }

  applyRiskStyle(risk) {
    const riskClassMap = {
      'SAFE': 'safe',
      'WARNING': 'warning',
      'HIGH RISK': 'high-risk',
      'CRITICAL RISK': 'critical',
    };

    const targetClass = riskClassMap[risk] || 'safe';

    // Global Badge
    if (this.elGlobalRiskBadge) {
      this.elGlobalRiskBadge.className = `badge badge-${targetClass}`;
      this.elGlobalRiskBadge.innerHTML = `<span class="badge-dot"></span><span>${risk}</span>`;
    }

    // Card Left Accent Bar
    if (this.elStatusAccent) {
      this.elStatusAccent.className = `status-accent ${targetClass}`;
    }

    // Gauge Stroke Color
    if (this.elGaugePath) {
      const colorMap = {
        'safe': '#10B981',
        'warning': '#F59E0B',
        'high-risk': '#F97316',
        'critical': '#EF4444',
      };
      this.elGaugePath.style.stroke = colorMap[targetClass] || '#10B981';
    }
  }

  updateGauge(score, maxScore = 15) {
    if (!this.elGaugePath) return;
    // Semi-circle perimeter calculation: radius = 55, arc length ~ 172.8
    const totalLength = 172.8;
    const progress = Math.min(Math.max(score / maxScore, 0), 1);
    const offset = totalLength * (1 - progress);
    this.elGaugePath.style.strokeDashoffset = offset;
  }

  renderAuditTable(events) {
    if (!this.elAuditTableBody || !Array.isArray(events)) return;

    this.elAuditTableBody.innerHTML = '';
    events.forEach((ev) => {
      const tr = document.createElement('tr');
      const riskClass = (ev.risk_level || 'SAFE').toLowerCase().replace(/\s+/g, '-');
      const hasSnap = Boolean(ev.snapshot_path);

      let snapCell = '<span class="text-muted">-</span>';
      if (hasSnap) {
        snapCell = `
          <div class="table-snap-cell">
            <img src="${ev.snapshot_path}" alt="Evidencia" class="table-snap-thumb" title="Clic para ampliar foto">
            <button class="btn-view-evidence" title="Ver foto y diagnóstico">Ver Foto</button>
          </div>
        `;
      }

      tr.innerHTML = `
        <td class="mono">${ev.timestamp || 'N/A'}</td>
        <td class="mono">#${ev.frame_number || 0}</td>
        <td class="mono">${Number(ev.trunk_angle_deg || 0).toFixed(1)}°</td>
        <td class="mono">${Number(ev.knee_angle_deg || 0).toFixed(1)}°</td>
        <td class="mono">${Number(ev.l5s1_torque_nm || 0).toFixed(1)} Nm</td>
        <td class="mono">Score ${ev.reba_score || 1}</td>
        <td><span class="badge badge-${riskClass}">${ev.risk_level}</span></td>
        <td>
          <div class="table-reason-text">
            <strong>${ev.violation_reason || 'Conforme'}</strong>
            ${ev.explanation ? `<small class="table-explanation-snippet">${ev.explanation.split('|')[0]}</small>` : ''}
          </div>
        </td>
        <td>${snapCell}</td>
      `;

      if (hasSnap) {
        const thumb = tr.querySelector('.table-snap-thumb');
        const btn = tr.querySelector('.btn-view-evidence');
        const openHandler = () => this.openSnapshotModal(ev);
        if (thumb) thumb.addEventListener('click', openHandler);
        if (btn) btn.addEventListener('click', openHandler);
      }

      this.elAuditTableBody.appendChild(tr);
    });
  }
}
