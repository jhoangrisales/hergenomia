"""
OSHA Ergonomics Engine - Biomechanical Posture Explainer & Diagnostic Module
=============================================================================
Provides natural language biomechanical explanations in Spanish explaining:
1. Por qué estuvo mal la postura (diagnóstico biomecánico exacto).
2. Consecuencias clínicas / riesgo de lesión del trabajador (L5/S1, cervical, meniscos, manguito rotador).
3. Recomendaciones ergonómicas inmediatas para corregir la postura.
4. Resumen auditivo optimizado para síntesis de voz (Text-to-Speech).
5. Estampado de marcas de agua y evidencia pericial sobre fotos capturadas.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Optional, Tuple
import datetime
import cv2
import numpy as np


@dataclass
class PostureDiagnosis:
    """Encapsulates structured ergonomic diagnosis and natural language explanations."""
    is_violation: bool
    pose_name: str
    risk_level: str
    violation_reason: str
    diagnosis: str
    health_risk: str
    corrective_action: str
    spoken_summary: str

    def to_dict(self) -> Dict[str, str]:
        return {
            "is_violation": self.is_violation,
            "pose_name": self.pose_name,
            "risk_level": self.risk_level,
            "violation_reason": self.violation_reason,
            "diagnosis": self.diagnosis,
            "health_risk": self.health_risk,
            "corrective_action": self.corrective_action,
            "spoken_summary": self.spoken_summary,
        }


def explain_posture(
    trunk_angle: float,
    knee_angle: float,
    neck_angle: float,
    shoulder_angle: float,
    elbow_angle: float,
    torque_nm: float,
    compressive_n: float,
    reba_score: int,
    risk_level: str,
    pose_info: Optional[Dict[str, str]] = None,
    primary_violation: Optional[str] = None,
) -> PostureDiagnosis:
    """
    Analyzes biomechanical parameters and generates an exhaustive explanation
    in Spanish explaining why the posture is unsafe and how to correct it.
    """
    pose_name = pose_info.get("pose_name", "Postura Operativa") if pose_info else "Postura Operativa"
    pose_key = pose_info.get("pose_key", "") if pose_info else ""
    verdict = pose_info.get("safety_verdict", "") if pose_info else ""
    violation = primary_violation or verdict or "Desviación Postural Ergonómica"

    # Normalize values for formatting
    t_trunk = round(float(trunk_angle), 1)
    t_knee = round(float(knee_angle), 1)
    t_neck = round(float(neck_angle), 1)
    t_sh = round(float(shoulder_angle), 1)
    t_torque = round(float(torque_nm), 1)
    t_comp = round(float(compressive_n), 0)

    # Determine if posture represents an unsafe violation
    is_bad = (
        risk_level in ["WARNING", "HIGH RISK", "CRITICAL RISK"]
        or t_trunk >= 20.0
        or t_knee < 75.0
        or (t_trunk >= 30.0 and t_knee >= 135.0)
        or t_sh > 75.0
        or t_torque >= 150.0
        or reba_score >= 4
    )

    if not is_bad:
        return PostureDiagnosis(
            is_violation=False,
            pose_name=pose_name,
            risk_level="SAFE",
            violation_reason="Postura Conforme a Norma OSHA",
            diagnosis=f"La columna está alineada en ángulo seguro ({t_trunk}° <= 20°) con flexión articular fisiológica.",
            health_risk="Sin sobrecarga discal significativa en L5/S1. Tensión muscular dentro de los límites fisiológicos seguros.",
            corrective_action="Excelente postura. Mantenga la espalda erguida y la carga siempre próxima al cuerpo.",
            spoken_summary="Postura correcta y segura. Continúa manteniendo la espalda recta.",
        )

    # 1. Caso Crítico: Levantamiento Tipo Stoop (Flexión lumbar severa con piernas rígidas)
    if (t_trunk >= 30.0 and t_knee >= 135.0) or pose_key == "stoop_lift":
        return PostureDiagnosis(
            is_violation=True,
            pose_name="Levantamiento Tipo Stoop (Flexión Lumbar Peligrosa)",
            risk_level="CRITICAL RISK" if t_trunk >= 40.0 else "HIGH RISK",
            violation_reason="Flexión Lumbar Peligrosa (Stoop)",
            diagnosis=(
                f"La espalda está peligrosamente encorvada a {t_trunk}° (el límite de seguridad es 20.0°) "
                f"mientras que las rodillas se mantienen casi rectas y rígidas a {t_knee}°."
            ),
            health_risk=(
                f"Genera un torque crítico de {t_torque} Nm y una compresión discal de {t_comp:,.0f} N "
                f"en la charnela lumbosacra L5/S1. Riesgo severo de desgarro discal, hernia lumbar o lumbago agudo."
            ),
            corrective_action=(
                "Flexione las rodillas a 90°-100° en posición de sentadilla (Squat Lift), "
                "mantenga el pecho erguido y levante el peso con la fuerza de piernas y glúteos, nunca con la espalda."
            ),
            spoken_summary=(
                "Oye, cuidado con la espalda. La estás doblando demasiado al levantar. "
                "Dobla las rodillas y mantén la espalda derecha, como si te sentaras en una silla."
            ),
        )

    # 2. Caso: Inclinación Anterior Excesiva del Tronco (> 20°)
    if t_trunk >= 20.0:
        sev = "severa" if t_trunk >= 45.0 else ("pronunciada" if t_trunk >= 30.0 else "moderada")
        return PostureDiagnosis(
            is_violation=True,
            pose_name="Inclinación Excesiva del Tronco",
            risk_level="CRITICAL RISK" if t_trunk >= 50.0 else ("HIGH RISK" if t_trunk >= 30.0 else "WARNING"),
            violation_reason=f"Inclinación de Tronco ({t_trunk}° > 20°)",
            diagnosis=(
                f"Inclinación anterior {sev} del tronco a {t_trunk}°, superando el límite seguro de 20.0° "
                "establecido por las normas de ergonomía ISO 11228-1 y OSHA."
            ),
            health_risk=(
                f"Sobrecarga continua en los músculos erectores espinales con un torque lumbar de {t_torque} Nm. "
                "Produce fatiga prematura, contracturas paravertebrales y desgaste acelerado de discos vertebrales."
            ),
            corrective_action=(
                "Enderece la columna hacia la vertical (meta: < 20°). "
                "Si está sentado, apóyese contra el respaldo; si está de pie, acerque su centro de gravedad a la tarea."
            ),
            spoken_summary=(
                "Para un momento. Tienes la espalda muy inclinada hacia adelante. "
                "Enderézate, saca el pecho y lleva los hombros hacia atrás."
            ),
        )

    # 3. Caso: Alcance Aéreo / Hombro Elevado (> 75°)
    if t_sh > 75.0 or pose_key == "overhead_reach":
        return PostureDiagnosis(
            is_violation=True,
            pose_name="Alcance Aéreo Forzado (Overhead Reach)",
            risk_level="HIGH RISK",
            violation_reason=f"Elevación de Hombro ({t_sh}° > 60°)",
            diagnosis=(
                f"Elevación forzada de los brazos a {t_sh}°, superando el umbral ergonómico seguro de 60.0° "
                "por encima de la línea del hombro."
            ),
            health_risk=(
                "Pinzamiento subacromial del tendón del músculo supraespinoso (manguito rotador), "
                "inflamación de la bursa subdeltoidea y tensión severa en cuello y trapecios."
            ),
            corrective_action=(
                "Utilice una escalerilla o reduzca la altura del estante o superficie de trabajo "
                "para que las manos operen siempre por debajo de la altura de los ojos."
            ),
            spoken_summary=(
                "Cuidado, tienes los brazos muy arriba. "
                "Baja la altura de trabajo o usa un escalón para no forzar los hombros."
            ),
        )

    # 4. Caso: Sentadilla con Hiperflexión de Rodillas (< 75°)
    if t_knee < 75.0 or pose_key == "deep_squat":
        return PostureDiagnosis(
            is_violation=True,
            pose_name="Hiperflexión de Rodilla (Deep Squat)",
            risk_level="WARNING",
            violation_reason=f"Hiperflexión de Rodilla ({t_knee}° < 75°)",
            diagnosis=(
                f"Flexión de rodilla a {t_knee}°, descendiendo por debajo del ángulo fisiológico seguro (80°-100°)."
            ),
            health_risk=(
                "Compresión patelofemoral excesiva y tensión mecánica extrema sobre los cuernos posteriores de los meniscos "
                "y el ligamento cruzado anterior."
            ),
            corrective_action=(
                "Limite el descenso de la cadera al plano horizontal de los muslos (90°). "
                "No descienda en cuclillas profundas sostenidas sin soporte externo."
            ),
            spoken_summary=(
                "Cuidado con las rodillas. Estás agachado demasiado. "
                "No bajes tanto, para proteger tus rodillas."
            ),
        )

    # 5. Caso: Alcance Distal con Brazos Extendidos
    if (t_sh > 40.0 and elbow_angle > 140.0) or pose_key == "extended_reach":
        return PostureDiagnosis(
            is_violation=True,
            pose_name="Alcance Distal Forzado (Brazo de Palanca Largo)",
            risk_level="WARNING",
            violation_reason="Carga Alejada del Cuerpo",
            diagnosis=(
                f"Manipulación de carga con los brazos totalmente estirados a gran distancia del tronco."
            ),
            health_risk=(
                f"El brazo de palanca horizontal incrementa el torque en L5/S1 a {t_torque} Nm, "
                "multiplicando el esfuerzo muscular en hombros y espalda baja."
            ),
            corrective_action=(
                "Acerque la carga directamente hacia el pecho o abdomen antes de levantarla o sostenerla."
            ),
            spoken_summary=(
                "Oye, acerca ese objeto a tu cuerpo. "
                "Con los brazos tan estirados le estás cargando mucho peso a la espalda."
            ),
        )

    # 6. Caso: Flexión Cervical Excesiva (Cuello > 30°)
    if t_neck > 30.0:
        return PostureDiagnosis(
            is_violation=True,
            pose_name="Flexión Cervical Excesiva (Cuello Caído)",
            risk_level="WARNING",
            violation_reason=f"Flexión de Cuello ({t_neck}° > 20°)",
            diagnosis=(
                f"La cabeza está inclinada hacia adelante a {t_neck}°, superando el límite neutro de 20.0°."
            ),
            health_risk=(
                "El peso biomecánico aparente de la cabeza sobre la columna cervical aumenta a más de 18 kg, "
                "provocando contracturas trapeciales y cefalea tensional."
            ),
            corrective_action=(
                "Ajuste la altura de la pantalla o ángulo de visión para mirar al frente sin flexionar el cuello."
            ),
            spoken_summary=(
                "Levanta la cabeza. Llevas el cuello muy agachado y eso cansa mucho. "
                "Sube la pantalla o lo que estés mirando para quedar derecho."
            ),
        )

    # 7. Caso General de Alto Riesgo o REBA Elevado
    return PostureDiagnosis(
        is_violation=True,
        pose_name=pose_name,
        risk_level=risk_level,
        violation_reason=violation,
        diagnosis=(
            f"Desviación postural múltiple detectada con Score REBA de {reba_score} y torque lumbar de {t_torque} Nm."
        ),
        health_risk=(
            "Sobrecarga musculoesquelética acumulada con riesgo de lesión en columna lumbar y articulaciones."
        ),
        corrective_action=(
            "Reajuste la postura a posición erguida neutral, descanse los brazos y acerque la carga al eje corporal."
        ),
        spoken_summary=(
            "Ojo con la postura. Algo no está bien ahorita. "
            "Párate derecho, relaja los hombros y descansa un momento si puedes."
        ),
    )


def stamp_audit_watermark(
    frame: np.ndarray,
    diagnosis: PostureDiagnosis,
    timestamp_str: str,
    frame_number: int,
) -> np.ndarray:
    """
    Renders an official, high-contrast AR audit banner onto a snapshot copy,
    making the image completely self-explanatory as legal/safety compliance evidence.
    """
    out = frame.copy()
    h, w = out.shape[:2]

    # Banner dimensions at bottom of snapshot
    banner_height = 86
    y_start = max(0, h - banner_height)

    # Semi-transparent dark background for the banner
    sub_rect = out[y_start:h, 0:w]
    dark_overlay = np.zeros_like(sub_rect)
    dark_overlay[:] = (12, 16, 26)  # Deep cyber slate
    cv2.addWeighted(dark_overlay, 0.88, sub_rect, 0.12, 0.0, dst=sub_rect)

    # Top accent line on banner (Amber for warning, Crimson for high/critical)
    accent_color = (0, 70, 240) if "CRITICAL" in diagnosis.risk_level else ((0, 165, 255) if "HIGH" in diagnosis.risk_level else (0, 215, 255))
    cv2.line(out, (0, y_start), (w, y_start), accent_color, 2, cv2.LINE_AA)

    # Line 1: Header / Risk Level Badge / Timestamp
    font = cv2.FONT_HERSHEY_SIMPLEX
    header_text = f"CAPTURA AUTOMATICA POR POSTURA INCORRECTA | {diagnosis.risk_level} | FRAME #{frame_number}"
    time_text = timestamp_str

    cv2.putText(out, header_text, (20, y_start + 22), font, 0.52, (255, 255, 255), 1, cv2.LINE_AA)
    cv2.putText(out, time_text, (w - 220, y_start + 22), font, 0.48, (148, 163, 184), 1, cv2.LINE_AA)

    # Line 2: MOTIVO / DIAGNÓSTICO
    diag_text = f"MOTIVO: {diagnosis.diagnosis}"
    if len(diag_text) > 130:
        diag_text = diag_text[:127] + "..."
    cv2.putText(out, diag_text, (20, y_start + 48), font, 0.45, (56, 189, 248), 1, cv2.LINE_AA)

    # Line 3: CORRECCIÓN RECOMENDADA
    corr_text = f"CORRECCION: {diagnosis.corrective_action}"
    if len(corr_text) > 130:
        corr_text = corr_text[:127] + "..."
    cv2.putText(out, corr_text, (20, y_start + 72), font, 0.43, (52, 211, 153), 1, cv2.LINE_AA)

    return out
