
import sys
from pathlib import Path

import cv2
import mediapipe as mp

PROJECT_ROOT = Path(__file__).resolve().parent.parent
BACKEND_PATH = PROJECT_ROOT / "backend"

sys.path.insert(0, str(BACKEND_PATH))

from app.yoga.logic.traingle_pose import TrianglePoseAngleChecker


def main():
    image_path = (
        BACKEND_PATH / "app" / "yoga" / "Poses" / "traingle_pose.webp"
    )

    if not image_path.exists():
        print("ERROR: Triangle reference image not found:", image_path)
        return

    image = cv2.imread(str(image_path))

    if image is None:
        print("ERROR: Could not load the image.")
        return

    # Create a separate MediaPipe instance for static image testing.
    checker = TrianglePoseAngleChecker()
    checker.pose.close()

    checker.pose = mp.solutions.pose.Pose(
        static_image_mode=True,
        min_detection_confidence=0.5
    )

    try:
        keypoints, landmarks = checker.process_frame(image)

        print("\n===== TRIANGLE POSE TEST =====")

        if keypoints is None:
            print("Landmarks detected: NO")
            print("Similarity: Not available")
            return

        similarity, joint_similarities = (
            checker.compute_pose_similarity(keypoints)
        )

        feedback = checker.generate_feedback(
            similarity, joint_similarities
        )

        print("Landmarks detected: YES")
        print(f"Overall similarity: {similarity * 100:.2f}%")

        print("\nIndividual joint similarities:")
        for joint, score in joint_similarities.items():
            print(f"{joint}: {score * 100:.2f}%")

        print("\nFeedback:")
        for message in feedback:
            print("-", message)

        mp.solutions.drawing_utils.draw_landmarks(
            image,
            landmarks,
            mp.solutions.pose.POSE_CONNECTIONS
        )

        cv2.imshow("Triangle Pose Dataset Test", image)
        print("\nPress any key on the image window to close it.")
        cv2.waitKey(0)

    finally:
        checker.pose.close()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
