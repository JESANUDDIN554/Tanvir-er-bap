"""Itraji Cliper - face-tracked 9:16 reframe.

Uses YuNet (OpenCV DNN, bundled ONNX model - no download needed) to find
faces in sampled frames, then builds a smoothed crop trajectory so the
9:16 window follows the speaker instead of sitting on a dumb center crop.

Falls back to OpenCV Haar cascade (bundled with opencv-python) and finally
to plain center crop if nothing is available. All code is original,
written for this project.
"""

import math
import os

import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(BASE_DIR, "models", "face_yunet.onnx")


class FaceTracker:
    """Detects faces; returns the x-center of the most prominent face."""

    def __init__(self):
        self.backend = "none"
        self.init_error = None  # why no backend, when none loaded
        self._det = None
        self._haar = None
        self._cv2 = None
        try:
            import cv2
            self._cv2 = cv2
        except Exception:  # noqa: BLE001 - cv2 missing, no tracking
            return
        # YuNet first, Haar as a REAL fallback: the two used to share
        # one try, so a corrupt/mismatched bundled YuNet model made
        # the except poison _cv2 itself and every render silently
        # centre-cropped even though cv2 and Haar were perfectly fine.
        if os.path.exists(MODEL_PATH):
            try:
                self._det = cv2.FaceDetectorYN.create(
                    MODEL_PATH, "", (320, 320), 0.55, 0.3, 5000)
                self.backend = "yunet"
                return
            except Exception as e:  # noqa: BLE001 - fall to Haar
                self._det = None
                self.init_error = f"yunet: {e}"
        # NOTE: OpenCV 5 REMOVED CascadeClassifier and the bundled
        # haarcascade data, so on cv2 >= 5 this fallback does not
        # exist and a YuNet failure lands on the designed final
        # fallback (centre crop). The getattr keeps that honest -
        # no pretending a dead API is a live safety net.
        cascade_cls = getattr(cv2, "CascadeClassifier", None)
        if cascade_cls is None:
            return
        try:
            cascade = os.path.join(
                cv2.data.haarcascades,
                "haarcascade_frontalface_default.xml")
            if os.path.exists(cascade):
                self._haar = cascade_cls(cascade)
                if self._haar is not None and not self._haar.empty():
                    self.backend = "haar"
        except Exception:  # noqa: BLE001 - no backend available
            self._haar = None

    def detect_faces(self, frame_bgr):
        """Return list of (cx, area) for all detected faces."""
        if self._cv2 is None:
            return []
        h, w = frame_bgr.shape[:2]
        try:
            if self.backend == "yunet":
                self._det.setInputSize((w, h))
                _, faces = self._det.detect(frame_bgr)
                if faces is None:
                    return []
                return [(float(f[0]) + float(f[2]) / 2.0,
                         float(f[2]) * float(f[3])) for f in faces]
            if self.backend == "haar":
                gray = self._cv2.cvtColor(frame_bgr,
                                          self._cv2.COLOR_BGR2GRAY)
                found = self._haar.detectMultiScale(
                    gray, scaleFactor=1.15, minNeighbors=4,
                    minSize=(w // 8, h // 8))
                return [(float(x) + float(fw) / 2.0, float(fw * fh))
                        for x, _y, fw, fh in found]
        except Exception:  # noqa: BLE001 - never break a render
            return []
        return []

    def detect_center(self, frame_bgr, prev_cx=None):
        """Return face center x (pixels) or None.

        With prev_cx given, sticks to the face nearest the previous
        position (temporal continuity - avoids jumping between people);
        otherwise the largest face wins.
        """
        faces = self.detect_faces(frame_bgr)
        if not faces:
            return None
        if prev_cx is not None:
            return min(faces, key=lambda f: abs(f[0] - prev_cx))[0]
        return max(faces, key=lambda f: f[1])[0]


def sample_face_centers(video_path, start_s, end_s, tracker,
                        sample_every=0.75, progress_cb=None):
    """Sample face x-centers across [start_s, end_s).

    Returns list of (t_seconds, cx_or_None). Opens the video with OpenCV.
    """
    import cv2

    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise RuntimeError("could not open video for face tracking")
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    total_frames = cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0

    samples = []
    t = start_s
    n = 0
    prev_cx = None
    total = max(int((end_s - start_s) / sample_every), 1)
    try:
        while t < end_s:
            frame_no = int(t * fps)
            if total_frames and frame_no >= total_frames:
                break
            cap.set(cv2.CAP_PROP_POS_FRAMES, frame_no)
            ok, frame = cap.read()
            if not ok or frame is None:
                samples.append((t, None))
            else:
                cx = tracker.detect_center(frame, prev_cx)
                if cx is not None and prev_cx is not None:
                    # reject teleporting to a different person across the
                    # frame; hold the last position instead (gap-fill
                    # logic below keeps it smooth)
                    if abs(cx - prev_cx) > frame.shape[1] * 0.45:
                        cx = None
                if cx is not None:
                    prev_cx = cx
                samples.append((t, cx))
            n += 1
            if progress_cb and n % 4 == 0:
                progress_cb(None, None, stage_hint=(
                    f"Face tracking {int(n / total * 100)}%"))
            t += sample_every
    finally:
        cap.release()
    return samples


def smooth_trajectory(samples, src_w, crop_w, max_gap_s=2.5):
    """Turn raw (t, cx) samples into a damped (t, x_left) trajectory.

    - Forward-fills short gaps (face briefly lost), drifts to center on
      long gaps.
    - Centered moving average kills jitter.
    - SAFE-ZONE DEADBAND: the window then holds perfectly still while
      the (smoothed) face centre stays inside a central zone of the
      crop window, and moves only enough to bring it back to the zone
      edge when it leaves - a talking head's small shifts no longer
      drag the frame around (the calm-camera behaviour users asked
      for, 2026-11-17).
    - VELOCITY CAP: the window's pan speed is capped, so even a fast
      walk across the frame reads as a smooth glide, never a swing.
    - Clamps the window inside the frame.
    """
    if not samples:
        return []
    # OpenCV/model outputs should be finite and chronological, but a
    # corrupt frame or backend hiccup can yield NaN/inf coordinates.
    # Sanitize before NumPy smoothing so one bad detection cannot poison
    # the whole crop path or make int(NaN) crash a render.
    clean = []
    last_t = None
    for item in samples:
        try:
            t, cx = item
            t = float(t)
            if not math.isfinite(t):
                continue
            if last_t is not None and t <= last_t:
                continue
            if cx is not None:
                cx = float(cx)
                if not math.isfinite(cx):
                    cx = None
                else:
                    cx = max(0.0, min(float(src_w), cx))
            clean.append((t, cx))
            last_t = t
        except (TypeError, ValueError, OverflowError):
            continue
    if not clean:
        return []
    samples = clean
    center_left = (src_w - crop_w) / 2.0

    # 1. fill gaps (drift points are marked: no subject is visible,
    # so the deadband below must not apply to them - the window is
    # supposed to re-centre fully, not stop at the zone edge)
    filled = []
    last_cx, gap_start = None, None
    for t, cx in samples:
        if cx is not None:
            last_cx, gap_start = cx, None
            filled.append((t, cx, False))
        else:
            if gap_start is None:
                gap_start = t
            if last_cx is not None and (t - gap_start) <= max_gap_s:
                filled.append((t, last_cx, False))  # hold last position
            else:
                filled.append((t, src_w / 2.0, True))  # drift to center

    # 2. moving average over x (window of 5 samples)
    xs = np.array([c for _, c, _ in filled], dtype=float)
    ts = np.array([t for t, _, _ in filled], dtype=float)
    drift = [d for _, _, d in filled]
    k = 5
    kernel = np.ones(k) / k
    pad = k // 2
    padded = np.pad(xs, pad, mode="edge")
    smooth = np.convolve(padded, kernel, mode="valid")

    # 3. safe-zone deadband around the held window centre: the face
    # may roam the middle SAFE_ZONE_FRAC of the crop window without
    # the window moving at all; outside it, the window follows only
    # far enough to return the face to the zone edge.
    zone_half = 0.5 * SAFE_ZONE_FRAC * crop_w
    held = float(smooth[0])
    centred = np.empty_like(smooth)
    for i, cx in enumerate(smooth):
        if drift[i]:
            held = src_w / 2.0  # no subject: re-centre completely
        elif cx > held + zone_half:
            held = cx - zone_half
        elif cx < held - zone_half:
            held = cx + zone_half
        centred[i] = held

    # 4. velocity cap on the window's left edge (pixels per second),
    # walked in time order using the real sample spacing.
    lefts = centred - crop_w / 2.0
    max_step_v = MAX_PAN_FRAC * crop_w
    for i in range(1, len(lefts)):
        dt = max(float(ts[i] - ts[i - 1]), 1e-3)
        step = lefts[i] - lefts[i - 1]
        # Re-centring after a long gap is a deliberate camera move,
        # not subject tracking: it glides at its own faster cap so
        # the window actually arrives at centre.
        cap = (DRIFT_PAN_FRAC if drift[i] else MAX_PAN_FRAC) \
            * crop_w * dt
        if step > cap:
            lefts[i] = lefts[i - 1] + cap
        elif step < -cap:
            lefts[i] = lefts[i - 1] - cap

    # 5. clamp to frame
    max_left = max(src_w - crop_w, 0)
    lefts = np.clip(lefts, 0, max_left)
    return list(zip(ts.tolist(), lefts.tolist()))


# Damping tuning (facetrack): the face may roam the middle 36% of
# the crop window without moving it, and the window pans at most
# 60% of its own width per second.
SAFE_ZONE_FRAC = 0.36
MAX_PAN_FRAC = 0.60
DRIFT_PAN_FRAC = 1.20


def interpolate_x(trajectory, t):
    """Linear interpolation of x_left at time t (seconds, clip-relative)."""
    if not trajectory:
        return None
    if t <= trajectory[0][0]:
        return trajectory[0][1]
    for i in range(1, len(trajectory)):
        t0, x0 = trajectory[i - 1]
        t1, x1 = trajectory[i]
        if t <= t1:
            f = (t - t0) / max(t1 - t0, 1e-6)
            return x0 + f * (x1 - x0)
    return trajectory[-1][1]
