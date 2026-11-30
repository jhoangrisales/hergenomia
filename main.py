"""
OSHA Worker Ergonomics & Compliance Engine - Main Application Runner
Processes live webcam, video streams, or static images with MediaPipe Pose,
computes biomechanical metrics (REBA, NIOSH, L5/S1 torque), and renders
high-fidelity AR HUD overlays matching the reference visualizer mockups.
"""

import argparse
import os
import sys
import time
import datetime
import sqlite3
from typing import Optional, Dict, List, Tuple, Union
import cv2
import numpy as np
import mediapipe as mp

# Ensure project root is in path
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from core.pose_detector import PoseDetector, LandmarkIndex
from core.kinematics import (
    calculate_trunk_inclination,
    calculate_knee_flexion,
    calculate_neck_flexion,
    calculate_elbow_flexion,
    calculate_shoulder_flexion,
    calculate_hip_flexion,
    calculate_reach_height,
    determine_side_profile,
    classify_worker_pose,
)
from core.spine_spline import compute_spine_spline, render_spine_spline
from core.ergonomics_engine import ErgonomicsEngine, RiskLevel
from core.ghost_avatar import GhostAvatarSynthesizer
from core.signal_filter import LandmarkTemporalFilter
from core.posture_explainer import (
    PostureDiagnosis,
    explain_posture,
    stamp_audit_watermark,
)

from visualizer.drawing_utils import (
    get_risk_color,
    put_text_clean,
    COLOR_SAFE,
    COLOR_WARNING,
    COLOR_HIGH_RISK,
    COLOR_CRITICAL,
    COLOR_CYAN,
    COLOR_GHOST,
)
from visualizer.angle_arcs import draw_angle_arc, draw_back_wedge
from visualizer.skeleton_painter import draw_skeleton, draw_spine_curve
from visualizer.hud_renderer import (
    draw_viewfinder_brackets,
    draw_metric_card,
    draw_ghost_avatar,
    draw_risk_badge,
    generate_ideal_posture,
)


class ErgonomicsAuditApp:
    def __init__(
        self,
        model_complexity: int = 2,
        enable_ghost: bool = True,
        enable_filter: bool = True,
        enable_wedge: bool = True,
        enable_brackets: bool = True,
        db_path: str = "warehouse_safety_audit.db",
    ):
        self.detector = PoseDetector(
            static_image_mode=False,
            model_complexity=model_complexity,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5,
        )
        self.ergonomics_engine = ErgonomicsEngine(
            worker_mass_kg=75.0,
            torso_length_m=0.55,
            torque_threshold_warning=150.0,
            torque_threshold_critical=250.0,
        )
        self.ghost_synthesizer = GhostAvatarSynthesizer()
        self.filter = LandmarkTemporalFilter(default_fps=30.0) if enable_filter else None
        try:
            self.hands_detector = mp.solutions.hands.Hands(
                static_image_mode=False,
                max_num_hands=2,
                min_detection_confidence=0.35,
                min_tracking_confidence=0.35,
            )
        except Exception:
            self.hands_detector = None
        self.enable_ghost = enable_ghost
        self.enable_wedge = enable_wedge
        self.enable_brackets = enable_brackets
        self.db_path = db_path
        self.latest_telemetry = {}

        # Automatic Bad Posture Snapshot Engine
        self.snapshots_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "snapshots")
        os.makedirs(self.snapshots_dir, exist_ok=True)
        self.last_snapshot_time = 0.0
        self.snapshot_cooldown_s = 3.5  # 3.5s cooldown debounce between auto snapshots
        self.last_violation_pose_key = ""
        self._last_risk_level = "SAFE"
        self.latest_violation = None

        self._init_database()

    def _init_database(self):
        if not self.db_path:
            return
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS ergonomics_audit_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                frame_number INTEGER,
                trunk_angle_deg REAL,
                knee_angle_deg REAL,
                neck_angle_deg REAL,
                l5s1_torque_nm REAL,
                reba_score INTEGER,
                risk_level TEXT,
                violation_reason TEXT,
                snapshot_path TEXT,
                explanation TEXT
            )
        """)
        # Safe migration for existing SQLite databases
        cur.execute("PRAGMA table_info(ergonomics_audit_events)")
        existing_cols = [c[1] for c in cur.fetchall()]
        if "snapshot_path" not in existing_cols:
            cur.execute("ALTER TABLE ergonomics_audit_events ADD COLUMN snapshot_path TEXT")
        if "explanation" not in existing_cols:
            cur.execute("ALTER TABLE ergonomics_audit_events ADD COLUMN explanation TEXT")
        conn.commit()
        conn.close()

    def log_event(
        self,
        frame_num: int,
        trunk: float,
        knee: float,
        neck: float,
        torque: float,
        reba: int,
        risk: str,
        reason: str,
        snapshot_path: str = "",
        explanation: str = "",
    ) -> Optional[int]:
        if not self.db_path:
            return None
        try:
            conn = sqlite3.connect(self.db_path)
            cur = conn.cursor()
            cur.execute("""
                INSERT INTO ergonomics_audit_events
                (frame_number, trunk_angle_deg, knee_angle_deg, neck_angle_deg, l5s1_torque_nm, reba_score, risk_level, violation_reason, snapshot_path, explanation)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                frame_num,
                round(trunk, 1),
                round(knee, 1),
                round(neck, 1),
                round(torque, 1),
                reba,
                risk,
                reason,
                snapshot_path,
                explanation,
            ))
            event_id = cur.lastrowid
            conn.commit()
            conn.close()
            return event_id
        except Exception as e:
            print(f"[!] Error logging audit event: {e}")
            return None

    def process_frame(self, frame_bgr: np.ndarray, frame_number: int = 1, timestamp_s: float = None) -> np.ndarray:
        if timestamp_s is None:
            timestamp_s = frame_number / 30.0

        output_frame = frame_bgr.copy()
        h, w = frame_bgr.shape[:2]

        # 1. Pose Detection with MediaPipe
        pose_res = self.detector.process_frame(frame_bgr)
        if not pose_res or not pose_res.detected:
            draw_viewfinder_brackets(output_frame, length=35)
            put_text_clean(output_frame, "SEARCHING FOR SUBJECT...", (w // 2 - 140, 60), font_scale=0.7, color=(0, 165, 255), font_thickness=2)
            return output_frame

        # 2. Temporal Smoothing
        if self.filter:
            smooth_2d, smooth_3d = self.filter.process(
                pose_res.landmarks_2d_pixels,
                pose_res.landmarks_3d_meters,
                timestamp=timestamp_s,
            )
        else:
            smooth_2d = pose_res.landmarks_2d_pixels
            smooth_3d = pose_res.landmarks_3d_meters

        # Landmark points
        left_shoulder = smooth_2d[LandmarkIndex.LEFT_SHOULDER]
        right_shoulder = smooth_2d[LandmarkIndex.RIGHT_SHOULDER]
        left_hip = smooth_2d[LandmarkIndex.LEFT_HIP]
        right_hip = smooth_2d[LandmarkIndex.RIGHT_HIP]
        left_knee = smooth_2d[LandmarkIndex.LEFT_KNEE]
        right_knee = smooth_2d[LandmarkIndex.RIGHT_KNEE]
        left_ankle = smooth_2d[LandmarkIndex.LEFT_ANKLE]
        right_ankle = smooth_2d[LandmarkIndex.RIGHT_ANKLE]
        left_wrist = smooth_2d[LandmarkIndex.LEFT_WRIST]
        right_wrist = smooth_2d[LandmarkIndex.RIGHT_WRIST]
        left_elbow = smooth_2d[LandmarkIndex.LEFT_ELBOW]
        right_elbow = smooth_2d[LandmarkIndex.RIGHT_ELBOW]
        nose = smooth_2d[LandmarkIndex.NOSE]

        mid_shoulder = ((left_shoulder[0] + right_shoulder[0]) / 2, (left_shoulder[1] + right_shoulder[1]) / 2)
        mid_hip = ((left_hip[0] + right_hip[0]) / 2, (left_hip[1] + right_hip[1]) / 2)

        # 3. Kinematics (Bilateral Full-Body Joints)
        side = determine_side_profile(smooth_2d, pose_res.visibilities)
        is_left = (side.lower() == "left")

        # Active / profile dominant joint references
        active_shoulder = left_shoulder if is_left else right_shoulder
        active_hip = left_hip if is_left else right_hip
        active_knee = left_knee if is_left else right_knee
        active_ankle = left_ankle if is_left else right_ankle
        active_wrist = left_wrist if is_left else right_wrist
        active_elbow = left_elbow if is_left else right_elbow

        # Bilateral Angles Computation
        trunk_angle = calculate_trunk_inclination(mid_hip, mid_shoulder)
        neck_angle = calculate_neck_flexion(mid_shoulder, nose)

        # Knees
        left_knee_angle = calculate_knee_flexion(left_hip, left_knee, left_ankle, interior=True)
        right_knee_angle = calculate_knee_flexion(right_hip, right_knee, right_ankle, interior=True)
        active_knee_angle = left_knee_angle if is_left else right_knee_angle
        knee_angle = active_knee_angle

        # Hips (Torso to Thigh)
        left_hip_angle = calculate_hip_flexion(left_shoulder, left_hip, left_knee, interior=True)
        right_hip_angle = calculate_hip_flexion(right_shoulder, right_hip, right_knee, interior=True)

        # Elbows
        left_elbow_angle = calculate_elbow_flexion(left_shoulder, left_elbow, left_wrist, interior=True)
        right_elbow_angle = calculate_elbow_flexion(right_shoulder, right_elbow, right_wrist, interior=True)
        active_elbow_angle = left_elbow_angle if is_left else right_elbow_angle
        elbow_angle = active_elbow_angle

        # Shoulders / Upper Arm Elevation
        left_shoulder_angle = calculate_shoulder_flexion(left_hip, left_shoulder, left_elbow)
        right_shoulder_angle = calculate_shoulder_flexion(right_hip, right_shoulder, right_elbow)
        active_shoulder_angle = left_shoulder_angle if is_left else right_shoulder_angle
        upper_arm_angle = active_shoulder_angle

        # Multi-Pose Postural Classification
        avg_knee = (left_knee_angle + right_knee_angle) / 2.0
        avg_hip = (left_hip_angle + right_hip_angle) / 2.0
        max_shoulder = max(left_shoulder_angle, right_shoulder_angle)
        avg_elbow = (left_elbow_angle + right_elbow_angle) / 2.0

        pose_info = classify_worker_pose(
            trunk_angle=trunk_angle,
            avg_knee_angle=avg_knee,
            avg_hip_angle=avg_hip,
            max_shoulder_elevation=max_shoulder,
            avg_elbow_angle=avg_elbow,
        )

        # 4. Ergonomics Assessment (REBA, NIOSH, L5/S1 Torque)
        ergo_res = self.ergonomics_engine.assess_frame(
            trunk_inclination_deg=trunk_angle,
            knee_flexion_deg=active_knee_angle,
            neck_flexion_deg=neck_angle,
            upper_arm_angle_deg=active_shoulder_angle,
            lower_arm_angle_deg=active_elbow_angle,
            load_kg=15.0,
        )

        risk_level_str = ergo_res.overall_risk_level.value
        risk_color = get_risk_color(risk_level_str)
        primary_violation = ergo_res.violation_reasons[0] if ergo_res.violation_reasons else pose_info["safety_verdict"]

        self.latest_telemetry = {
            "reba_score": ergo_res.reba.total_reba_score,
            "reba_action": f"Action Level {ergo_res.reba.action_level} ({risk_level_str})",
            "trunk_angle_deg": round(float(trunk_angle), 1),
            "knee_angle_deg": round(float(active_knee_angle), 1),
            "left_knee_angle_deg": round(float(left_knee_angle), 1),
            "right_knee_angle_deg": round(float(right_knee_angle), 1),
            "neck_angle_deg": round(float(neck_angle), 1),
            "elbow_angle_deg": round(float(active_elbow_angle), 1),
            "left_elbow_angle_deg": round(float(left_elbow_angle), 1),
            "right_elbow_angle_deg": round(float(right_elbow_angle), 1),
            "shoulder_angle_deg": round(float(active_shoulder_angle), 1),
            "left_shoulder_angle_deg": round(float(left_shoulder_angle), 1),
            "right_shoulder_angle_deg": round(float(right_shoulder_angle), 1),
            "left_hip_angle_deg": round(float(left_hip_angle), 1),
            "right_hip_angle_deg": round(float(right_hip_angle), 1),
            "l5s1_torque_nm": round(float(ergo_res.torque.total_l5s1_torque_nm), 1),
            "compressive_load_n": round(float(ergo_res.torque.compression_force_n), 0),
            "risk_level": risk_level_str,
            "violation_reason": primary_violation,
            "pose_name": pose_info["pose_name"],
            "pose_verdict": pose_info["safety_verdict"],
            "pose_recommendation": pose_info["recommendation"],
            "target_guidance": pose_info["target_guidance"],
        }

        # Worker dictionary for visualizer
        worker_dict = {
            "nose": nose,
            "left_eye": smooth_2d[LandmarkIndex.LEFT_EYE],
            "right_eye": smooth_2d[LandmarkIndex.RIGHT_EYE],
            "left_ear": smooth_2d[LandmarkIndex.LEFT_EAR],
            "right_ear": smooth_2d[LandmarkIndex.RIGHT_EAR],
            "left_shoulder": left_shoulder,
            "right_shoulder": right_shoulder,
            "left_elbow": left_elbow,
            "right_elbow": right_elbow,
            "left_wrist": left_wrist,
            "right_wrist": right_wrist,
            "left_hip": left_hip,
            "right_hip": right_hip,
            "left_knee": left_knee,
            "right_knee": right_knee,
            "left_ankle": left_ankle,
            "right_ankle": right_ankle,
        }

        # 5. Ideal Posture (Ghost Avatar Benchmark)
        if self.enable_ghost:
            # Shift ghost slightly in direction opposite to load
            shift_x = 130.0 if is_left else -130.0
            ghost_kpts = generate_ideal_posture(worker_dict, offset_x=shift_x)
            draw_ghost_avatar(output_frame, ghost_kpts, color=COLOR_GHOST, alpha=0.45)

        # 6. Spine Spline Curvature & Stress Gradient
        try:
            cervical_base = (mid_shoulder[0] + 0.15 * (nose[0] - mid_shoulder[0]),
                             mid_shoulder[1] + 0.15 * (nose[1] - mid_shoulder[1]))
            thoracic_mid = ((cervical_base[0] + mid_hip[0]) / 2, (cervical_base[1] + mid_hip[1]) / 2)
            spine_res = compute_spine_spline(cervical_base, thoracic_mid, mid_hip, num_points=60)
            render_spine_spline(output_frame, spine_res)
        except Exception:
            # Fallback to visualizer spine curve
            draw_spine_curve(
                output_frame,
                {"hip": active_hip, "shoulder": active_shoulder, "stress": min(1.0, trunk_angle / 75.0)},
                accent_label="Thoracic Curve",
            )

        # 7. Angle Arcs & Translucent Wedges (Multi-Joint Bilateral Rendering)
        # Large back wedge as in Reference Image 2
        if self.enable_wedge and trunk_angle > 12.0:
            draw_back_wedge(
                output_frame,
                hip=mid_hip,
                shoulder=mid_shoulder,
                angle_deg=trunk_angle,
                color=(0, 255, 200),
                alpha=0.28,
            )

        # Trunk angle arc at hip
        draw_angle_arc(
            output_frame,
            vertex=active_hip,
            pt1=active_shoulder,
            pt2=(active_hip[0], active_hip[1] - 80),
            angle_deg=trunk_angle,
            label="Trunk",
            color=(0, 255, 200),
            radius=40,
            filled_wedge=False,
        )

        # Knees: Bilateral rendering with dynamic risk color
        l_knee_color = (0, 255, 128) if left_knee_angle > 135 else ((0, 255, 255) if left_knee_angle >= 80 else (0, 165, 255))
        r_knee_color = (0, 255, 128) if right_knee_angle > 135 else ((0, 255, 255) if right_knee_angle >= 80 else (0, 165, 255))

        draw_angle_arc(
            output_frame,
            vertex=left_knee,
            pt1=left_hip,
            pt2=left_ankle,
            angle_deg=left_knee_angle,
            label="Knee L",
            color=l_knee_color,
            radius=44,
            filled_wedge=True,
            wedge_alpha=0.22,
        )

        draw_angle_arc(
            output_frame,
            vertex=right_knee,
            pt1=right_hip,
            pt2=right_ankle,
            angle_deg=right_knee_angle,
            label="Knee R",
            color=r_knee_color,
            radius=44,
            filled_wedge=True,
            wedge_alpha=0.22,
        )

        # Elbows: Bilateral flexion arcs
        draw_angle_arc(
            output_frame,
            vertex=left_elbow,
            pt1=left_shoulder,
            pt2=left_wrist,
            angle_deg=left_elbow_angle,
            label="Elbow L",
            color=(255, 180, 0),
            radius=34,
            filled_wedge=False,
        )

        draw_angle_arc(
            output_frame,
            vertex=right_elbow,
            pt1=right_shoulder,
            pt2=right_wrist,
            angle_deg=right_elbow_angle,
            label="Elbow R",
            color=(255, 140, 0),
            radius=34,
            filled_wedge=False,
        )

        # Shoulders: Upper arm elevation arcs
        if left_shoulder_angle > 20.0:
            sh_color = (0, 255, 128) if left_shoulder_angle < 45 else ((0, 180, 255) if left_shoulder_angle < 80 else (0, 0, 255))
            draw_angle_arc(
                output_frame,
                vertex=left_shoulder,
                pt1=left_hip,
                pt2=left_elbow,
                angle_deg=left_shoulder_angle,
                label="Shoulder L",
                color=sh_color,
                radius=38,
                filled_wedge=False,
            )

        if right_shoulder_angle > 20.0:
            sh_color = (0, 255, 128) if right_shoulder_angle < 45 else ((0, 180, 255) if right_shoulder_angle < 80 else (0, 0, 255))
            draw_angle_arc(
                output_frame,
                vertex=right_shoulder,
                pt1=right_hip,
                pt2=right_elbow,
                angle_deg=right_shoulder_angle,
                label="Shoulder R",
                color=sh_color,
                radius=38,
                filled_wedge=False,
            )

        # 7b. Real-time Multi-Hand Landmark Tracking (All 21 knuckles & finger joints)
        detected_hands = {}
        if getattr(self, "hands_detector", None) is not None:
            try:
                rgb_frame = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
                hands_res = self.hands_detector.process(rgb_frame)
                if hands_res and hands_res.multi_hand_landmarks:
                    for h_idx, hand_lms in enumerate(hands_res.multi_hand_landmarks):
                        kpts_21 = np.zeros((21, 2), dtype=np.float32)
                        for i_lm, lm in enumerate(hand_lms.landmark):
                            kpts_21[i_lm] = [lm.x * w, lm.y * h]

                        # Proximity matching to left or right wrist
                        dist_l = float(np.linalg.norm(kpts_21[0] - left_wrist))
                        dist_r = float(np.linalg.norm(kpts_21[0] - right_wrist))
                        target_side = "left" if dist_l <= dist_r else "right"
                        detected_hands[target_side] = kpts_21
            except Exception:
                pass

        # 8. Augmented Reality Skeleton (Head-down, articulated hands with all knuckles)
        draw_skeleton(
            output_frame,
            landmarks_2d=worker_dict,
            risk_color=risk_color,
            draw_hands=True,
            draw_face=False,
            detected_hands=detected_hands,
        )

        # 9. Viewfinder Brackets
        if self.enable_brackets:
            draw_viewfinder_brackets(output_frame, length=35)

        # 10. Top Header Risk Badge
        draw_risk_badge(
            output_frame,
            x=30,
            y=30,
            risk_level=risk_level_str,
            violation_msg=primary_violation,
        )

        # 11. Real-time Telemetry Metric Card (Top Right)
        telemetry = {
            "Detected Posture": pose_info["pose_name"],
            "Postural REBA Score": f"{ergo_res.reba.total_reba_score} (Level {ergo_res.reba.action_level})",
            "Trunk Inclination": f"{trunk_angle:.1f}\u00b0 (Limit: 20\u00b0)",
            "Knee Flexion (L/R)": f"L: {left_knee_angle:.0f}\u00b0 | R: {right_knee_angle:.0f}\u00b0",
            "Elbow Flexion (L/R)": f"L: {left_elbow_angle:.0f}\u00b0 | R: {right_elbow_angle:.0f}\u00b0",
            "L5/S1 Spinal Torque": f"{ergo_res.torque.total_l5s1_torque_nm:.1f} Nm (Warn: 150)",
            "Spinal Compressive Load": f"{ergo_res.torque.compression_force_n:,.0f} N (NIOSH Max: 3400)",
            "Safety Verdict": pose_info["safety_verdict"],
        }

        card_width = 390
        draw_metric_card(
            output_frame,
            x=w - card_width - 30,
            y=70,
            title="REAL-TIME BIOMECHANICS",
            value_dict=telemetry,
            status_color=risk_color,
            width=card_width,
        )

        # 12. Ideal Posture Target Card (Bottom Left)
        if self.enable_ghost:
            ghost_card = {
                "Benchmark": "Ghost Avatar v2.4 (Squat)",
                "Optimal Trunk Angle": "18.0\u00b0 (Upright)",
                "Target Knee Flexion": "95.0\u00b0 (Squat Lift)",
                "Projected Torque": "82.4 Nm",
                "Projected Status": "SAFE / OSHA COMPLIANT",
            }
            draw_metric_card(
                output_frame,
                x=30,
                y=h - 220,
                title="IDEAL POSTURE TARGET",
                value_dict=ghost_card,
                status_color=COLOR_SAFE,
                width=320,
            )

        # 13. Biomechanical Diagnosis & Automatic Photo Capture on Bad Posture
        diagnosis_res = explain_posture(
            trunk_angle=trunk_angle,
            knee_angle=active_knee_angle,
            neck_angle=neck_angle,
            shoulder_angle=active_shoulder_angle,
            elbow_angle=active_elbow_angle,
            torque_nm=ergo_res.torque.total_l5s1_torque_nm,
            compressive_n=ergo_res.torque.compression_force_n,
            reba_score=ergo_res.reba.total_reba_score,
            risk_level=risk_level_str,
            pose_info=pose_info,
            primary_violation=primary_violation,
        )

        self.latest_telemetry["diagnosis"] = diagnosis_res.to_dict()

        if diagnosis_res.is_violation:
            now_time = time.time()
            time_since_last = now_time - getattr(self, "last_snapshot_time", 0.0)
            pose_key = pose_info.get("pose_key", "")
            new_pose = (pose_key != getattr(self, "last_violation_pose_key", ""))
            escalated = (risk_level_str == "CRITICAL RISK" and getattr(self, "_last_risk_level", "") != "CRITICAL RISK")

            # Trigger automatic photo if cooldown expired or new distinct violation occurred
            if time_since_last >= getattr(self, "snapshot_cooldown_s", 3.5) or (new_pose and time_since_last >= 1.5) or escalated:
                self.last_snapshot_time = now_time
                self.last_violation_pose_key = pose_key
                self._last_risk_level = risk_level_str

                # Generate unique snapshot filename and save photo
                now_dt = datetime.datetime.now()
                snap_filename = f"postura_incorrecta_{now_dt.strftime('%Y%m%d_%H%M%S')}_{frame_number}.jpg"
                snap_filepath = os.path.join(self.snapshots_dir, snap_filename)
                snap_web_url = f"/snapshots/{snap_filename}"

                # Stamp high-contrast AR audit banner on snapshot
                stamped_img = stamp_audit_watermark(
                    output_frame,
                    diagnosis=diagnosis_res,
                    timestamp_str=now_dt.strftime("%Y-%m-%d %H:%M:%S"),
                    frame_number=frame_number,
                )

                try:
                    cv2.imwrite(snap_filepath, stamped_img, [cv2.IMWRITE_JPEG_QUALITY, 90])
                except Exception as err:
                    print(f"[!] Warning saving snapshot: {err}")

                explanation_text = f"{diagnosis_res.diagnosis} | Riesgo: {diagnosis_res.health_risk} | Corrección: {diagnosis_res.corrective_action}"

                event_id = self.log_event(
                    frame_num=frame_number,
                    trunk=trunk_angle,
                    knee=active_knee_angle,
                    neck=neck_angle,
                    torque=ergo_res.torque.total_l5s1_torque_nm,
                    reba=ergo_res.reba.total_reba_score,
                    risk=risk_level_str,
                    reason=diagnosis_res.violation_reason,
                    snapshot_path=snap_web_url,
                    explanation=explanation_text,
                )

                self.latest_violation = {
                    "id": event_id or int(now_time),
                    "timestamp": now_dt.strftime("%Y-%m-%d %H:%M:%S"),
                    "frame_number": frame_number,
                    "risk_level": risk_level_str,
                    "pose_name": diagnosis_res.pose_name,
                    "violation_reason": diagnosis_res.violation_reason,
                    "diagnosis": diagnosis_res.diagnosis,
                    "health_risk": diagnosis_res.health_risk,
                    "corrective_action": diagnosis_res.corrective_action,
                    "spoken_summary": diagnosis_res.spoken_summary,
                    "snapshot_url": snap_web_url,
                    "trunk_angle": round(float(trunk_angle), 1),
                    "knee_angle": round(float(active_knee_angle), 1),
                    "torque_nm": round(float(ergo_res.torque.total_l5s1_torque_nm), 1),
                    "reba_score": ergo_res.reba.total_reba_score,
                    "has_new_alert": True,
                }
                print(f"[+] Foto automatica capturada: {snap_filename} -> {diagnosis_res.spoken_summary}")

        if getattr(self, "latest_violation", None):
            self.latest_telemetry["latest_violation"] = self.latest_violation

        return output_frame


def main():
    parser = argparse.ArgumentParser(description="OSHA Ergonomics Engine with MediaPipe & OpenCV AR HUD")
    parser.add_argument("--source", type=str, default="Gemini_Generated_Image_dbwenzdbwenzdbwe.jpg",
                        help="Input video path, image path, or camera index (e.g., '0')")
    parser.add_argument("--output", type=str, default="", help="Path to save output video or image")
    parser.add_argument("--no-ghost", action="store_true", help="Disable Ideal Posture Ghost Avatar")
    parser.add_argument("--no-wedge", action="store_true", help="Disable translucent back angle wedge")
    parser.add_argument("--no-filter", action="store_true", help="Disable One-Euro jitter filter")
    parser.add_argument("--db", type=str, default="warehouse_safety_audit.db", help="SQLite audit DB path")
    parser.add_argument("--no-mirror", action="store_true", help="Disable horizontal mirroring on webcam capture")
    parser.add_argument("--benchmark", action="store_true", help="Print FPS metrics")
    args = parser.parse_args()

    app = ErgonomicsAuditApp(
        model_complexity=2,
        enable_ghost=not args.no_ghost,
        enable_wedge=not args.no_wedge,
        enable_filter=not args.no_filter,
        db_path=args.db,
    )

    source = args.source
    is_cam = source.isdigit()
    is_image = source.lower().endswith((".jpg", ".jpeg", ".png", ".bmp", ".webp"))

    if is_image:
        print(f"[*] Processing static image: {source}")
        frame = cv2.imread(source)
        if frame is None:
            print(f"[!] Error: Could not read image at {source}")
            sys.exit(1)

        t0 = time.time()
        rendered = app.process_frame(frame, frame_number=1)
        elapsed = time.time() - t0
        print(f"[+] Processed in {elapsed * 1000:.1f} ms ({1.0 / max(elapsed, 0.0001):.1f} FPS)")

        out_path = args.output if args.output else f"audit_{os.path.basename(source)}"
        cv2.imwrite(out_path, rendered)
        print(f"[+] Output audit image saved to: {out_path}")

    else:
        cam_idx = int(source) if is_cam else source
        cap = cv2.VideoCapture(cam_idx)
        if not cap.isOpened():
            print(f"[!] Error: Unable to open video source: {source}")
            sys.exit(1)

        fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
        w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

        writer = None
        if args.output:
            fourcc = cv2.VideoWriter_fourcc(*"mp4v")
            writer = cv2.VideoWriter(args.output, fourcc, fps, (w, h))
            print(f"[*] Recording output to: {args.output} ({w}x{h} @ {fps:.1f} FPS)")

        frame_idx = 0
        t_start = time.time()

        try:
            while cap.isOpened():
                ret, frame = cap.read()
                if not ret:
                    break

                # Mirror horizontal orientation for natural web camera interaction
                if is_cam and not args.no_mirror:
                    frame = cv2.flip(frame, 1)

                frame_idx += 1
                t_frame_start = time.time()
                rendered = app.process_frame(frame, frame_number=frame_idx, timestamp_s=frame_idx / fps)

                if writer:
                    writer.write(rendered)

                if is_cam:
                    cv2.imshow("OSHA Compliance Engine - MediaPipe AR HUD", rendered)
                    if cv2.waitKey(1) & 0xFF == ord('q'):
                        break

                if args.benchmark and frame_idx % 30 == 0:
                    fps_real = frame_idx / (time.time() - t_start)
                    print(f"[*] Frame {frame_idx}/{total_frames} | Effective FPS: {fps_real:.1f}")

        except KeyboardInterrupt:
            print("\n[*] Interrupted by user.")
        finally:
            cap.release()
            if writer:
                writer.release()
            cv2.destroyAllWindows()
            total_time = time.time() - t_start
            print(f"[+] Processing complete. {frame_idx} frames in {total_time:.1f}s ({frame_idx / max(total_time, 0.001):.1f} FPS)")


if __name__ == "__main__":
    main()
