
/* ==========================================================================
   Clearing — yoga.js
   Backend-integrated Yoga sessions
   - Automated and Manual modes
   - Weighted exercise allocation from backend
   - Pre and post assessments
   - MediaPipe camera processing through WebSocket
   - Pause, resume and exercise progression
   - Similarity tracking
   ========================================================================== */

document.addEventListener("DOMContentLoaded", () => {

  // =========================================================
  // 1. DOM ELEMENTS
  // =========================================================

  const startButton = document.getElementById("yoga-start-btn");
  const stopButton = document.getElementById("yoga-stop-btn");

  const practiceModeSelect =
    document.getElementById("yoga-practice-mode");

  const exerciseSelect =
    document.getElementById("yoga-exercise-select");

  const video = document.getElementById("yoga-camera");
  const canvas = document.getElementById("yoga-canvas");
  const cameraContainer =
    document.getElementById("yoga-camera-container");

  const status = document.getElementById("yoga-status");
  const similarity = document.getElementById("yoga-similarity");
  const feedback = document.getElementById("yoga-feedback");

  const angleContainer =
    document.getElementById("yoga-joint-angles");

  const annotatedImage =
    document.getElementById("yoga-annotated-frame");

  const timerInput =
    document.getElementById("yoga-timer-minutes");

  const timerDisplay =
    document.getElementById("yoga-timer-display");

  const timerStart =
    document.getElementById("yoga-timer-start");

  const timerPause =
    document.getElementById("yoga-timer-pause");

  const timerReset =
    document.getElementById("yoga-timer-reset");

  const timerStatus =
    document.getElementById("yoga-timer-status");

  const similarityTableBody =
    document.getElementById("yoga-similarity-table-body");

  const finalSummary =
    document.getElementById("yoga-final-summary");

  const averageElement =
    document.getElementById("yoga-average-similarity");

  const highestElement =
    document.getElementById("yoga-highest-similarity");

  const lowestElement =
    document.getElementById("yoga-lowest-similarity");

  const sampleCountElement =
    document.getElementById("yoga-sample-count");

  const preAssessmentSection =
    document.getElementById("yoga-pre-assessment");

  const postAssessmentSection =
    document.getElementById("yoga-post-assessment");

  const comparisonContainer =
    document.getElementById("yoga-assessment-comparison");

  const postAssessmentButton =
    document.getElementById("yoga-submit-post-assessment");

  const sessionConfiguration =
    document.getElementById("yoga-session-configuration");
    // YOGA SESSION REPORT
const yogaReport = document.getElementById("yoga-session-report");
const reportPrintButton = document.getElementById("yoga-report-print-btn");


  // =========================================================
  // 2. REQUIRED ELEMENT CHECK
  // =========================================================

  if (
    !startButton ||
    !stopButton ||
    !practiceModeSelect ||
    !exerciseSelect ||
    !video ||
    !canvas ||
    !cameraContainer ||
    !status ||
    !similarity ||
    !feedback
  ) {
    console.error(
      "Yoga UI elements are missing from activities.html."
    );
    return;
  }

  const context = canvas.getContext("2d");

  // =========================================================
  // MISSING CAMERA AND WEBSOCKET HELPERS
  // =========================================================

  function getWebSocketURL() {
    return API_BASE_URL.replace(/^http/, "ws") + "/api/yoga/ws";
  }

  function startFrameSending() {
    if (frameTimer !== null) return;

    frameTimer = setInterval(() => {
      if (
        !socket ||
        socket.readyState !== WebSocket.OPEN ||
        video.readyState < 2 ||
        !video.videoWidth ||
        frameBusy
      ) {
        return;
      }

      frameBusy = true;

      canvas.width = FRAME_WIDTH;
      canvas.height = FRAME_HEIGHT;

      context.drawImage(
        video,
        0,
        0,
        FRAME_WIDTH,
        FRAME_HEIGHT
      );

      canvas.toBlob(
        blob => {
          try {
            if (
              blob &&
              socket &&
              socket.readyState === WebSocket.OPEN
            ) {
              socket.send(blob);
            }
          } finally {
            frameBusy = false;
          }
        },
        "image/jpeg",
        JPEG_QUALITY
      );
    }, FRAME_INTERVAL);
  }

  function stopFrameSending() {
    if (frameTimer !== null) {
      clearInterval(frameTimer);
      frameTimer = null;
    }

    frameBusy = false;
  }

  function stopCamera() {
    if (stream) {
      stream.getTracks().forEach(track => track.stop());
      stream = null;
    }

    if (video) {
      video.pause();
      video.srcObject = null;
    }
  }

  function displayJointAngles(angles) {
    if (!angleContainer || !angles) return;

    angleContainer.replaceChildren();

    Object.entries(angles).forEach(([joint, angle]) => {
      const line = document.createElement("p");
      line.textContent = `${joint}: ${angle}`;
      angleContainer.appendChild(line);
    });
  }



  // =========================================================
  // 3. CONFIGURATION
  // =========================================================

  const FRAME_INTERVAL = 150;
  const FRAME_WIDTH = 480;
  const FRAME_HEIGHT = 360;
  const JPEG_QUALITY = 0.6;

  const SIMILARITY_SAMPLE_INTERVAL = 20;
  const MAX_FEEDBACK_AGE = 10000;

  const ASSESSMENT_FIELDS = [
    "stress",
    "anxiety",
    "energy",
    "sleep",
    "motivation",
    "mood"
  ];


  // =========================================================
  // 4. SESSION STATE
  // =========================================================

  let stream = null;
  let socket = null;

  let frameTimer = null;
  let frameBusy = false;

  let sessionStarting = false;
  let sessionRunning = false;
  let sessionPaused = false;

  // Kept in memory only. Yoga session data is stored by backend.
  let currentSessionId = null;
  let sessionStartedAt = null;
let sessionPracticeMode = null;
let stopRequested = false;

  let currentExerciseIndex = 0;
  let sessionExercises = [];

  let configuredDurationSeconds = 300;
  let remainingSeconds = 300;
  let elapsedSeconds = 0;

  let timerInterval = null;
  let timerRunning = false;
  let timerLastStartedAt = null;

  let nextSampleAt = SIMILARITY_SAMPLE_INTERVAL;

  let similaritySamples = [];
  let latestSimilarityScore = null;
  let latestSimilarityTimestamp = null;

  let similaritySamplingInterval = null;

  let postAssessmentSubmitted = false;


  // =========================================================
  // 5. YOGA REFERENCE DATA
  // =========================================================

  const YOGA_REFERENCE_DATA = {

    "Triangle": {
      image: "traingle_pose.webp",
      name: "Triangle Pose",
      instructions:
        "Stand with your feet wide apart. Turn one foot outward, extend your arms, and reach one hand toward your shin while raising the other arm."
    },

    "Tree": {
      image: "Tree_pose.jpg",
      name: "Tree Pose",
      instructions:
        "Stand on one foot. Place the other foot against your inner calf or thigh, bring your palms together, and maintain your balance."
    },

    "T": {
      image: "T_pose.jpg",
      name: "T Pose",
      instructions:
        "Stand upright with both arms extended straight out to your sides at shoulder height. Keep your arms level and your body balanced."
    },

    "Crescent_lunge": {
      image: "cresent_lunge_pose.webp",
      name: "Crescent Lunge",
      instructions:
        "Step one foot forward and bend the front knee. Extend the back leg and raise both arms overhead."
    },

    "Warrior": {
      image: "warrior_pose.jpg",
      name: "Warrior Pose",
      instructions:
        "Take a wide stance, bend your front knee, keep your back leg extended, and stretch your arms outward."
    },

    "Warrior 3": {
      image: "Warrior_3_pose.jpg",
      name: "Warrior 3",
      instructions:
        "Balance on one leg while extending the other leg backward. Lean your torso forward and keep your body aligned."
    },

    "Mountain": {
      image: "mountain_pose.webp",
      name: "Mountain Pose",
      instructions:
        "Stand tall with your feet grounded, shoulders relaxed, arms by your sides, and spine straight. Breathe steadily."
    },

    "Bridge": {
      image: "bridge_pose.jpg",
      name: "Bridge Pose",
      instructions:
        "Lie on your back with knees bent and feet flat. Lift your hips while keeping your shoulders grounded."
    },

    "Cat-Cow": {
      image: "cat_pose.jpg",
      name: "Cat-Cow Pose",
      instructions:
        "Begin on your hands and knees. Alternate between rounding your back upward and gently lowering your belly while lifting your chest."
    },

    "Cobra": {
      image: "cobra_pose.jpg",
      name: "Cobra Pose",
      instructions:
        "Lie on your stomach, place your palms beneath your shoulders, and gently lift your chest while keeping your hips grounded."
    },

    "Seated": {
      image: "seated_forward_bent_pose.jpg",
      name: "Seated Forward Bend",
      instructions:
        "Sit with your legs extended. Lengthen your spine and gently fold forward toward your feet without forcing the stretch."
    },

    "Standing": {
      image: "standing_forward_bent_pose.jpg",
      name: "Standing Forward Fold",
      instructions:
        "Stand upright and gently fold forward from your hips. Relax your neck and avoid forcing your knees straight."
    },

    "Downward Dog": {
      image: "downward_facing_dog_pose.jpg",
      name: "Downward Dog",
      instructions:
        "Place your hands and feet on the floor, lift your hips upward, and form an inverted V shape. Keep your spine lengthened."
    },

    "Lotus": {
      image: "padmasan.jpg",
      name: "Lotus Pose",
      instructions:
        "Sit upright and cross your legs comfortably. Place your hands on your knees and breathe calmly. Never force your knees."
    },

    "Pigeon": {
      image: "pigeon_pose.jpg",
      name: "Pigeon Pose",
      instructions:
        "Bring one knee forward and extend the opposite leg behind you. Keep your hips comfortable and supported."
    },

    "Legs-Up-The-Wall": {
      image: "leg_wall.jpg",
      name: "Legs Up the Wall",
      instructions:
        "Lie on your back near a wall and extend your legs upward against it. Relax your arms and breathe slowly."
    }
  };


  // =========================================================
  // 6. GENERAL UI HELPERS
  // =========================================================

  function setStatus(message, isError = false) {
    status.textContent = message;

    status.style.color = isError
      ? "var(--color-danger, #dc5555)"
      : "";
  }
function showTimerStatus(message) {
    if (timerStatus) {
      timerStatus.textContent = message;
    }
  }

  function updateButtons() {
    startButton.disabled =
        sessionStarting || sessionRunning;

    // Stop button must remain available even after the session ends.
stopButton.disabled = false;

    exerciseSelect.disabled = sessionRunning;
    practiceModeSelect.disabled = sessionRunning;

    const manualControls = document.getElementById(
        "yoga-manual-controls"
    );

    const sessionProgress = document.getElementById(
        "yoga-session-progress"
    );

    const nextExerciseButton = document.getElementById(
        "yoga-next-exercise-btn"
    );

    const selectExerciseButton = document.getElementById(
        "yoga-select-exercise-btn"
    );

    const manualExerciseSelect = document.getElementById(
        "yoga-manual-exercise-select"
    );

    if (sessionProgress) {
        sessionProgress.hidden = !sessionRunning;
    }

    if (manualControls) {
        manualControls.hidden =
            !sessionRunning ||
            practiceModeSelect.value !== "manual";
    }

    if (nextExerciseButton) {
        nextExerciseButton.disabled =
            !sessionRunning || sessionPaused;
    }

    if (selectExerciseButton) {
        selectExerciseButton.disabled =
            !sessionRunning ||
            sessionPaused ||
            !manualExerciseSelect ||
            !manualExerciseSelect.value;
    }

    if (manualExerciseSelect) {
        manualExerciseSelect.disabled =
            !sessionRunning || sessionPaused;
    }

    if (timerStart) {
        timerStart.disabled =
            !sessionRunning || timerRunning || sessionPaused;
    }

    if (timerPause) {
        timerPause.disabled =
            !sessionRunning || !timerRunning;
    }
}


  function showSection(element, visible) {
    if (element) {
      element.hidden = !visible;
    }
  }


  // =========================================================
  // 7. REFERENCE POSE DISPLAY
  // =========================================================

  function updateYogaReference(poseType) {
    const pose = YOGA_REFERENCE_DATA[poseType];

    if (!pose) return;

    const image =
      document.getElementById("yoga-reference-image");

    const name =
      document.getElementById("yoga-reference-name");

    const instructions =
      document.getElementById("yoga-reference-instructions");

    if (image) {
      image.src =
        `${API_BASE_URL}/yoga-poses/${encodeURIComponent(pose.image)}`;

      image.alt = `${pose.name} reference`;
    }

    if (name) {
      name.textContent = pose.name;
    }

    if (instructions) {
      instructions.textContent = pose.instructions;
    }
  }


  // =========================================================
  // 8. SELECTED EXERCISES
  // =========================================================


function getSelectedExercises() {
    if (!exerciseSelect) {
        console.error("Yoga exercise selector was not found.");
        return [];
    }

    // Read every option that the user has actually selected.
    const selectedOptions = Array.from(exerciseSelect.options)
        .filter(option => option.selected);

    // Convert labels and values into the canonical backend pose keys.
    const normalize = value =>
        String(value || "")
            .trim()
            .toLowerCase()
            .replace(/[_-]+/g, " ")
            .replace(/\s+/g, " ");

    const selectedExercises = selectedOptions
        .map(option => {
            const value = option.value.trim();
            const label = option.textContent.trim();

            // Prefer an exact canonical pose key.
            if (Object.prototype.hasOwnProperty.call(
                YOGA_REFERENCE_DATA, value
            )) {
                return value;
            }

            // Otherwise match the visible exercise name.
            const matchedKey = Object.keys(YOGA_REFERENCE_DATA)
                .find(key => {
                    return (
                        normalize(key) === normalize(label) ||
                        normalize(YOGA_REFERENCE_DATA[key].name) ===
                            normalize(label) ||
                        normalize(key) === normalize(value)
                    );
                });

            return matchedKey || value || label;
        })
        .filter(Boolean);

    // Remove duplicate selections while preserving their order.
    const uniqueExercises = [...new Set(selectedExercises)];

    console.log(
        "Selected Yoga exercises:",
        uniqueExercises
    );

    return uniqueExercises;
}


  function getPracticeMode() {
    return practiceModeSelect.value;
  }

  function populateManualExerciseOptions() {
    const select = document.getElementById(
      "yoga-manual-exercise-select"
    );

    if (!select) return;

    select.replaceChildren();

    const placeholder = document.createElement("option");
    placeholder.value = "";
    placeholder.textContent = "Choose an exercise";

    select.appendChild(placeholder);

    sessionExercises.forEach((exercise, index) => {
      if (index <= currentExerciseIndex) return;

      if (exercise.status && exercise.status !== "pending") {
        return;
      }

      const option = document.createElement("option");
      option.value = String(index);

      option.textContent =
        YOGA_REFERENCE_DATA[exercise.pose_type]?.name ||
        exercise.pose_type;

      select.appendChild(option);
    });
  }


  function getConfiguredDuration() {
    const minutes = Number(timerInput?.value);

    if (
      !Number.isInteger(minutes) ||
      minutes < 1 ||
      minutes > 120
    ) {
      throw new Error(
        "Please select a session duration between 1 and 120 minutes."
      );
    }

    return minutes * 60;
  }

  function displayExerciseAllocation(exercises) {
    const existing =
      document.getElementById("yoga-exercise-allocation");

    if (existing) {
      existing.remove();
    }

    const container = document.createElement("div");

    container.id = "yoga-exercise-allocation";
    container.style.marginTop = "12px";

    const heading = document.createElement("h4");
    heading.textContent = "Your exercise schedule";

    container.appendChild(heading);

    exercises.forEach((exercise, index) => {
      const row = document.createElement("p");

      const minutes = Math.floor(
        exercise.planned_duration_seconds / 60
      );

      const seconds =
        exercise.planned_duration_seconds % 60;

      const poseName =
        YOGA_REFERENCE_DATA[exercise.pose_type]?.name ||
        exercise.pose_type;

      row.textContent =
        `${index + 1}. ${poseName} — ${minutes}m ${seconds}s`;

      container.appendChild(row);
    });

    if (sessionConfiguration) {
      sessionConfiguration.appendChild(container);
    }
  }


  // =========================================================
  // 9. ASSESSMENT HELPERS
  // =========================================================

  function readAssessment(prefix) {
    const result = {};

    ASSESSMENT_FIELDS.forEach(field => {
      const element = document.getElementById(
        `${prefix}-${field}`
      );

      if (!element) {
        throw new Error(
          `Missing assessment field: ${prefix}-${field}`
        );
      }

      const value = Number(element.value);

      if (
        !Number.isInteger(value) ||
        value < 1 ||
        value > 10
      ) {
        throw new Error(
          `Please enter a valid ${field} score between 1 and 10.`
        );
      }

      result[`${field}_score`] = value;
    });

    return result;
  }

  function resetAssessments() {
    postAssessmentSubmitted = false;

    showSection(preAssessmentSection, true);
    showSection(postAssessmentSection, false);

    if (comparisonContainer) {
      comparisonContainer.replaceChildren();
    }
  }

  function renderComparison(comparison) {
    if (!comparisonContainer) return;

    comparisonContainer.replaceChildren();

    const heading = document.createElement("h3");
    heading.textContent = "Your Yoga session comparison";

    comparisonContainer.appendChild(heading);

    if (!comparison.comparison_available) {
      const message = document.createElement("p");

      message.textContent =
        "Your post-assessment has not been submitted yet.";

      comparisonContainer.appendChild(message);
      return;
    }

    const table = document.createElement("table");

    const header = document.createElement("tr");

    ["Assessment", "Before", "After", "Change"].forEach(label => {
      const th = document.createElement("th");
      th.textContent = label;
      header.appendChild(th);
    });

    table.appendChild(header);

    const labels = {
      stress_score: "Stress",
      anxiety_score: "Anxiety",
      energy_score: "Energy",
      sleep_score: "Sleep",
      motivation_score: "Motivation",
      mood_score: "Overall Mood"
    };

    Object.entries(labels).forEach(([key, label]) => {
      const row = document.createElement("tr");

      const values = [
        label,
        comparison.pre_assessment[key],
        comparison.post_assessment[key],
        comparison.changes[key]
      ];

      values.forEach(value => {
        const cell = document.createElement("td");

        cell.textContent =
          typeof value === "number" && value > 0 &&
          values.indexOf(value) === 3
            ? `+${value}`
            : String(value);

        row.appendChild(cell);
      });

      table.appendChild(row);
    });

    comparisonContainer.appendChild(table);

    const note = document.createElement("p");

    note.textContent =
      comparison.interpretation ||
      "These are self-reported changes, not proof of causation.";

    comparisonContainer.appendChild(note);
  }
  // =========================================================
// YOGA SESSION REPORT GENERATION
// =========================================================

function generateYogaReport() {
    if (!yogaReport) {
        console.error("Yoga report section is missing from HTML.");
        return;
    }

    const durationUsed = elapsedSeconds;
    const minutes = Math.floor(durationUsed / 60);
    const seconds = durationUsed % 60;

    const scores = similaritySamples.map(sample => sample.score);

    const average = scores.length
        ? scores.reduce((sum, score) => sum + score, 0) / scores.length
        : null;

    const highest = scores.length ? Math.max(...scores) : null;
    const lowest = scores.length ? Math.min(...scores) : null;

    const setReportValue = (id, value) => {
        const element = document.getElementById(id);
        if (element) element.textContent = value;
    };
    // Logged-in account details
const user = (typeof Utils !== "undefined" && Utils.storageGet)
    ? (Utils.storageGet("user") || {})
    : {};

const userName =
    user.full_name || user.name || user.username || "Unavailable";

const userEmail = user.email || "Unavailable";

setReportValue("yoga-report-user-name", userName);
setReportValue("yoga-report-user-email", userEmail);

setReportValue(
    "yoga-report-session-id",
    currentSessionId || "Unavailable"
);

setReportValue(
    "yoga-report-practice-mode",
    sessionPracticeMode === "manual"
        ? "Manual"
        : sessionPracticeMode === "automated"
            ? "Automated"
            : "Unavailable"
);

const sessionDate = sessionStartedAt || new Date();

setReportValue(
    "yoga-report-date",
    `Session date: ${sessionDate.toLocaleString()}`
);

    setReportValue(
        "yoga-report-date",
        `Session date: ${new Date().toLocaleString()}`
    );

    setReportValue(
        "yoga-report-duration",
        `${minutes} min ${seconds} sec`
    );

    setReportValue(
        "yoga-report-exercise-count",
        String(sessionExercises.length)
    );

    setReportValue(
        "yoga-report-average",
        average === null ? "N/A" : `${average.toFixed(2)}%`
    );

    setReportValue(
        "yoga-report-samples",
        String(scores.length)
    );

    setReportValue(
        "yoga-report-highest",
        highest === null ? "N/A" : `${highest.toFixed(2)}%`
    );

    setReportValue(
        "yoga-report-lowest",
        lowest === null ? "N/A" : `${lowest.toFixed(2)}%`
    );

    const exerciseNames = sessionExercises.map(exercise => {
        return YOGA_REFERENCE_DATA[exercise.pose_type]?.name
            || exercise.pose_type;
    });

    setReportValue(
        "yoga-report-exercises",
        exerciseNames.length
            ? exerciseNames.join(" • ")
            : "No exercise information available."
    );

    // Populate actual recorded similarity readings.
    const reportTableBody = document.getElementById(
        "yoga-report-similarity-body"
    );

    if (reportTableBody) {
        reportTableBody.replaceChildren();

        if (!similaritySamples.length) {
            const row = document.createElement("tr");
            const cell = document.createElement("td");

            cell.colSpan = 2;
            cell.textContent = "No valid similarity readings were recorded.";

            row.appendChild(cell);
            reportTableBody.appendChild(row);
        } else {
            similaritySamples.forEach(sample => {
                const row = document.createElement("tr");

                const timeCell = document.createElement("td");
                const scoreCell = document.createElement("td");

                timeCell.textContent = formatTime(sample.elapsedSeconds);
                scoreCell.textContent = `${sample.score.toFixed(2)}%`;

                row.append(timeCell, scoreCell);
                reportTableBody.appendChild(row);
            });
        }
    }

    yogaReport.hidden = false;

    console.log("Yoga report generated:", {
        durationUsed,
        exercises: exerciseNames,
        similaritySamples
    });
}

  async function submitPostAssessment() {
    if (!currentSessionId) {
        setStatus(
            "No Yoga session is available for this assessment.",
            true
        );
        return;
    }

    if (postAssessmentSubmitted) return;

    try {
        const assessment = readAssessment("post");

        postAssessmentButton.disabled = true;

        await Api.saveYogaPostAssessment(
            currentSessionId,
            assessment
        );

        postAssessmentSubmitted = true;

        const comparison = await Api.getYogaComparison(
            currentSessionId
        );

        // Display the actual before-and-after comparison.
        renderComparison(comparison);

        // Keep the report visible after saving the assessment.
        if (yogaReport) {
            yogaReport.hidden = false;
        }

        showSection(postAssessmentSection, false);

        setStatus(
            "Your Yoga report is ready. Your assessment has been saved."
        );

        if (yogaReport) {
            yogaReport.scrollIntoView({
                behavior: "smooth",
                block: "start"
            });
        }

    } catch (error) {
        console.error(error);

        setStatus(
            error.message || "Could not save your assessment.",
            true
        );

        if (postAssessmentButton) {
            postAssessmentButton.disabled = false;
        }
    }
}

  // =========================================================
  // 12. SIMILARITY TRACKING
  // =========================================================

  function formatTime(seconds) {
    const minutes = Math.floor(seconds / 60);
    const secs = seconds % 60;

    return (
      `${String(minutes).padStart(2, "0")}:` +
      `${String(secs).padStart(2, "0")}`
    );
  }

  function clearSimilarityResults() {
    stopSimilaritySampling();

    similaritySamples = [];

    latestSimilarityScore = null;
    latestSimilarityTimestamp = null;

    elapsedSeconds = 0;
    nextSampleAt = SIMILARITY_SAMPLE_INTERVAL;

    if (similarity) {
      similarity.textContent = "--";
    }

    if (similarityTableBody) {
      similarityTableBody.replaceChildren();

      const row = document.createElement("tr");
      const cell = document.createElement("td");

      cell.colSpan = 3;

      cell.textContent =
        "No readings yet. Start your Yoga session.";

      row.appendChild(cell);
      similarityTableBody.appendChild(row);
    }

    if (finalSummary) {
      finalSummary.hidden = true;
    }
  }

  function recordSimilaritySample(sampleTime) {
    if (!similarityTableBody) return;

    const firstRow =
      similarityTableBody.querySelector("tr");

    if (
      firstRow &&
      firstRow.querySelector("td[colspan='3']")
    ) {
      similarityTableBody.replaceChildren();
    }

    const row = document.createElement("tr");

    const timeCell = document.createElement("td");
    const scoreCell = document.createElement("td");
    const statusCell = document.createElement("td");

    timeCell.textContent = formatTime(sampleTime);

    const feedbackIsFresh =
      latestSimilarityScore !== null &&
      latestSimilarityTimestamp !== null &&
      Date.now() - latestSimilarityTimestamp <= MAX_FEEDBACK_AGE;

    if (feedbackIsFresh) {
      scoreCell.textContent =
        `${latestSimilarityScore.toFixed(2)}%`;

      statusCell.textContent = "Recorded";

      similaritySamples.push({
        elapsedSeconds: sampleTime,
        score: latestSimilarityScore
      });

    } else {
      scoreCell.textContent = "--";
      statusCell.textContent = "No valid reading";
    }

    row.append(
      timeCell,
      scoreCell,
      statusCell
    );

    similarityTableBody.appendChild(row);
  }


function startSimilaritySampling() {
    stopSimilaritySampling();

    similaritySamplingInterval = setInterval(() => {
      if (!timerRunning || sessionPaused) return;

      const currentElapsedSeconds = Math.min(
        configuredDurationSeconds,
        elapsedSeconds +
          Math.floor((Date.now() - timerLastStartedAt) / 1000)
      );

      while (nextSampleAt <= currentElapsedSeconds) {
        recordSimilaritySample(nextSampleAt);

        nextSampleAt += SIMILARITY_SAMPLE_INTERVAL;
      }

    }, 1000);
}


  function stopSimilaritySampling() {
    if (similaritySamplingInterval !== null) {
      clearInterval(similaritySamplingInterval);
      similaritySamplingInterval = null;
    }
  }

  function showSessionSummary() {
    stopSimilaritySampling();

    if (!finalSummary) return;

    finalSummary.hidden = false;

    const scores = similaritySamples.map(
      sample => sample.score
    );

    if (!scores.length) {
      if (averageElement) averageElement.textContent = "N/A";
      if (highestElement) highestElement.textContent = "N/A";
      if (lowestElement) lowestElement.textContent = "N/A";

      if (sampleCountElement) {
        sampleCountElement.textContent = "0";
      }

      return;
    }

    const average =
      scores.reduce((sum, score) => sum + score, 0) /
      scores.length;

    if (averageElement) {
      averageElement.textContent =
        `${average.toFixed(2)}%`;
    }

    if (highestElement) {
      highestElement.textContent =
        `${Math.max(...scores).toFixed(2)}%`;
    }

    if (lowestElement) {
      lowestElement.textContent =
        `${Math.min(...scores).toFixed(2)}%`;
    }

    if (sampleCountElement) {
      sampleCountElement.textContent =
        String(scores.length);
    }
  }


  // =========================================================
  // 13. TIMER
  // =========================================================

  function updateTimerDisplay() {
    if (timerDisplay) {
      timerDisplay.textContent =
        formatTime(remainingSeconds);
    }
  }

  function stopTimerInterval() {
    if (timerInterval !== null) {
      clearInterval(timerInterval);
      timerInterval = null;
    }
  }

  function updateTimerFromClock() {
    if (!timerRunning || !timerLastStartedAt) return;

    const currentRunSeconds = Math.floor(
      (Date.now() - timerLastStartedAt) / 1000
    );

    const totalElapsed = elapsedSeconds + currentRunSeconds;

    remainingSeconds = Math.max(
      0,
      configuredDurationSeconds - totalElapsed
    );

    updateTimerDisplay();

    if (remainingSeconds <= 0) {
      stopTimerInterval();
      finishSession("completed");
    }
  }

  function startTimer() {
    if (timerRunning || !sessionRunning || sessionPaused) {
      return;
    }

    timerRunning = true;
    timerLastStartedAt = Date.now();

    timerInterval = setInterval(
      updateTimerFromClock,
      250
    );

    startSimilaritySampling();

    updateButtons();

    showTimerStatus("Your Yoga session is in progress.");
  }

  function pauseTimerLocally() {
    if (!timerRunning) return;

    const currentRunSeconds = Math.floor(
      (Date.now() - timerLastStartedAt) / 1000
    );

    elapsedSeconds += currentRunSeconds;

    remainingSeconds = Math.max(
      0,
      configuredDurationSeconds - elapsedSeconds
    );

    timerRunning = false;
    timerLastStartedAt = null;

    stopTimerInterval();
    stopSimilaritySampling();

    updateTimerDisplay();
  }

  function resumeTimerLocally() {
    if (timerRunning || !sessionRunning) return;

    startTimer();
  }


  // =========================================================
  // 14. WEBSOCKET CONTROL MESSAGES
  // =========================================================

  function sendCommand(command, extra = {}) {
    if (
      !socket ||
      socket.readyState !== WebSocket.OPEN
    ) {
      throw new Error(
        "Yoga connection is not active."
      );
    }

    socket.send(JSON.stringify({
      command,
      ...extra
    }));
  }

  function pauseSession() {
    if (!sessionRunning || sessionPaused) return;

    try {
      sendCommand("pause");

      pauseTimerLocally();

      sessionPaused = true;

      stopFrameSending();

      updateButtons();

      showTimerStatus("Yoga session paused.");

      setStatus("Your Yoga session is paused.");

    } catch (error) {
      setStatus(error.message, true);
    }
  }

  function resumeSession() {
    if (!sessionRunning || !sessionPaused) return;

    try {
      sendCommand("resume");

      sessionPaused = false;

      resumeTimerLocally();

      startFrameSending();

      updateButtons();

      showTimerStatus("Your Yoga session has resumed.");

      setStatus("Your Yoga session has resumed.");

    } catch (error) {
      setStatus(error.message, true);
    }
  }

  function moveToNextExercise() {
    if (!sessionRunning || sessionPaused) return;

    try {
      sendCommand("next_exercise");

      setStatus("Moving to the next Yoga exercise...");

    } catch (error) {
      setStatus(error.message, true);
    }
  }


  // =========================================================
  // 15. SERVER MESSAGE HANDLING
  // =========================================================


  function handleServerMessage(event) {
    console.log("YOGA SERVER MESSAGE RECEIVED:", event.data);
    let data;

    try {
      data = JSON.parse(event.data);
    } catch {
      return;
    }

    if (data.error) {
      feedback.textContent = data.error;
      return;
    }

    // Initial WebSocket connection
    if (data.status === "connected") {
      sessionStarting = false;
      sessionRunning = true;

      currentExerciseIndex = data.exercise_index || 0;

      updateButtons();
      updateYogaReference(data.pose_type);
      populateManualExerciseOptions();

      const currentExerciseDisplay = document.getElementById(
        "yoga-current-exercise"
      );

      const exerciseProgressDisplay = document.getElementById(
        "yoga-exercise-progress"
      );

      if (currentExerciseDisplay) {
        currentExerciseDisplay.textContent =
          data.pose_type.replace(/_/g, " ");
      }

      if (exerciseProgressDisplay) {
        exerciseProgressDisplay.textContent =
          `Exercise ${currentExerciseIndex + 1} of ${data.total_exercises}`;
      }

      setStatus(
        `Practising ${data.pose_type}. Your session is live.`
      );
      if (!timerRunning) {
    startTimer();
}

      startFrameSending();
      return;
    }

    // Pause acknowledgement
    if (data.status === "paused") {
      sessionPaused = true;
      pauseTimerLocally();
      updateButtons();
      return;
    }

    // Resume acknowledgement
    if (data.status === "resumed") {
      sessionPaused = false;
      resumeTimerLocally();
      updateButtons();
      return;
    }
    if (data.status === "session_completed") {
     setStatus("All Yoga exercises completed successfully.");
     finishSession("completed");
     return;
}

    // Exercise changed
    if (data.status === "pose_changed") {
      currentExerciseIndex = data.exercise_index;

      populateManualExerciseOptions();
      updateYogaReference(data.pose_type);

      const currentExerciseDisplay = document.getElementById(
        "yoga-current-exercise"
      );

      const exerciseProgressDisplay = document.getElementById(
        "yoga-exercise-progress"
      );

      if (currentExerciseDisplay) {
        currentExerciseDisplay.textContent =
          data.pose_type.replace(/_/g, " ");
      }

      if (exerciseProgressDisplay) {
        exerciseProgressDisplay.textContent =
          `Exercise ${currentExerciseIndex + 1} of ${data.total_exercises}`;
      }

      setStatus(
        `Exercise ${currentExerciseIndex + 1} of ${data.total_exercises}: Now practising ${data.pose_type}.`
      );

      updateButtons();
      return;
    }

    // Camera feedback
    if (data.feedback) {
      const rawSimilarity =
        Number(data.feedback.similarity);

      const percentage = rawSimilarity * 100;

      if (
        Number.isFinite(percentage) &&
        percentage >= 0 &&
        percentage <= 100
      ) {
        latestSimilarityScore =
          Number(percentage.toFixed(2));

        latestSimilarityTimestamp = Date.now();

        similarity.textContent =
          `${latestSimilarityScore.toFixed(2)}%`;
      }

      const correction =
        data.feedback.feedback_text ||
        "Keep practising gently.";

      feedback.textContent = correction
        .replace(
          /^Similarity:\s*\d+(?:\.\d+)?%\s*/i,
          ""
        )
        .trim();

      displayJointAngles(
        data.feedback.joint_angles
      );

      if (data.frame && annotatedImage) {
        annotatedImage.src =
          `data:image/jpeg;base64,${data.frame}`;
      }
    }
  }

  // =========================================================
  // 16. SESSION CLEANUP
  // =========================================================

  function cleanupCamera() {
    // Stop sending camera frames.
    stopFrameSending();

    // Stop every webcam track.
    stopCamera();

    // Clear the camera preview.
    if (video) {
        video.removeAttribute("src");
        video.srcObject = null;
        video.load();
    }

    // Clear the annotated image.
    if (annotatedImage) {
        annotatedImage.src = "";
    }

    // Hide the camera area after stopping.
    if (cameraContainer) {
        cameraContainer.style.display = "none";
    }

    // Clear the drawing canvas.
    if (context) {
        context.clearRect(0, 0, canvas.width, canvas.height);
    }

    frameBusy = false;
}

  function cleanupSocket() {
    const oldSocket = socket;

    socket = null;

    if (
      oldSocket &&
      oldSocket.readyState < WebSocket.CLOSING
    ) {
      oldSocket.close();
    }
  }

  function resetSessionState() {
    sessionStarting = false;
    sessionRunning = false;
    sessionPaused = false;

    timerRunning = false;
    timerLastStartedAt = null;

    stopTimerInterval();
    stopSimilaritySampling();

    cleanupCamera();
    cleanupSocket();

    updateButtons();
  }


  // =========================================================
  // 17. CREATE BACKEND SESSION
  // =========================================================

  async function createBackendSession() {
    const practiceMode = getPracticeMode();

    const exercises = getSelectedExercises();

    const totalDurationSeconds =
      getConfiguredDuration();

    if (!exercises.length) {
      throw new Error(
        "Please select at least one Yoga exercise."
      );
    }

    if (
      exercises.length * 30 >
      totalDurationSeconds
    ) {
      throw new Error(
        "Please increase your session duration or select fewer exercises. Each exercise needs at least 30 seconds."
      );
    }

    const preAssessment = readAssessment("pre");

    const result = await Api.createYogaSession({
      practiceMode,
      totalDurationSeconds,
      exercises,
      preAssessment
    });

    if (!result.session_id) {
      throw new Error(
        "The backend did not return a Yoga session ID."
      );
    }

    currentSessionId = result.session_id;
    sessionStartedAt = new Date();
sessionPracticeMode = practiceMode;

    sessionExercises = result.exercises || [];
    currentExerciseIndex = 0;

displayExerciseAllocation(sessionExercises);

populateManualExerciseOptions();




return result;
  }


  // =========================================================
  // 18. START CAMERA AND WEBSOCKET
  // =========================================================

  async function connectYogaWebSocket(token) {
    return new Promise((resolve, reject) => {

      const currentSocket =
        new WebSocket(getWebSocketURL());

      socket = currentSocket;

      let connectionResolved = false;

      currentSocket.onopen = () => {
        if (socket !== currentSocket) return;

        currentSocket.send(JSON.stringify({
          token,
          session_id: currentSessionId
        }));
      };

      currentSocket.onmessage = event => {
        if (socket !== currentSocket) return;

        let data;

        try {
          data = JSON.parse(event.data);
        } catch {
          return;
        }

        if (data.error && !connectionResolved) {
          connectionResolved = true;

          reject(new Error(data.error));
          return;
        }

        if (
          data.status === "connected" &&
          !connectionResolved
        ) {
          connectionResolved = true;
          resolve(data);
        }

        handleServerMessage(event);
      };

      currentSocket.onerror = () => {
        if (!connectionResolved) {
          connectionResolved = true;

          reject(
            new Error(
              "Could not connect to the Yoga backend."
            )
          );
        }
      };

      currentSocket.onclose = event => {
        console.error("YOGA SOCKET CLOSE STATE:", {
    code: event.code,
    reason: event.reason,
    wasClean: event.wasClean,
    currentExerciseIndex,
    sessionRunning,
    sessionStarting,
    timerRunning,
    remainingSeconds,
    socketReadyState: currentSocket.readyState
});
        console.error("YOGA WEBSOCKET CLOSED:", {
    code: event.code,
    reason: event.reason,
    wasClean: event.wasClean,
    sessionId: currentSessionId,
    currentExerciseIndex: currentExerciseIndex
});
        if (socket !== currentSocket) return;

        socket = null;

        stopFrameSending();
        stopTimerInterval();
        stopSimilaritySampling();

        cleanupCamera();

        sessionStarting = false;
        sessionRunning = false;
        sessionPaused = false;
        timerRunning = false;

        updateButtons();

        if (!connectionResolved) {
          connectionResolved = true;

          reject(
            new Error(
              event.code === 4401
                ? "Authentication failed. Please log in again."
                : "Yoga connection was closed."
            )
          );

          return;
        }

        if (event.code !== 1000 && event.code !== 1005) {
          setStatus(
            "Yoga connection ended unexpectedly.",
            true
          );
        }
      };
    });
  }


  // =========================================================
  // 19. START SESSION
  // =========================================================

  async function startSession() {
    if (sessionStarting || sessionRunning) return;

    sessionStarting = true;
    stopRequested = false;

    updateButtons();

    clearSimilarityResults();
    resetAssessments();

    setStatus("Preparing your Yoga session...");

    try {
      const authSession = Api.getSession();

      const token = authSession?.token;

      if (!token || token === "mock-token") {
        throw new Error(
          "Please log in using your real Clearing account before starting Yoga."
        );
      }

      if (!navigator.mediaDevices?.getUserMedia) {
        throw new Error(
          "Camera access requires localhost or HTTPS."
        );
      }

      // 1. Create session and save pre-assessment.
      const createdSession =
        await createBackendSession();

        if (stopRequested) {
    await finishSession("stopped");
    return;
}

      configuredDurationSeconds =
        createdSession.planned_duration_seconds;

      remainingSeconds = configuredDurationSeconds;

      elapsedSeconds = 0;

      updateTimerDisplay();

      // 2. Request camera permission.
      stream = await navigator.mediaDevices.getUserMedia({
        video: {
          width: { ideal: FRAME_WIDTH },
          height: { ideal: FRAME_HEIGHT },
          facingMode: "user"
        },
        audio: false
      });
      if (stopRequested) {
    await finishSession("stopped");
    return;
}

      video.srcObject = stream;

      cameraContainer.style.display = "block";

      await video.play();

      // 3. Connect to the existing backend session.
      await connectYogaWebSocket(token);
      if (stopRequested) {
    await finishSession("stopped");
    return;
}

      showSection(preAssessmentSection, false);

      setStatus(
        "Yoga session started successfully."
      );

    } catch (error) {
      console.error(
        "Yoga session start failed:",
        error
      );

      resetSessionState();

      setStatus(
        error.message ||
        "Could not start your Yoga session.",
        true
      );

      // If session creation succeeded but camera connection failed,
      // the session remains in the backend and can be inspected later.
      if (currentSessionId) {
        try {
          await Api.getYogaSession(currentSessionId);
        } catch (fetchError) {
          console.warn(fetchError);
        }
      }
    }
  }

  // =========================================================
  // 20. FINISH SESSION
  // =========================================================

  async function finishSession(reason = "completed") {
    if (stopRequested && !sessionRunning && !sessionStarting) {
    return;
}

if (!currentSessionId) {
    stopRequested = true;
    return;
}

if (!sessionRunning && !sessionStarting) {
    return;
}

stopRequested = true;
    console.log("FINISH SESSION CALLED:", {
  reason: reason,
  sessionRunning: sessionRunning,
  sessionStarting: sessionStarting,
  currentExerciseIndex: currentExerciseIndex,
  totalExercises: sessionExercises.length,
  remainingSeconds: remainingSeconds
});
console.trace("Who called finishSession?");


    stopTimerInterval();
    stopSimilaritySampling();

    if (timerRunning && timerLastStartedAt) {
      elapsedSeconds += Math.floor(
        (Date.now() - timerLastStartedAt) / 1000
      );
    }

    timerRunning = false;
    timerLastStartedAt = null;

    remainingSeconds = Math.max(
      0,
      configuredDurationSeconds - elapsedSeconds
    );

    // Stop backend session.
    if (
      socket &&
      socket.readyState === WebSocket.OPEN
    ) {
      try {
        sendCommand("stop");
      } catch (error) {
        console.warn(error);
      }
    }

    sessionRunning = false;
    sessionPaused = false;

    stopFrameSending();

    cleanupCamera();

    // Allow the backend to process the stop message before closing.
    const oldSocket = socket;

    if (oldSocket) {
      await new Promise(resolve => {
        const timeout = setTimeout(resolve, 1000);

        oldSocket.addEventListener(
          "close",
          () => {
            clearTimeout(timeout);
            resolve();
          },
          { once: true }
        );
      });

      if (socket === oldSocket) {
        socket = null;

        if (oldSocket.readyState < WebSocket.CLOSING) {
          oldSocket.close();
        }
      }
    }

    sessionStarting = false;

    updateButtons();

    updateTimerDisplay();

    showSessionSummary();

// Generate the initial report using actual session data.
generateYogaReport();

showSection(postAssessmentSection, true);

if (yogaReport) {
    yogaReport.hidden = false;
}

    if (postAssessmentButton) {
      postAssessmentButton.disabled = false;
    }

    setStatus(
      reason === "completed"
        ? "Yoga session completed. Please complete your post-assessment."
        : "Yoga session stopped. You can complete your post-assessment."
    );

    showTimerStatus(
      "Session ended. Complete your post-assessment when ready."
    );

    try {
      await Api.getYogaSession(currentSessionId);
    } catch (error) {
      console.warn(
        "Could not retrieve completed session details:",
        error
      );
    }
  }


  // =========================================================
  // 21. EVENT LISTENERS
  // =========================================================
  // DOWNLOAD / PRINT YOGA SESSION REPORT

if (reportPrintButton) {
    reportPrintButton.addEventListener("click", () => {
        if (!yogaReport || yogaReport.hidden) {
            setStatus("Please complete your Yoga session first.", true);
            return;
        }

        window.print();
    });
}
// CLOSE REPORT / BACK TO YOGA
const reportCloseButton = document.getElementById(
    "yoga-report-close-btn"
);

if (reportCloseButton) {
    reportCloseButton.addEventListener("click", () => {

        // Hide the report
        if (yogaReport) {
            yogaReport.hidden = true;
        }

        // Return to Yoga setup
        if (sessionConfiguration) {
            sessionConfiguration.scrollIntoView({
                behavior: "smooth",
                block: "start"
            });
        }

    });
}

  startButton.addEventListener(
    "click",
    startSession
  );

  stopButton.addEventListener("click", async () => {
    if (stopRequested) return;

    stopRequested = true;

    if (currentSessionId) {
        await finishSession("stopped");
    } else if (sessionStarting) {
        setStatus("Stopping your Yoga session...");
    } else {
        setStatus("No active Yoga session.");
    }
});

// MANUAL MODE: NEXT EXERCISE

const nextExerciseButton = document.getElementById(
    "yoga-next-exercise-btn"
);

if (nextExerciseButton) {
    nextExerciseButton.addEventListener("click", () => {
        try {
            moveToNextExercise();
        } catch (error) {
            setStatus(error.message, true);
        }
    });
}


// MANUAL MODE: SELECT AN EXERCISE

const manualExerciseSelect = document.getElementById(
    "yoga-manual-exercise-select"
);

const selectExerciseButton = document.getElementById(
    "yoga-select-exercise-btn"
);

if (selectExerciseButton && manualExerciseSelect) {

    selectExerciseButton.addEventListener("click", () => {

        const selectedIndex = manualExerciseSelect.value;

        if (selectedIndex === "") {
            setStatus("Please select an exercise first.", true);
            return;
        }

        try {
            sendCommand("select_exercise", {
                index: Number(selectedIndex)
            });

            setStatus("Changing to the selected exercise...");

        } catch (error) {
            setStatus(error.message, true);
        }
    });

    manualExerciseSelect.addEventListener("change", () => {
        updateButtons();
    });
}


// UPDATE CONTROLS WHEN PRACTICE MODE CHANGES

practiceModeSelect.addEventListener("change", updateButtons);


  // Exercise selection updates the reference image before session.
  exerciseSelect.addEventListener("change", () => {
    const firstSelected =
      getSelectedExercises()[0];

    if (firstSelected) {
      updateYogaReference(firstSelected);
    }
  });

  // Timer start button.
  if (timerStart) {
    timerStart.addEventListener("click", () => {
      if (!sessionRunning || sessionPaused) return;

      startTimer();
      updateButtons();
    });
  }

  // Timer pause button also pauses the backend.
  if (timerPause) {
    timerPause.addEventListener("click", pauseSession);
  }

  // Timer reset is allowed only before a session starts.
  if (timerReset) {
    timerReset.addEventListener("click", () => {
      if (sessionRunning || sessionStarting) {
        showTimerStatus(
          "Stop the current session before resetting the timer."
        );
        return;
      }

      try {
        configuredDurationSeconds =
          getConfiguredDuration();

        remainingSeconds =
          configuredDurationSeconds;

        elapsedSeconds = 0;

        nextSampleAt =
          SIMILARITY_SAMPLE_INTERVAL;

        updateTimerDisplay();

        clearSimilarityResults();

        showTimerStatus("Timer reset. Ready when you are.");

      } catch (error) {
        showTimerStatus(error.message);
      }
    });
  }

  // Timer duration changes before session creation.
  if (timerInput) {
    timerInput.addEventListener("change", () => {
      if (sessionRunning || sessionStarting) return;

      try {
        configuredDurationSeconds =
          getConfiguredDuration();

        remainingSeconds =
          configuredDurationSeconds;

        elapsedSeconds = 0;

        updateTimerDisplay();

        showTimerStatus("Duration updated.");

      } catch (error) {
        showTimerStatus(error.message);
      }
    });
  }

  // Post-assessment submission.
  if (postAssessmentButton) {
    postAssessmentButton.addEventListener(
      "click",
      submitPostAssessment
    );
  }


  // =========================================================
  // 22. PAGE CLEANUP
  // =========================================================

  window.addEventListener("beforeunload", () => {
    stopTimerInterval();
    stopSimilaritySampling();
    stopFrameSending();

    if (
      socket &&
      socket.readyState === WebSocket.OPEN
    ) {
      socket.close();
    }

    if (stream) {
      stream.getTracks().forEach(track => track.stop());
    }
  });


  // =========================================================
  // 23. INITIALIZATION
  // =========================================================

  const firstExercise = getSelectedExercises()[0];

  if (firstExercise) {
    updateYogaReference(firstExercise);
  }

  updateTimerDisplay();

  updateButtons();

  showSection(postAssessmentSection, false);

  showSection(preAssessmentSection, true);

  clearSimilarityResults();

  console.log(
    "Clearing Yoga integration initialized."
  );

});
