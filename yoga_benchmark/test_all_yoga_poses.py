
import sys
import csv
import json
import importlib
import inspect
from pathlib import Path

import cv2
import mediapipe as mp


# ==================================================
# PROJECT PATHS
# ==================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent
BACKEND_PATH = PROJECT_ROOT / "backend"
YOGA_PATH = BACKEND_PATH / "app" / "yoga"
POSES_PATH = YOGA_PATH / "Poses"

sys.path.insert(0, str(BACKEND_PATH))


# ==================================================
# ALL 16 POSES
# ==================================================

POSES = [
    ("Triangle", "traingle_pose", "traingle_pose.webp"),
    ("Tree", "Tree_pose", "Tree_pose.jpg"),
    ("T Pose", "T_pose", "T_pose.jpg"),
    ("Crescent Lunge", "Crescent_lunge_pose", "cresent_lunge_pose.webp"),
    ("Warrior", "warrior_pose", "warrior_pose.jpg"),
    ("Warrior 3", "warrior_3_pose", "Warrior_3_pose.jpg"),
    ("Mountain", "mountain_pose", "mountain_pose.webp"),
    ("Bridge", "bridge_pose", "bridge_pose.jpg"),
    ("Cat-Cow", "cat_pose", "cat_pose.jpg"),
    ("Cobra", "cobra_pose", "cobra_pose.jpg"),
    ("Seated Forward Bend", "seated_forward_bent", "seated_forward_bent_pose.jpg"),
    ("Standing Forward Fold", "standing_forward_bent_pose", "standing_forward_bent_pose.jpg"),
    ("Downward Dog", "downward_dog_pose", "downward_facing_dog_pose.jpg"),
    ("Lotus", "lotus_pose", "padmasan.jpg"),
    ("Pigeon", "pigeon_pose", "pigeon_pose.jpg"),
    ("Legs-Up-The-Wall", "legs_wall_pose", "leg_wall.jpg"),
]


# ==================================================
# OUTPUT LOCATIONS
# ==================================================

OUTPUT_CSV = PROJECT_ROOT / "yoga_benchmark" / "yoga_accuracy_results.csv"

OUTPUT_IMAGES = (
    PROJECT_ROOT / "yoga_benchmark" / "annotated_images"
)

OUTPUT_IMAGES.mkdir(parents=True, exist_ok=True)

RESULTS = []


# ==================================================
# LOAD CHECKER AUTOMATICALLY
# ==================================================

def load_checker(module_name):

    module = importlib.import_module(
        f"app.yoga.logic.{module_name}"
    )

    for _, candidate in inspect.getmembers(module, inspect.isclass):

        if candidate.__module__ != module.__name__:
            continue

        if module_name == "lotus_pose":
            if candidate.__name__ == "PadmasanDistanceAngleChecker":
                return candidate()

        required_methods = [
            "process_frame",
            "compute_pose_similarity",
            "generate_feedback"
        ]

        if all(hasattr(candidate, method) for method in required_methods):
            return candidate()

    raise RuntimeError(
        f"No compatible pose checker found in {module_name}.py"
    )


# ==================================================
# SAVE CSV AFTER EACH TEST
# ==================================================

def save_results():

    fieldnames = [
        "pose",
        "landmarks_detected",
        "overall_similarity_percent",
        "joint_similarities",
        "feedback",
        "detected_variation",
        "status"
    ]

    with open(
        OUTPUT_CSV,
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames
        )

        writer.writeheader()
        writer.writerows(RESULTS)


# ==================================================
# COMMON RESULT STRUCTURE
# ==================================================

def create_result(pose_name):

    return {
        "pose": pose_name,
        "landmarks_detected": "NO",
        "overall_similarity_percent": "",
        "joint_similarities": "{}",
        "feedback": "[]",
        "detected_variation": "",
        "status": "ERROR"
    }


# ==================================================
# TEST ONE POSE
# ==================================================

def test_pose(pose_name, module_name, image_name):

    print("\n" + "=" * 60)
    print(f"TESTING: {pose_name.upper()}")
    print("=" * 60)

    checker = None
    result = create_result(pose_name)

    try:

        image_path = POSES_PATH / image_name

        if not image_path.exists():
            raise FileNotFoundError(str(image_path))

        image = cv2.imread(str(image_path))

        if image is None:
            raise ValueError("Unable to load image.")

        checker = load_checker(module_name)

        # Use static-image mode for dataset testing.
        checker.pose.close()

        checker.pose = mp.solutions.pose.Pose(
            static_image_mode=True,
            min_detection_confidence=0.5
        )

        keypoints, landmarks = checker.process_frame(image)

        if keypoints is None:

            print("Landmarks detected: NO")
            result["status"] = "NO LANDMARKS"
            return result

        print("Landmarks detected: YES")
        result["landmarks_detected"] = "YES"

        # --------------------------------------------------
        # LOTUS SPECIAL HANDLING
        # --------------------------------------------------

        if pose_name == "Lotus":

            left_knee, right_knee, ankle_dist, shoulder_diff = (
                checker.analyze_pose(keypoints)
            )

            similarity, joint_similarities = (
                checker.compute_similarity(
                    left_knee,
                    right_knee,
                    ankle_dist,
                    shoulder_diff
                )
            )

            feedback = checker.generate_feedback(
                left_knee,
                right_knee,
                ankle_dist,
                shoulder_diff
            )

            variation = ""

            print(f"Left knee angle: {left_knee:.2f}")
            print(f"Right knee angle: {right_knee:.2f}")
            print(f"Ankle distance: {ankle_dist:.4f}")
            print(f"Shoulder difference: {shoulder_diff:.4f}")

        # --------------------------------------------------
        # CAT-COW SPECIAL HANDLING
        # --------------------------------------------------

        elif pose_name == "Cat-Cow":

            similarity, joint_similarities, variation = (
                checker.compute_pose_similarity(keypoints)
            )

            feedback = checker.generate_feedback(
                similarity,
                joint_similarities,
                variation
            )

            print("Detected variation:", variation)

        # --------------------------------------------------
        # NORMAL POSE CHECKERS
        # --------------------------------------------------

        else:

            similarity, joint_similarities = (
                checker.compute_pose_similarity(keypoints)
            )

            feedback = checker.generate_feedback(
                similarity,
                joint_similarities
            )

            variation = ""

        # --------------------------------------------------
        # DISPLAY RESULTS
        # --------------------------------------------------

        similarity_percent = similarity * 100

        print(f"\nOverall similarity: {similarity_percent:.2f}%")

        print("\nIndividual joint similarities:")

        for joint, score in joint_similarities.items():

            print(f"{joint}: {score * 100:.2f}%")

        print("\nFeedback:")

        for message in feedback:

            print("-", message)

        # --------------------------------------------------
        # STORE RESULTS
        # --------------------------------------------------

        result["overall_similarity_percent"] = (
            f"{similarity_percent:.2f}"
        )

        result["joint_similarities"] = json.dumps({
            joint: round(score * 100, 2)
            for joint, score in joint_similarities.items()
        })

        result["feedback"] = json.dumps(feedback)
        result["detected_variation"] = variation
        result["status"] = "COMPLETED"

        # --------------------------------------------------
        # SAVE ANNOTATED IMAGE
        # --------------------------------------------------

        mp.solutions.drawing_utils.draw_landmarks(
            image,
            landmarks,
            mp.solutions.pose.POSE_CONNECTIONS
        )

        safe_name = pose_name.lower().replace(" ", "_")

        output_image = OUTPUT_IMAGES / f"{safe_name}_result.jpg"

        cv2.imwrite(str(output_image), image)

        print("\nAnnotated image saved:", output_image.name)

        return result

    except Exception as error:

        print("ERROR:", error)

        result["status"] = f"ERROR: {error}"

        return result

    finally:

        if checker is not None:
            checker.pose.close()


# ==================================================
# MAIN
# ==================================================

def main():

    print("\n" + "=" * 60)
    print("CLEARING - COMPLETE YOGA POSE EVALUATION")
    print("=" * 60)

    print("Total poses:", len(POSES))
    print("Testing mode: Static reference images")
    print("Webcam required: NO")

    for index, pose in enumerate(POSES, start=1):

        pose_name, module_name, image_name = pose

        print(f"\nPOSE {index} OF {len(POSES)}")

        result = test_pose(
            pose_name,
            module_name,
            image_name
        )

        RESULTS.append(result)

        # Save immediately after each pose.
        save_results()

    # --------------------------------------------------
    # FINAL SUMMARY
    # --------------------------------------------------

    print("\n" + "=" * 75)
    print("FINAL YOGA EVALUATION SUMMARY")
    print("=" * 75)

    print(
        f"{'POSE':<25}"
        f"{'LANDMARKS':<15}"
        f"{'SIMILARITY':<15}"
        f"{'STATUS'}"
    )

    for result in RESULTS:

        print(
            f"{result['pose']:<25}"
            f"{result['landmarks_detected']:<15}"
            f"{result['overall_similarity_percent']:<15}"
            f"{result['status']}"
        )

    completed = sum(
        1 for result in RESULTS
        if result["status"] == "COMPLETED"
    )

    print("\nCompleted:", completed, "/", len(POSES))

    print("\nCSV saved at:")
    print(OUTPUT_CSV)

    print("\nAnnotated images saved at:")
    print(OUTPUT_IMAGES)

    print("\nEVALUATION FINISHED.")


if __name__ == "__main__":
    main()
