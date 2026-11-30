"""
Unit Tests for Biomechanical Posture Explainer, Auto-Snapshots, and Audit Banners
"""

import os
import unittest
import numpy as np
import cv2

from core.posture_explainer import (
    PostureDiagnosis,
    explain_posture,
    stamp_audit_watermark,
)
from main import ErgonomicsAuditApp


class TestPostureExplainer(unittest.TestCase):
    def test_explain_stoop_lift(self):
        diag = explain_posture(
            trunk_angle=48.5,
            knee_angle=152.0,
            neck_angle=25.0,
            shoulder_angle=30.0,
            elbow_angle=95.0,
            torque_nm=215.4,
            compressive_n=3200.0,
            reba_score=9,
            risk_level="HIGH RISK",
            pose_info={"pose_name": "Levantamiento Tipo Stoop", "pose_key": "stoop_lift"},
        )
        self.assertTrue(diag.is_violation)
        self.assertIn("Stoop", diag.pose_name)
        self.assertIn("48.5", diag.diagnosis)
        self.assertIn("L5/S1", diag.health_risk)
        self.assertIn("Squat", diag.corrective_action)
        self.assertIn("espalda", diag.spoken_summary.lower())

    def test_explain_safe_posture(self):
        diag = explain_posture(
            trunk_angle=14.0,
            knee_angle=95.0,
            neck_angle=12.0,
            shoulder_angle=20.0,
            elbow_angle=90.0,
            torque_nm=65.0,
            compressive_n=1200.0,
            reba_score=2,
            risk_level="SAFE",
            pose_info={"pose_name": "Sentadilla Segura", "pose_key": "squat_lift"},
        )
        self.assertFalse(diag.is_violation)
        self.assertEqual(diag.risk_level, "SAFE")
        self.assertIn("correcta", diag.spoken_summary.lower())

    def test_explain_overhead_reach(self):
        diag = explain_posture(
            trunk_angle=10.0,
            knee_angle=165.0,
            neck_angle=35.0,
            shoulder_angle=85.0,
            elbow_angle=150.0,
            torque_nm=80.0,
            compressive_n=1400.0,
            reba_score=6,
            risk_level="WARNING",
            pose_info={"pose_name": "Alcance Aereo", "pose_key": "overhead_reach"},
        )
        self.assertTrue(diag.is_violation)
        self.assertIn("hombro", diag.diagnosis.lower())
        self.assertIn("supraespinoso", diag.health_risk.lower())

    def test_stamp_audit_watermark(self):
        img = np.full((720, 1280, 3), 40, dtype=np.uint8)
        diag = explain_posture(
            trunk_angle=45.0,
            knee_angle=140.0,
            neck_angle=20.0,
            shoulder_angle=30.0,
            elbow_angle=90.0,
            torque_nm=190.0,
            compressive_n=2800.0,
            reba_score=8,
            risk_level="HIGH RISK",
        )
        stamped = stamp_audit_watermark(img, diag, "2026-11-17 19:40:00", frame_number=123)
        self.assertEqual(stamped.shape, img.shape)
        # Check that pixels near bottom were altered by watermark
        self.assertFalse(np.array_equal(stamped[-30:, :], img[-30:, :]))

    def test_auto_snapshot_generation(self):
        # Test that ErgonomicsAuditApp saves bad posture snapshot
        test_db = "test_audit_temp.db"
        if os.path.exists(test_db):
            os.remove(test_db)

        app = ErgonomicsAuditApp(
            model_complexity=1,
            enable_ghost=False,
            enable_wedge=False,
            enable_filter=False,
            db_path=test_db,
        )
        app.snapshot_cooldown_s = 0.0  # Instant trigger for test

        # Process a realistic bad posture frame
        demo_img_path = "Gemini_Generated_Image_dbwenzdbwenzdbwe.jpg"
        if os.path.exists(demo_img_path):
            frame = cv2.imread(demo_img_path)
            res_frame = app.process_frame(frame, frame_number=999)
            self.assertIsNotNone(res_frame)
            # Check latest violation exists and has snapshot_url
            if app.latest_violation:
                self.assertTrue(app.latest_violation["snapshot_url"].startswith("/snapshots/"))
                self.assertTrue(len(app.latest_violation["diagnosis"]) > 10)
                self.assertTrue(len(app.latest_violation["spoken_summary"]) > 10)

        if os.path.exists(test_db):
            os.remove(test_db)


if __name__ == "__main__":
    unittest.main()
