import asyncio
import base64
import json
import logging
import time
from datetime import datetime, timezone
from typing import Literal

import cv2
import mediapipe as mp
import numpy as np

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    WebSocket,
    WebSocketDisconnect,
)
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from app.core.security import decode_access_token
from app.db.session import SessionLocal
from app.models.user import User
from app.models.yoga_session import YogaSession
from app.models.yoga_session_exercise import YogaSessionExercise
from app.models.yoga_pre_assessment import YogaPreAssessment
from app.models.yoga_post_assessment import YogaPostAssessment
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
security = HTTPBearer(auto_error=False)

MAX_FRAME_SIZE = 5 * 1024 * 1024
SIMILARITY_SAMPLE_INTERVAL = 20
MIN_EXERCISE_DURATION_SECONDS = 30


# =========================================================
# 1. ALL 16 YOGA POSE CHECKERS
# =========================================================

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


# Initial planning weights. These are configurable values,
# not clinically validated exercise prescriptions.
POSE_DURATION_WEIGHTS = {
    "Triangle": 1.2,
    "Tree": 1.0,
    "T": 1.0,
    "Crescent_lunge": 1.5,
    "Warrior": 1.5,
    "Warrior 3": 1.5,
    "Mountain": 0.8,
    "Bridge": 1.2,
    "Cat-Cow": 1.0,
    "Cobra": 1.0,
    "Seated": 1.0,
    "Standing": 1.0,
    "Downward Dog": 1.2,
    "Lotus": 0.8,
    "Pigeon": 1.2,
    "Legs-Up-The-Wall": 0.8,
}


# =========================================================
# 2. REQUEST SCHEMAS
# =========================================================

class AssessmentScores(BaseModel):
    stress_score: int = Field(ge=1, le=10)
    anxiety_score: int = Field(ge=1, le=10)
    energy_score: int = Field(ge=1, le=10)
    sleep_score: int = Field(ge=1, le=10)
    motivation_score: int = Field(ge=1, le=10)
    mood_score: int = Field(ge=1, le=10)


class CreateYogaSessionRequest(BaseModel):
    practice_mode: Literal["automated", "manual"]
    total_duration_seconds: int = Field(ge=60, le=7200)
    exercises: list[str] = Field(min_length=1, max_length=16)
    pre_assessment: AssessmentScores


class PostYogaAssessmentRequest(AssessmentScores):
    pass


# =========================================================
# 3. DATABASE DEPENDENCIES AND AUTHENTICATION
# =========================================================

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
    db: Session = Depends(get_db),
):
    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Authentication required.",
        )

    user_id = decode_access_token(credentials.credentials)

    if user_id is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired authentication token.",
        )

    user = db.scalar(
        select(User).where(User.id == user_id)
    )

    if user is None:
        raise HTTPException(
            status_code=401,
            detail="User account not found.",
        )

    return user


# =========================================================
# 4. GENERAL HELPERS
# =========================================================

def utc_now():
    return datetime.now(timezone.utc)


def create_pose_checker(pose_type: str):
    checker_class = POSE_CHECKERS.get(pose_type)

    if checker_class is None:
        raise ValueError("Unsupported yoga pose.")

    return checker_class()


def make_json_safe(value):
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


def allocate_exercise_durations(
    exercises: list[str],
    total_seconds: int,
) -> list[int]:
    """
    Allocate time using predefined pose weights.

    Every exercise receives at least 30 seconds.
    All allocated durations add up to the requested total.
    """

    minimum_required = (
        len(exercises) * MIN_EXERCISE_DURATION_SECONDS
    )

    if total_seconds < minimum_required:
        raise ValueError(
            "The selected session duration is too short. "
            "Allow at least 30 seconds per exercise."
        )

    remaining = total_seconds - minimum_required

    weights = [
        POSE_DURATION_WEIGHTS[pose]
        for pose in exercises
    ]

    total_weight = sum(weights)

    exact_shares = [
        remaining * weight / total_weight
        for weight in weights
    ]

    extra_seconds = [
        int(value)
        for value in exact_shares
    ]

    leftover = remaining - sum(extra_seconds)

    fractional_order = sorted(
        range(len(exercises)),
        key=lambda index: (
            exact_shares[index] - extra_seconds[index]
        ),
        reverse=True,
    )

    for index in fractional_order[:leftover]:
        extra_seconds[index] += 1

    return [
        MIN_EXERCISE_DURATION_SECONDS + extra
        for extra in extra_seconds
    ]


def assessment_to_dict(assessment):
    if assessment is None:
        return None

    return {
        "stress_score": assessment.stress_score,
        "anxiety_score": assessment.anxiety_score,
        "energy_score": assessment.energy_score,
        "sleep_score": assessment.sleep_score,
        "motivation_score": assessment.motivation_score,
        "mood_score": assessment.mood_score,
        "created_at": assessment.created_at.isoformat(),
    }


def exercise_to_dict(exercise):
    return {
        "id": exercise.id,
        "pose_type": exercise.pose_type,
        "exercise_order": exercise.exercise_order,
        "planned_duration_seconds": exercise.planned_duration_seconds,
        "actual_duration_seconds": exercise.actual_duration_seconds,
        "status": exercise.status,
        "started_at": (
            exercise.started_at.isoformat()
            if exercise.started_at else None
        ),
        "completed_at": (
            exercise.completed_at.isoformat()
            if exercise.completed_at else None
        ),
    }


def get_owned_session(
    db: Session,
    session_id: str,
    user_id: str,
):
    session = db.scalar(
        select(YogaSession).where(
            YogaSession.id == session_id,
            YogaSession.user_id == user_id,
        )
    )

    if session is None:
        raise HTTPException(
            status_code=404,
            detail="Yoga session not found.",
        )

    return session


def get_session_exercises(db: Session, session_id: str):
    return list(
        db.scalars(
            select(YogaSessionExercise)
            .where(
                YogaSessionExercise.session_id == session_id
            )
            .order_by(
                YogaSessionExercise.exercise_order
            )
        ).all()
    )


# =========================================================
# 5. EXISTING MEDIAPIPE FRAME PROCESSING
# =========================================================

def annotate_frame(frame, landmarks, checker):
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


def process_camera_frame(frame_bytes: bytes, checker):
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

    frame = cv2.flip(frame, 1)

    user_keypoints, landmarks = checker.process_frame(frame)

    joint_angles = {}
    joint_similarities = {}

    if user_keypoints is None:

        overall_similarity = 0.0
        feedback_text = "No pose detected."

    else:

        joint_angles = checker._calculate_joint_angles(
            user_keypoints
        )

        overall_similarity, joint_similarities = (
            checker.compute_pose_similarity(user_keypoints)
        )

        feedback_lines = checker.generate_feedback(
            overall_similarity,
            joint_similarities,
        )

        feedback_text = (
            f"Similarity: {overall_similarity * 100:.2f}%\n"
            + "\n".join(feedback_lines)
        )

    frame = annotate_frame(
        frame,
        landmarks,
        checker,
    )

    success, buffer = cv2.imencode(
        ".jpg",
        frame,
        [cv2.IMWRITE_JPEG_QUALITY, 65],
    )

    if not success:
        raise ValueError(
            "Could not encode processed camera frame."
        )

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


# =========================================================
# 6. CREATE YOGA SESSION
# =========================================================

@router.post("/yoga/sessions", status_code=201)
def create_yoga_session(
    request: CreateYogaSessionRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    exercises = request.exercises

    if len(set(exercises)) != len(exercises):
        raise HTTPException(
            status_code=400,
            detail="Duplicate exercises are not allowed.",
        )

    unsupported = [
        pose for pose in exercises
        if pose not in POSE_CHECKERS
    ]

    if unsupported:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported exercises: {unsupported}",
        )

    try:
        durations = allocate_exercise_durations(
            exercises,
            request.total_duration_seconds,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        )

    try:
        session = YogaSession(
            user_id=user.id,
            pose_type=exercises[0],
            practice_mode=request.practice_mode,
            planned_duration_seconds=request.total_duration_seconds,
            paused_duration_seconds=0,
            started_at=utc_now(),
            duration_seconds=0,
            status="in_progress",
        )

        db.add(session)
        db.flush()

        pre_assessment = YogaPreAssessment(
            session_id=session.id,
            **request.pre_assessment.model_dump(),
        )

        db.add(pre_assessment)

        exercise_records = []

        for index, (pose, duration) in enumerate(
            zip(exercises, durations),
            start=1,
        ):
            exercise = YogaSessionExercise(
                session_id=session.id,
                pose_type=pose,
                exercise_order=index,
                planned_duration_seconds=duration,
                actual_duration_seconds=0,
                status="pending",
            )

            db.add(exercise)
            exercise_records.append(exercise)

        db.commit()
        db.refresh(session)

        return {
            "message": "Yoga session created successfully.",
            "session_id": session.id,
            "practice_mode": session.practice_mode,
            "planned_duration_seconds": session.planned_duration_seconds,
            "status": session.status,
            "exercises": [
                exercise_to_dict(item)
                for item in exercise_records
            ],
        }

    except Exception:
        db.rollback()

        logger.exception(
            "Could not create Yoga session."
        )

        raise HTTPException(
            status_code=500,
            detail="Could not create Yoga session.",
        )


# =========================================================
# 7. GET YOGA SESSION
# =========================================================

@router.get("/yoga/sessions/{session_id}")
def get_yoga_session(
    session_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    session = get_owned_session(
        db,
        session_id,
        user.id,
    )

    exercises = get_session_exercises(
        db,
        session_id,
    )

    pre = db.scalar(
        select(YogaPreAssessment).where(
            YogaPreAssessment.session_id == session_id
        )
    )

    post = db.scalar(
        select(YogaPostAssessment).where(
            YogaPostAssessment.session_id == session_id
        )
    )

    return {
        "session_id": session.id,
        "practice_mode": session.practice_mode,
        "pose_type": session.pose_type,
        "planned_duration_seconds": session.planned_duration_seconds,
        "duration_seconds": session.duration_seconds,
        "paused_duration_seconds": session.paused_duration_seconds,
        "started_at": session.started_at.isoformat(),
        "ended_at": (
            session.ended_at.isoformat()
            if session.ended_at else None
        ),
        "status": session.status,
        "exercises": [
            exercise_to_dict(item)
            for item in exercises
        ],
        "pre_assessment": assessment_to_dict(pre),
        "post_assessment": assessment_to_dict(post),
    }


# =========================================================
# 8. SAVE POST-ASSESSMENT
# =========================================================

@router.post("/yoga/sessions/{session_id}/post-assessment")
def save_yoga_post_assessment(
    session_id: str,
    request: PostYogaAssessmentRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    session = get_owned_session(
        db,
        session_id,
        user.id,
    )

    existing = db.scalar(
        select(YogaPostAssessment).where(
            YogaPostAssessment.session_id == session_id
        )
    )

    if existing is not None:
        raise HTTPException(
            status_code=409,
            detail="Post-assessment has already been submitted.",
        )

    if session.status not in (
        "completed",
        "disconnected",
        "error",
    ):
        raise HTTPException(
            status_code=400,
            detail="Finish the Yoga session before submitting the post-assessment.",
        )

    try:
        assessment = YogaPostAssessment(
            session_id=session_id,
            **request.model_dump(),
        )

        db.add(assessment)
        db.commit()
        db.refresh(assessment)

        return {
            "message": "Post-assessment saved successfully.",
            "session_id": session_id,
            "post_assessment": assessment_to_dict(assessment),
        }

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Post-assessment has already been submitted.",
        )

    except Exception:
        db.rollback()

        logger.exception(
            "Could not save Yoga post-assessment."
        )

        raise HTTPException(
            status_code=500,
            detail="Could not save post-assessment.",
        )


# =========================================================
# 9. PRE / POST COMPARISON
# =========================================================

@router.get("/yoga/sessions/{session_id}/comparison")
def get_yoga_comparison(
    session_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    get_owned_session(
        db,
        session_id,
        user.id,
    )

    pre = db.scalar(
        select(YogaPreAssessment).where(
            YogaPreAssessment.session_id == session_id
        )
    )

    post = db.scalar(
        select(YogaPostAssessment).where(
            YogaPostAssessment.session_id == session_id
        )
    )

    if pre is None:
        raise HTTPException(
            status_code=404,
            detail="Pre-assessment not found.",
        )

    if post is None:
        return {
            "session_id": session_id,
            "comparison_available": False,
            "message": "Post-assessment has not been submitted yet.",
            "pre_assessment": assessment_to_dict(pre),
            "post_assessment": None,
            "changes": None,
        }

    fields = [
        "stress_score",
        "anxiety_score",
        "energy_score",
        "sleep_score",
        "motivation_score",
        "mood_score",
    ]

    changes = {
        field: getattr(post, field) - getattr(pre, field)
        for field in fields
    }

    return {
        "session_id": session_id,
        "comparison_available": True,
        "pre_assessment": assessment_to_dict(pre),
        "post_assessment": assessment_to_dict(post),
        "changes": changes,
        "interpretation": (
            "Changes represent self-reported differences "
            "between the two assessments. They do not establish "
            "that Yoga caused those changes."
        ),
    }


# =========================================================
# 10. SAVE SIMILARITY SAMPLE
# =========================================================

def save_similarity_sample(
    db: Session,
    session_id: str,
    pose_type: str,
    similarity: float,
    elapsed_seconds: int,
):
    try:
        sample = YogaSimilarityLog(
            session_id=session_id,
            pose_type=pose_type,
            similarity=similarity,
            elapsed_seconds=elapsed_seconds,
            recorded_at=utc_now(),
        )

        db.add(sample)
        db.commit()

    except Exception:
        db.rollback()

        logger.exception(
            "Could not save Yoga similarity sample."
        )


# =========================================================
# 11. FINALIZE SESSION
# =========================================================

def finish_yoga_session(
    db: Session,
    session: YogaSession,
    active_seconds: int,
    paused_seconds: int,
    status: str,
):
    session.ended_at = utc_now()
    session.duration_seconds = max(
        0,
        int(active_seconds),
    )
    session.paused_duration_seconds = max(
        0,
        int(paused_seconds),
    )
    session.status = status

    db.commit()

    logger.info(
        "Yoga session finalized: %s (%s)",
        session.id,
        status,
    )


# =========================================================
# 12. WEBSOCKET AUTHENTICATION
# =========================================================

def authenticate_websocket_session(
    token: str,
    session_id: str,
    db: Session,
):
    user_id = decode_access_token(token)

    if user_id is None:
        return None, None

    user = db.scalar(
        select(User).where(User.id == user_id)
    )

    if user is None:
        return None, None

    session = db.scalar(
        select(YogaSession).where(
            YogaSession.id == session_id,
            YogaSession.user_id == user_id,
        )
    )

    if session is None:
        return None, None

    return user, session


# =========================================================
# 13. YOGA WEBSOCKET
# =========================================================


@router.websocket("/yoga/ws")
async def yoga_websocket(websocket: WebSocket):
    """
    WebSocket handler for Automated and Manual Yoga sessions.

    Initial authentication:
        {"token": "...", "session_id": "..."}

    Supported controls:
        {"command": "pause"}
        {"command": "resume"}
        {"command": "next_exercise"}
        {"command": "select_exercise", "index": 0}
        {"command": "stop"}

    Camera frames are received as binary JPEG messages.
    """

    await websocket.accept()

    db = None
    yoga_session = None
    exercises = []

    checker = None
    current_index = 0
    current_pose_type = None

    session_status = "disconnected"

    session_active_seconds = 0.0
    exercise_active_seconds = 0.0
    paused_seconds = 0.0

    session_active_started = None
    exercise_active_started = None
    pause_started = None

    is_paused = False

    latest_similarity = None
    latest_pose_type = None
    last_sample_elapsed = 0

    # =============================================
    # TIMER HELPERS
    # =============================================

    def get_session_active_elapsed():
        elapsed = session_active_seconds

        if not is_paused and session_active_started is not None:
            elapsed += time.monotonic() - session_active_started

        return max(0, int(elapsed))

    def get_exercise_active_elapsed():
        elapsed = exercise_active_seconds

        if not is_paused and exercise_active_started is not None:
            elapsed += time.monotonic() - exercise_active_started

        return max(0, int(elapsed))

    # =============================================
    # SAVE CURRENT EXERCISE
    # =============================================

    def save_current_exercise(status):
        nonlocal exercise_active_seconds
        nonlocal exercise_active_started

        exercise = exercises[current_index]

        if not is_paused and exercise_active_started is not None:
            exercise_active_seconds += (
                time.monotonic() - exercise_active_started
            )

        exercise.actual_duration_seconds = max(
            0,
            int(exercise_active_seconds),
        )

        exercise.status = status

        if status in ("completed", "skipped"):
            exercise.completed_at = utc_now()

        db.commit()

        exercise_active_started = None

    # =============================================
    # START NEXT EXERCISE
    # =============================================

    def start_next_exercise(next_index):
        nonlocal current_index
        nonlocal current_pose_type
        nonlocal checker
        nonlocal exercise_active_seconds
        nonlocal exercise_active_started
        nonlocal latest_similarity
        nonlocal latest_pose_type

        if not 0 <= next_index < len(exercises):
            return False

        exercise = exercises[next_index]

        if exercise.status != "pending":
            return False

        current_index = next_index
        current_pose_type = exercise.pose_type

        checker = create_pose_checker(current_pose_type)

        exercise_active_seconds = 0.0

        exercise_active_started = (
            None if is_paused else time.monotonic()
        )

        exercise.status = "in_progress"

        if exercise.started_at is None:
            exercise.started_at = utc_now()

        latest_similarity = None
        latest_pose_type = None

        db.commit()

        return True

    # =============================================
    # COMPLETION MESSAGE
    # =============================================

    async def notify_session_completed():
        await websocket.send_json({
            "status": "session_completed",
            "session_id": yoga_session.id,
            "total_exercises": len(exercises),
            "message": "All Yoga exercises have been completed."
        })

    # =============================================
    # AUTOMATED PROGRESSION
    # =============================================

    async def advance_automated_if_due():
        nonlocal session_status

        if yoga_session.practice_mode != "automated":
            return False

        if is_paused:
            return False

        current_exercise = exercises[current_index]

        if current_exercise.status != "in_progress":
            return False

        if (
            get_exercise_active_elapsed()
            < current_exercise.planned_duration_seconds
        ):
            return False

        # Complete the current exercise.
        save_current_exercise("completed")

        # Find the next pending exercise.
        next_index = next(
            (
                index
                for index, exercise in enumerate(exercises)
                if exercise.status == "pending"
            ),
            None,
        )
        logger.warning(
    "YOGA TRANSITION DEBUG: current=%s, next=%s, exercises=%s",
    current_index,
    next_index,
    [
        (item.pose_type, item.status, item.planned_duration_seconds)
        for item in exercises
    ],
)

        # All exercises have finished.
        if next_index is None:
            session_status = "completed"
            await notify_session_completed()
            return True

        # Start the next exercise.
        if not start_next_exercise(next_index):
            session_status = "error"
            return True

        logger.warning(
    "YOGA TRANSITION SENT TO FRONTEND: pose=%s, index=%s",
    current_pose_type,
    current_index,
)

        await websocket.send_json({
            "status": "pose_changed",
            "pose_type": current_pose_type,
            "exercise_index": current_index,
            "total_exercises": len(exercises),
        })

        return False

    # =============================================
    # MAIN WEBSOCKET PROCESS
    # =============================================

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
        session_id = auth_data.get("session_id")

        if (
            not isinstance(token, str)
            or not token
            or len(token) > 8192
            or not isinstance(session_id, str)
            or not session_id
        ):
            await websocket.close(code=4401)
            return

        # 2. VERIFY USER AND SESSION

        db = SessionLocal()

        user, yoga_session = authenticate_websocket_session(
            token,
            session_id,
            db,
        )

        if user is None or yoga_session is None:
            await websocket.close(code=4401)
            return

        if yoga_session.status != "in_progress":
            await websocket.send_json({
                "error": "This Yoga session is not active."
            })
            await websocket.close(code=4400)
            return

        exercises = get_session_exercises(
            db,
            yoga_session.id,
        )

        if not exercises:
            await websocket.send_json({
                "error": "No exercises were found for this session."
            })
            await websocket.close(code=4400)
            return

        # 3. START FIRST EXERCISE

        current_index = 0

        first_exercise = exercises[0]

        current_pose_type = first_exercise.pose_type

        checker = create_pose_checker(current_pose_type)

        first_exercise.status = "in_progress"
        first_exercise.started_at = utc_now()

        db.commit()

        now = time.monotonic()

        session_active_started = now
        exercise_active_started = now

        await websocket.send_json({
            "status": "connected",
            "session_id": yoga_session.id,
            "practice_mode": yoga_session.practice_mode,
            "pose_type": current_pose_type,
            "exercise_index": current_index,
            "total_exercises": len(exercises),
            "planned_duration_seconds": (
                first_exercise.planned_duration_seconds
            ),
        })

        # =========================================
        # 4. CAMERA AND CONTROL LOOP
        # =========================================

        while True:

            try:
                message = await asyncio.wait_for(
                    websocket.receive(),
                    timeout=0.25,
                )

            except asyncio.TimeoutError:
                finished = await advance_automated_if_due()

                if finished:
                    break

                continue

            if message["type"] == "websocket.disconnect":
                session_status = "disconnected"
                break

            # Check automated progression.
            finished = await advance_automated_if_due()

            if finished:
                break

            # =====================================
            # TEXT CONTROL MESSAGES
            # =====================================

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

                command = command_data.get("command")

                # STOP

                if command == "stop":

                    if not is_paused:
                        save_current_exercise("completed")
                    else:
                        exercise = exercises[current_index]

                        exercise.actual_duration_seconds = int(
                            exercise_active_seconds
                        )

                        exercise.status = "completed"
                        exercise.completed_at = utc_now()

                        db.commit()

                    session_status = "completed"
                    break

                # PAUSE

                if command == "pause":

                    if not is_paused:

                        now = time.monotonic()
                        pause_started = now

                        if session_active_started is not None:
                            session_active_seconds += (
                                now - session_active_started
                            )

                        if exercise_active_started is not None:
                            exercise_active_seconds += (
                                now - exercise_active_started
                            )

                        session_active_started = None
                        exercise_active_started = None

                        is_paused = True

                        await websocket.send_json({
                            "status": "paused",
                            "active_seconds": int(
                                session_active_seconds
                            ),
                        })

                    continue

                # RESUME

                if command == "resume":

                    if is_paused:

                        now = time.monotonic()

                        if pause_started is not None:
                            paused_seconds += (
                                now - pause_started
                            )

                        pause_started = None

                        session_active_started = now
                        exercise_active_started = now

                        is_paused = False

                        await websocket.send_json({
                            "status": "resumed",
                        })

                    continue

                # NEXT EXERCISE - MANUAL MODE

                if command == "next_exercise":

                    if yoga_session.practice_mode != "manual":
                        await websocket.send_json({
                            "error": "Next exercise is only available in manual mode."
                        })
                        continue

                    if is_paused:
                        await websocket.send_json({
                            "error": "Resume the session before changing exercises."
                        })
                        continue

                    save_current_exercise("completed")

                    next_index = next(
                        (
                            index
                            for index, exercise in enumerate(exercises)
                            if exercise.status == "pending"
                        ),
                        None,
                    )

                    if next_index is None:
                        session_status = "completed"
                        await notify_session_completed()
                        break

                    if not start_next_exercise(next_index):
                        await websocket.send_json({
                            "error": "Could not start the next exercise."
                        })
                        continue

                    await websocket.send_json({
                        "status": "pose_changed",
                        "pose_type": current_pose_type,
                        "exercise_index": current_index,
                        "total_exercises": len(exercises),
                    })

                    continue

                # SELECT EXERCISE - MANUAL MODE

                if command == "select_exercise":

                    if yoga_session.practice_mode != "manual":
                        await websocket.send_json({
                            "error": "Exercise selection is only available in manual mode."
                        })
                        continue

                    if is_paused:
                        await websocket.send_json({
                            "error": "Resume the session before changing exercises."
                        })
                        continue

                    try:
                        requested_index = int(
                            command_data.get("index")
                        )

                    except (TypeError, ValueError):
                        await websocket.send_json({
                            "error": "Invalid exercise index."
                        })
                        continue

                    if not 0 <= requested_index < len(exercises):
                        await websocket.send_json({
                            "error": "Exercise index is out of range."
                        })
                        continue

                    if requested_index == current_index:
                        continue

                    if exercises[requested_index].status != "pending":
                        await websocket.send_json({
                            "error": "This exercise has already been completed or skipped."
                        })
                        continue

                    save_current_exercise("skipped")

                    if not start_next_exercise(requested_index):
                        await websocket.send_json({
                            "error": "Could not start the selected exercise."
                        })
                        continue

                    await websocket.send_json({
                        "status": "pose_changed",
                        "pose_type": current_pose_type,
                        "exercise_index": current_index,
                        "total_exercises": len(exercises),
                    })

                    continue

                # BACKWARD-COMPATIBLE POSE CHANGE

                if "pose_type" in command_data:

                    requested_pose = command_data["pose_type"]

                    if yoga_session.practice_mode != "manual":
                        await websocket.send_json({
                            "error": "Pose switching is only available in manual mode."
                        })
                        continue

                    matching_index = next(
                        (
                            index
                            for index, item in enumerate(exercises)
                            if item.pose_type == requested_pose
                        ),
                        None,
                    )

                    if matching_index is None:
                        await websocket.send_json({
                            "error": "Pose is not part of this session."
                        })
                        continue

                    if is_paused:
                        await websocket.send_json({
                            "error": "Resume before changing exercises."
                        })
                        continue

                    if matching_index == current_index:
                        continue

                    if exercises[matching_index].status != "pending":
                        await websocket.send_json({
                            "error": "This exercise has already been completed or skipped."
                        })
                        continue

                    save_current_exercise("skipped")

                    if not start_next_exercise(matching_index):
                        await websocket.send_json({
                            "error": "Could not start the selected exercise."
                        })
                        continue

                    await websocket.send_json({
                        "status": "pose_changed",
                        "pose_type": current_pose_type,
                        "exercise_index": current_index,
                        "total_exercises": len(exercises),
                    })

                    continue

                continue

            # =====================================
            # CAMERA FRAME PROCESSING
            # =====================================

            if is_paused:
                continue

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

                await websocket.send_json(result)

                feedback = result["feedback"]

                if feedback["feedback_text"] == "No pose detected.":

                    latest_similarity = None
                    latest_pose_type = None

                else:

                    latest_similarity = feedback["similarity"]
                    latest_pose_type = current_pose_type

                # SAVE SIMILARITY EVERY 20 ACTIVE SECONDS

                elapsed = get_session_active_elapsed()

                if (
                    latest_similarity is not None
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
                session_status = "disconnected"
                break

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

        # =========================================
        # FINALIZE EXERCISE AND SESSION
        # =========================================

        if db is not None and yoga_session is not None:

            try:

                if exercises:

                    current_exercise = exercises[current_index]

                    if current_exercise.status == "in_progress":

                        if not is_paused:

                            save_current_exercise(
                                "completed"
                                if session_status == "completed"
                                else "skipped"
                            )

                        else:

                            current_exercise.actual_duration_seconds = (
                                int(exercise_active_seconds)
                            )

                            current_exercise.status = (
                                "completed"
                                if session_status == "completed"
                                else "skipped"
                            )

                            current_exercise.completed_at = utc_now()

                            db.commit()

                if (
                    session_active_started is not None
                    and not is_paused
                ):
                    session_active_seconds += (
                        time.monotonic() - session_active_started
                    )

                if is_paused and pause_started is not None:
                    paused_seconds += (
                        time.monotonic() - pause_started
                    )

                finish_yoga_session(
                    db=db,
                    session=yoga_session,
                    active_seconds=int(session_active_seconds),
                    paused_seconds=int(paused_seconds),
                    status=session_status,
                )

            except Exception:

                db.rollback()

                logger.exception(
                    "Error while finalizing Yoga session."
                )

            finally:
                db.close()
