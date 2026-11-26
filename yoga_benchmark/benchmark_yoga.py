
import sys
import time
import statistics
from pathlib import Path

import cv2

PROJECT_ROOT = Path(__file__).resolve().parent.parent
BACKEND_PATH = PROJECT_ROOT / "backend"
sys.path.insert(0, str(BACKEND_PATH))

from app.yoga.logic.traingle_pose import TrianglePoseAngleChecker


def benchmark_yoga():
    checker = TrianglePoseAngleChecker()
    camera = cv2.VideoCapture(0)

    if not camera.isOpened():
        print("ERROR: Webcam could not be opened.")
        checker.pose.close()
        return

    processing_times = []
    detected_frames = 0
    total_frames = 0

    print("Yoga benchmark started. Press Q to stop.")

    try:
        while True:
            success, frame = camera.read()

            if not success:
                print("Could not read webcam frame.")
                break

            start = time.perf_counter()

            keypoints, landmarks = checker.process_frame(frame)

            if keypoints is not None:
                detected_frames += 1
                similarity, joint_similarities = (
                    checker.compute_pose_similarity(keypoints)
                )
                checker.generate_feedback(
                    similarity, joint_similarities
                )

            elapsed = time.perf_counter() - start
            processing_times.append(elapsed)
            total_frames += 1

            fps = 1 / elapsed if elapsed > 0 else 0

            cv2.putText(
                frame,
                f"Processing FPS: {fps:.2f}",
                (20, 35),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 255, 0),
                2
            )

            cv2.imshow("Yoga Benchmark", frame)

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

    finally:
        camera.release()
        checker.pose.close()
        cv2.destroyAllWindows()

    if not processing_times:
        print("No frames were processed.")
        return

    average_time = statistics.mean(processing_times)

    print("\n===== YOGA BENCHMARK RESULTS =====")
    print("Total frames:", total_frames)
    print("Detected frames:", detected_frames)
    print(
        "Detection rate:",
        f"{detected_frames / total_frames * 100:.2f}%"
    )
    print(
        "Average processing time:",
        f"{average_time * 1000:.2f} ms"
    )
    print("Average processing FPS:", f"{1 / average_time:.2f}")
    print(
        "Minimum processing time:",
        f"{min(processing_times) * 1000:.2f} ms"
    )
    print(
        "Maximum processing time:",
        f"{max(processing_times) * 1000:.2f} ms"
    )
    print("==================================")


if __name__ == "__main__":
    benchmark_yoga()
