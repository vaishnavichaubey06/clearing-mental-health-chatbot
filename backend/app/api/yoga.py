
import base64
import json
import logging
import time
from datetime import datetime, timezone

import cv2
import mediapipe as mp
import numpy as np

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from sqlalchemy import select
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from app.core.security import decode_access_token
from app.db.session import SessionLocal
from app.models.user import User
from app.models.yoga_session import YogaSession
from app.models.yoga_similarity_log import YogaSimilarityLog

from app.yoga.logic.T_pose import TPoseAngleChecker
from app.yoga.logic.traingle_pose import TrianglePoseAngleChecker
from app.yoga.logic.Tree_pose import TreePoseAngleChecker
from app.yoga.logic.Crescent_lunge_pose import CrescentLungeAngleChecker
from app.yoga.logic.warrior_pose import WarriorPoseAngleChecker
from app.yoga.logic.warrior_3_pose import Warrior3PoseAngleChecker
from app.yoga.logic.mountain_pose import MountainPoseAngleChecker
from app.yoga.logic.bridge_pose import BridgePoseAngleChecker
from app.yoga.logic.cat_pose import CatCowPoseAngleChecker
from app.yoga.logic.cobra_pose import CobraPoseAngleChecker
from app.yoga.logic.downward_dog_pose import DownwardDogPoseAngleChecker
from app.yoga.logic.legs_wall_pose import LegsUpTheWallPoseAngleChecker
from app.yoga.logic.lotus_pose import PadmasanDistanceAngleChecker
from app.yoga.logic.pigeon_pose import PigeonPoseAngleChecker
from app.yoga.logic.seated_forward_bent import SeatedForwardBendAngleChecker
from app.yoga.logic.standing_forward_bent_pose import StandingForwardFoldAngleChecker


logger = logging.getLogger(__name__)

router = APIRouter(tags=["Yoga"])

MAX_FRAME_SIZE = 5 * 1024 * 1024
SIMILARITY_SAMPLE_INTERVAL = 20


# A fresh checker is created for every session.
POSE_CHECKERS = {
    "Triangle": TrianglePoseAngleChecker,
    "Tree": TreePoseAngleChecker,
    "T": TPoseAngleChecker,
    "Crescent_lunge": CrescentLungeAngleChecker,
    "Warrior": WarriorPoseAngleChecker,
    "Warrior 3": Warrior3PoseAngleChecker,
    "Mountain": MountainPoseAngleChecker,
    "Bridge": BridgePoseAngleChecker,
    "Cat-Cow": CatCowPoseAngleChecker,
    "Cobra": CobraPoseAngleChecker,
    "Seated": SeatedForwardBendAngleChecker,
    "Standing": StandingForwardFoldAngleChecker,
    "Downward Dog": DownwardDogPoseAngleChecker,
    "Lotus": PadmasanDistanceAngleChecker,
    "Pigeon": PigeonPoseAngleChecker,
    "Legs-Up-The-Wall": LegsUpTheWallPoseAngleChecker,
}


def authenticate_user(token: str) -> bool:
    """Validate a JWT and confirm that its user exists."""

    user_id = decode_access_token(token)

    if user_id is None:
        return False

    db = SessionLocal()

    try:
        user = db.scalar(
            select(User).where(User.id == user_id)
        )
        return user is not None

    finally:
        db.close()


def create_pose_checker(pose_type: str):
    """Create a fresh checker for the requested pose."""

    checker_class = POSE_CHECKERS.get(pose_type)

    if checker_class is None:
        raise ValueError("Unsupported yoga pose.")

    return checker_class()


def annotate_frame(frame, landmarks, checker):
    """Draw detected MediaPipe landmarks on the frame."""

    if landmarks is not None:

        drawing_utils = mp.solutions.drawing_utils

        pose_module = (
            checker.mp_pose
            if hasattr(checker, "mp_pose")
            else mp.solutions.pose
        )

        drawing_utils.draw_landmarks(
            frame,
            landmarks,
            pose_module.POSE_CONNECTIONS,
            drawing_utils.DrawingSpec(
                color=(0, 255, 0),
                thickness=2,
                circle_radius=3,
            ),
            drawing_utils.DrawingSpec(
                color=(255, 0, 0),
                thickness=2,
                circle_radius=2,
            ),
        )

    return frame


def make_json_safe(value):
    """Convert NumPy values into JSON-compatible Python values."""

    if isinstance(value, dict):
        return {
            str(key): make_json_safe(item)
            for key, item in value.items()
        }

    if isinstance(value, (list, tuple)):
        return [
            make_json_safe(item)
            for item in value
        ]

    if isinstance(value, np.generic):
        return value.item()

    if isinstance(value, np.ndarray):
        return value.tolist()

    return value


def process_camera_frame(frame_bytes: bytes, checker):
    """Decode, analyse, annotate and encode one browser camera frame."""

    encoded = np.frombuffer(
        frame_bytes,
        dtype=np.uint8,
    )

    frame = cv2.imdecode(
        encoded,
        cv2.IMREAD_COLOR,
    )

    if frame is None:
        raise ValueError("Invalid image frame.")

    # Mirror the frame for a natural camera-preview experience.
    frame = cv2.flip(frame, 1)

    user_keypoints, landmarks = checker.process_frame(frame)

    joint_angles = {}
    joint_similarities = {}

    if user_keypoints is None:

        overall_similarity = 0.0
        feedback_text = "No pose detected."

    else:

        # Existing joint-angle calculation.
        joint_angles = checker._calculate_joint_angles(
            user_keypoints
        )

        # Existing pose-similarity calculation.
        overall_similarity, joint_similarities = (
            checker.compute_pose_similarity(user_keypoints)
        )

        # Existing corrective feedback generation.
        feedback_lines = checker.generate_feedback(
            overall_similarity,
            joint_similarities,
        )

        feedback_text = (
            f"Similarity: {overall_similarity * 100:.2f}%\n"
            + "\n".join(feedback_lines)
        )

    # Existing skeleton annotation.
    frame = annotate_frame(
        frame,
        landmarks,
        checker,
    )

    # Existing JPEG encoding.
    success, buffer = cv2.imencode(
        ".jpg",
        frame,
        [cv2.IMWRITE_JPEG_QUALITY, 65],
    )

    if not success:
        raise ValueError("Could not encode processed camera frame.")

    return {
        "frame": base64.b64encode(buffer).decode("utf-8"),
        "feedback": {
            "similarity": float(overall_similarity),
            "feedback_text": feedback_text,
            "joint_similarities": make_json_safe(
                joint_similarities
            ),
            "joint_angles": make_json_safe(
                joint_angles
            ),
        },
    }


# ---------------------------------------------------------
# YOGA DATABASE FUNCTIONS
# ---------------------------------------------------------

def start_yoga_session(
    db: Session,
    user_id: str,
    pose_type: str,
) -> YogaSession | None:
    """Create a Yoga session record."""

    try:

        session = YogaSession(
            user_id=user_id,
            pose_type=pose_type,
            started_at=datetime.now(timezone.utc),
            status="in_progress",
        )

        db.add(session)
        db.commit()
        db.refresh(session)

        logger.info(
            "Yoga session started: %s",
            session.id,
        )

        return session

    except Exception:

        db.rollback()

        logger.exception(
            "Could not create Yoga session."
        )

        return None


def save_similarity_sample(
    db: Session,
    session_id: str,
    pose_type: str,
    similarity: float,
    elapsed_seconds: int,
) -> None:
    """Save one server-calculated similarity reading."""

    try:

        sample = YogaSimilarityLog(
            session_id=session_id,
            pose_type=pose_type,
            similarity=similarity,
            elapsed_seconds=elapsed_seconds,
            recorded_at=datetime.now(timezone.utc),
        )

        db.add(sample)
        db.commit()

    except Exception:

        db.rollback()

        logger.exception(
            "Could not save Yoga similarity sample."
        )


def finish_yoga_session(
    db: Session,
    session_id: str,
    started_monotonic: float,
    status: str,
) -> None:
    """Save session end time, duration and status."""

    try:

        session = db.scalar(
            select(YogaSession).where(
                YogaSession.id == session_id
            )
        )

        if session is None:
            return

        ended_at = datetime.now(timezone.utc)

        session.ended_at = ended_at

        session.duration_seconds = max(
            0,
            int(time.monotonic() - started_monotonic),
        )

        session.status = status

        db.commit()

        logger.info(
            "Yoga session finished: %s",
            session_id,
        )

    except Exception:

        db.rollback()

        logger.exception(
            "Could not finalize Yoga session."
        )


# ---------------------------------------------------------
# YOGA WEBSOCKET
# ---------------------------------------------------------


@router.websocket("/yoga/ws")
async def yoga_websocket(websocket: WebSocket):
    """
    Browser protocol:
    1. Connect to /api/yoga/ws.
    2. Send JWT and pose type as the first JSON message.
    3. Send camera frames as binary JPEG messages.
    4. Receive annotated frames and posture feedback.
    5. Send {"command": "stop"} to end the session.

    Similarity readings are saved every 20 seconds.
    """

    await websocket.accept()

    checker = None
    db = None
    yoga_session = None

    started_monotonic = None
    session_status = "disconnected"

    current_pose_type = None
    latest_similarity = None
    latest_pose_type = None

    last_sample_elapsed = 0

    try:
        # 1. AUTHENTICATION
        try:
            auth_message = await websocket.receive_text()
            auth_data = json.loads(auth_message)

        except (WebSocketDisconnect, json.JSONDecodeError):
            await websocket.close(code=4401)
            return

        if not isinstance(auth_data, dict):
            await websocket.close(code=4401)
            return

        token = auth_data.get("token")
        pose_type = auth_data.get("pose_type")

        if (
            not isinstance(token, str)
            or not token
            or len(token) > 8192
        ):
            await websocket.close(code=4401)
            return

        authenticated = await run_in_threadpool(
            authenticate_user,
            token,
        )

        if not authenticated:
            await websocket.close(code=4401)
            return

        if (
            not isinstance(pose_type, str)
            or pose_type not in POSE_CHECKERS
        ):
            await websocket.send_json({
                "error": "Unsupported yoga pose."
            })
            await websocket.close(code=4400)
            return

        # 2. INITIALIZE POSE CHECKER
        checker = create_pose_checker(pose_type)
        current_pose_type = pose_type

        # 3. OPEN DATABASE SESSION
        user_id = decode_access_token(token)

        db = SessionLocal()

        user = db.scalar(
            select(User).where(User.id == user_id)
        )

        if user is None:
            await websocket.close(code=4401)
            return

        started_monotonic = time.monotonic()

        yoga_session = start_yoga_session(
            db,
            user_id,
            current_pose_type,
        )

        # 4. CONNECTION RESPONSE
        await websocket.send_json({
            "status": "connected",
            "pose_type": current_pose_type,
        })

        # 5. CAMERA AND CONTROL LOOP
        while True:

            message = await websocket.receive()

            if message["type"] == "websocket.disconnect":
                session_status = "disconnected"
                break

            # TEXT CONTROL MESSAGES
            if message.get("text") is not None:

                try:
                    command_data = json.loads(message["text"])

                except json.JSONDecodeError:
                    await websocket.send_json({
                        "error": "Invalid control message."
                    })
                    continue

                if not isinstance(command_data, dict):
                    continue

                # Stop session
                if command_data.get("command") == "stop":
                    session_status = "completed"
                    break

                # Change pose
                if "pose_type" in command_data:

                    new_pose = command_data["pose_type"]

                    if (
                        not isinstance(new_pose, str)
                        or new_pose not in POSE_CHECKERS
                    ):
                        await websocket.send_json({
                            "error": "Unsupported yoga pose."
                        })
                        continue

                    checker = create_pose_checker(new_pose)
                    current_pose_type = new_pose

                    latest_similarity = None
                    latest_pose_type = None

                    await websocket.send_json({
                        "status": "pose_changed",
                        "pose_type": new_pose,
                    })

                continue

            # BINARY CAMERA FRAMES
            frame_bytes = message.get("bytes")

            if frame_bytes is None:
                continue

            if (
                not frame_bytes
                or len(frame_bytes) > MAX_FRAME_SIZE
            ):
                await websocket.send_json({
                    "error": "Invalid or oversized camera frame."
                })
                continue

            try:
                result = await run_in_threadpool(
                    process_camera_frame,
                    frame_bytes,
                    checker,
                )

                # Preserve existing frontend response.
                await websocket.send_json(result)

                # Track latest server-calculated similarity.
                feedback = result["feedback"]

                if feedback["feedback_text"] == "No pose detected.":
                    latest_similarity = None
                    latest_pose_type = None

                else:
                    latest_similarity = feedback["similarity"]
                    latest_pose_type = current_pose_type

                # Save similarity every 20 seconds.
                elapsed = int(
                    time.monotonic() - started_monotonic
                )

                if (
                    yoga_session is not None
                    and latest_similarity is not None
                    and latest_pose_type is not None
                    and elapsed - last_sample_elapsed
                    >= SIMILARITY_SAMPLE_INTERVAL
                ):
                    save_similarity_sample(
                        db=db,
                        session_id=yoga_session.id,
                        pose_type=latest_pose_type,
                        similarity=latest_similarity,
                        elapsed_seconds=elapsed,
                    )

                    last_sample_elapsed = elapsed

            except WebSocketDisconnect:
                # Let the outer handler finalize the session.
                raise

            except ValueError as exc:
                await websocket.send_json({
                    "error": str(exc)
                })

            except Exception:
                logger.exception(
                    "Yoga frame processing failed."
                )

                await websocket.send_json({
                    "error": "Could not process this camera frame."
                })

    except WebSocketDisconnect:
        session_status = "disconnected"

    except Exception:
        session_status = "error"

        logger.exception(
            "Yoga WebSocket session failed."
        )

        try:
            await websocket.close(code=1011)
        except Exception:
            pass

    finally:
        # 6. FINALIZE SESSION AND CLOSE DATABASE
        if db is not None:

            try:
                if (
                    yoga_session is not None
                    and started_monotonic is not None
                ):
                    finish_yoga_session(
                        db=db,
                        session_id=yoga_session.id,
                        started_monotonic=started_monotonic,
                        status=session_status,
                    )

            finally:
                db.close()
