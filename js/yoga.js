
/* ==========================================================================
   Clearing — yoga.js
   YogaFix integration + 20-second similarity tracking + session timer
   ========================================================================== */

document.addEventListener("DOMContentLoaded", () => {
  // --------------------------------------------------
  // DOM ELEMENTS
  // --------------------------------------------------

  const startButton = document.getElementById("yoga-start-btn");
  const stopButton = document.getElementById("yoga-stop-btn");
  const poseSelect = document.getElementById("yoga-pose-select");
  const video = document.getElementById("yoga-camera");
  const canvas = document.getElementById("yoga-canvas");
  const cameraContainer = document.getElementById("yoga-camera-container");
  const status = document.getElementById("yoga-status");
  const similarity = document.getElementById("yoga-similarity");
  const feedback = document.getElementById("yoga-feedback");
  const angleContainer = document.getElementById("yoga-joint-angles");
  const annotatedImage = document.getElementById("yoga-annotated-frame");

  const timerInput = document.getElementById("yoga-timer-minutes");
  const timerDisplay = document.getElementById("yoga-timer-display");
  const timerStart = document.getElementById("yoga-timer-start");
  const timerPause = document.getElementById("yoga-timer-pause");
  const timerReset = document.getElementById("yoga-timer-reset");
  const timerStatus = document.getElementById("yoga-timer-status");

  const similarityTableBody = document.getElementById(
    "yoga-similarity-table-body"
  );
  const finalSummary = document.getElementById("yoga-final-summary");

  const averageElement = document.getElementById("yoga-average-similarity");
  const highestElement = document.getElementById("yoga-highest-similarity");
  const lowestElement = document.getElementById("yoga-lowest-similarity");
  const sampleCountElement = document.getElementById("yoga-sample-count");

  if (
    !startButton || !stopButton || !poseSelect ||
    !video || !canvas || !cameraContainer ||
    !status || !similarity || !feedback
  ) {
    console.error("Yoga UI elements are missing from activities.html.");
    return;
  }

  const context = canvas.getContext("2d");

  // --------------------------------------------------
  // CONFIGURATION
  // --------------------------------------------------

  const FRAME_INTERVAL = 150;
  const FRAME_WIDTH = 480;
  const FRAME_HEIGHT = 360;
  const JPEG_QUALITY = 0.6;

  const SIMILARITY_SAMPLE_INTERVAL = 20;
  const MAX_FEEDBACK_AGE = 10000;

  // --------------------------------------------------
  // SHARED SESSION STATE
  // --------------------------------------------------

  let stream = null;
  let socket = null;
  let frameTimer = null;
  let frameBusy = false;
  let sessionStarting = false;

  // Timer state is kept at this level so the sampler
  // and timer can access the same variables.
  let timerInterval = null;
  let timerRunning = false;
  let timerEndTime = null;
  let remainingSeconds = 300;
  let configuredDurationSeconds = 300;
  let elapsedSeconds = 0;
  let nextSampleAt = SIMILARITY_SAMPLE_INTERVAL;

  // Similarity state
  let similaritySamples = [];
  let latestSimilarityScore = null;
  let latestSimilarityTimestamp = null;
  let similaritySamplingInterval = null;

  // --------------------------------------------------
  // YOGA REFERENCE DATA
  // --------------------------------------------------

  const YOGA_REFERENCE_DATA = {
    "Triangle": {
      image: "traingle_pose.webp",
      name: "Triangle Pose",
      instructions: "Stand with your feet wide apart. Turn one foot outward, extend your arms, and reach one hand toward your shin while raising the other arm."
    },
    "Tree": {
      image: "Tree_pose.jpg",
      name: "Tree Pose",
      instructions: "Stand on one foot. Place the other foot against your inner calf or thigh, bring your palms together, and maintain your balance."
    },
    "T": {
      image: "T_pose.jpg",
      name: "T Pose",
      instructions: "Stand upright with both arms extended straight out to your sides at shoulder height. Keep your arms level and your body balanced."
    },
    "Crescent_lunge": {
      image: "cresent_lunge_pose.webp",
      name: "Crescent Lunge",
      instructions: "Step one foot forward and bend the front knee. Extend the back leg and raise both arms overhead."
    },
    "Warrior": {
      image: "warrior_pose.jpg",
      name: "Warrior Pose",
      instructions: "Take a wide stance, bend your front knee, keep your back leg extended, and stretch your arms outward."
    },
    "Warrior 3": {
      image: "Warrior_3_pose.jpg",
      name: "Warrior 3",
      instructions: "Balance on one leg while extending the other leg backward. Lean your torso forward and keep your body aligned."
    },
    "Mountain": {
      image: "mountain_pose.webp",
      name: "Mountain Pose",
      instructions: "Stand tall with your feet grounded, shoulders relaxed, arms by your sides, and spine straight. Breathe steadily."
    },
    "Bridge": {
      image: "bridge_pose.jpg",
      name: "Bridge Pose",
      instructions: "Lie on your back with knees bent and feet flat. Lift your hips while keeping your shoulders grounded."
    },
    "Cat-Cow": {
      image: "cat_pose.jpg",
      name: "Cat-Cow Pose",
      instructions: "Begin on your hands and knees. Alternate between rounding your back upward and gently lowering your belly while lifting your chest."
    },
    "Cobra": {
      image: "cobra_pose.jpg",
      name: "Cobra Pose",
      instructions: "Lie on your stomach, place your palms beneath your shoulders, and gently lift your chest while keeping your hips grounded."
    },
    "Seated": {
      image: "seated_forward_bent_pose.jpg",
      name: "Seated Forward Bend",
      instructions: "Sit with your legs extended. Lengthen your spine and gently fold forward toward your feet without forcing the stretch."
    },
    "Standing": {
      image: "standing_forward_bent_pose.jpg",
      name: "Standing Forward Fold",
      instructions: "Stand upright and gently fold forward from your hips. Relax your neck and avoid forcing your knees straight."
    },
    "Downward Dog": {
      image: "downward_facing_dog_pose.jpg",
      name: "Downward Dog",
      instructions: "Place your hands and feet on the floor, lift your hips upward, and form an inverted V shape. Keep your spine lengthened."
    },
    "Lotus": {
      image: "padmasan.jpg",
      name: "Lotus Pose",
      instructions: "Sit upright and cross your legs comfortably. Place your hands on your knees and breathe calmly. Never force your knees."
    },
    "Pigeon": {
      image: "pigeon_pose.jpg",
      name: "Pigeon Pose",
      instructions: "Bring one knee forward and extend the opposite leg behind you. Keep your hips comfortable and supported."
    },
    "Legs-Up-The-Wall": {
      image: "leg_wall.jpg",
      name: "Legs Up the Wall",
      instructions: "Lie on your back near a wall and extend your legs upward against it. Relax your arms and breathe slowly."
    }
  };

  // --------------------------------------------------
  // REFERENCE POSE DISPLAY
  // --------------------------------------------------

  function updateYogaReference(poseType) {
    const pose = YOGA_REFERENCE_DATA[poseType];
    if (!pose) return;

    const image = document.getElementById("yoga-reference-image");
    const name = document.getElementById("yoga-reference-name");
    const instructions = document.getElementById(
      "yoga-reference-instructions"
    );

    if (image) {
      image.src =
        `${API_BASE_URL}/yoga-poses/${encodeURIComponent(pose.image)}`;
      image.alt = `${pose.name} reference`;
    }

    if (name) name.textContent = pose.name;
    if (instructions) instructions.textContent = pose.instructions;
  }

  // --------------------------------------------------
  // SESSION UI HELPERS
  // --------------------------------------------------

  function setStatus(message, isError = false) {
    status.textContent = message;
    status.style.color = isError
      ? "var(--color-danger, #dc5555)"
      : "";
  }

  function updateButtons(running) {
    startButton.disabled = running || sessionStarting;
    stopButton.disabled = !running;
    poseSelect.disabled = false;
  }

  function getWebSocketURL() {
    const apiURL = new URL(API_BASE_URL);
    const protocol = apiURL.protocol === "https:" ? "wss:" : "ws:";
    return `${protocol}//${apiURL.host}/api/yoga/ws`;
  }

  // --------------------------------------------------
  // CAMERA AND FRAME TRANSMISSION
  // --------------------------------------------------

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

    video.srcObject = null;
    cameraContainer.style.display = "none";
  }

  function sendCameraFrame() {
    if (
      !socket ||
      socket.readyState !== WebSocket.OPEN ||
      !video.videoWidth ||
      !video.videoHeight ||
      frameBusy
    ) {
      return;
    }

    frameBusy = true;

    canvas.width = FRAME_WIDTH;
    canvas.height = FRAME_HEIGHT;

    context.drawImage(video, 0, 0, FRAME_WIDTH, FRAME_HEIGHT);

    canvas.toBlob(
      blob => {
        try {
          if (blob && socket && socket.readyState === WebSocket.OPEN) {
            socket.send(blob);
          }
        } catch (error) {
          console.error("Camera frame transmission failed:", error);
        } finally {
          frameBusy = false;
        }
      },
      "image/jpeg",
      JPEG_QUALITY
    );
  }

  function startFrameSending() {
    stopFrameSending();
    frameTimer = setInterval(sendCameraFrame, FRAME_INTERVAL);
  }

  // --------------------------------------------------
  // JOINT ANGLE DISPLAY
  // --------------------------------------------------

  function displayJointAngles(angles) {
    if (!angleContainer) return;

    angleContainer.replaceChildren();

    const entries = Object.entries(angles || {});

    if (!entries.length) {
      angleContainer.textContent = "No joint angles detected.";
      return;
    }

    entries.forEach(([joint, angle]) => {
      const row = document.createElement("p");
      const value = Number(angle);

      row.textContent = Number.isFinite(value)
        ? `${joint.replaceAll("_", " ")}: ${value.toFixed(1)}°`
        : `${joint.replaceAll("_", " ")}: --`;

      angleContainer.appendChild(row);
    });
  }

  // --------------------------------------------------
  // SIMILARITY TRACKING
  // --------------------------------------------------

  function formatElapsedTime(seconds) {
    const minutes = Math.floor(seconds / 60);
    const secs = seconds % 60;

    return `${String(minutes).padStart(2, "0")}:${String(secs).padStart(2, "0")}`;
  }

  function clearSimilarityResults() {
    stopSimilaritySampling();

    similaritySamples = [];
    latestSimilarityScore = null;
    latestSimilarityTimestamp = null;
    elapsedSeconds = 0;
    nextSampleAt = SIMILARITY_SAMPLE_INTERVAL;

    if (similarityTableBody) {
      similarityTableBody.replaceChildren();

      const row = document.createElement("tr");
      const cell = document.createElement("td");

      cell.colSpan = 3;
      cell.textContent = "No readings yet. Start your timer to begin.";

      row.appendChild(cell);
      similarityTableBody.appendChild(row);
    }

    if (finalSummary) finalSummary.hidden = true;
  }


function recordSimilaritySample(sampleTime) {
  if (!similarityTableBody) return;

  // Remove the initial placeholder message on the first reading.
  const firstRow = similarityTableBody.querySelector("tr");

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

  timeCell.textContent = formatElapsedTime(sampleTime);

  const feedbackIsFresh =
    latestSimilarityScore !== null &&
    latestSimilarityTimestamp !== null &&
    Date.now() - latestSimilarityTimestamp <= MAX_FEEDBACK_AGE;

  if (
    socket &&
    socket.readyState === WebSocket.OPEN &&
    feedbackIsFresh
  ) {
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

  row.append(timeCell, scoreCell, statusCell);
  similarityTableBody.appendChild(row);
}


  function startSimilaritySampling() {
    stopSimilaritySampling();

    similaritySamplingInterval = setInterval(() => {
      if (!timerRunning) return;

      const currentElapsed = Math.min(
        configuredDurationSeconds,
        Math.floor((Date.now() - timerEndTime + configuredDurationSeconds * 1000) / 1000)
      );

      elapsedSeconds = currentElapsed;

      while (nextSampleAt <= elapsedSeconds) {
        recordSimilaritySample(nextSampleAt);
        nextSampleAt += SIMILARITY_SAMPLE_INTERVAL;
      }
    }, 250);
  }

  function stopSimilaritySampling() {
    if (similaritySamplingInterval !== null) {
      clearInterval(similaritySamplingInterval);
      similaritySamplingInterval = null;
    }
  }

  function showYogaSessionSummary() {
    stopSimilaritySampling();

    const scores = similaritySamples.map(sample => sample.score);

    if (!finalSummary) return;

    finalSummary.hidden = false;

    if (scores.length === 0) {
      if (averageElement) averageElement.textContent = "N/A";
      if (highestElement) highestElement.textContent = "N/A";
      if (lowestElement) lowestElement.textContent = "N/A";
      if (sampleCountElement) sampleCountElement.textContent = "0";

      feedback.textContent =
        "Session completed, but no valid similarity readings were recorded.";

      return;
    }

    const average =
      scores.reduce((sum, score) => sum + score, 0) / scores.length;

    if (averageElement) {
      averageElement.textContent = `${average.toFixed(2)}%`;
    }

    if (highestElement) {
      highestElement.textContent = `${Math.max(...scores).toFixed(2)}%`;
    }

    if (lowestElement) {
      lowestElement.textContent = `${Math.min(...scores).toFixed(2)}%`;
    }

    if (sampleCountElement) {
      sampleCountElement.textContent = String(scores.length);
    }

    feedback.textContent =
      `Session completed! Your average pose similarity was ${average.toFixed(2)}%.`;
  }

  // --------------------------------------------------
  // WEBSOCKET MESSAGE HANDLING
  // --------------------------------------------------

  function handleServerMessage(event) {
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

    if (data.status === "connected") {
      sessionStarting = false;
      updateButtons(true);

      setStatus(`Practising ${data.pose_type}. Your session is live.`);

      startFrameSending();
      return;
    }

    if (data.status === "pose_changed") {
      setStatus(`Now practising ${data.pose_type}.`);
      return;
    }

    if (data.feedback) {
      const rawSimilarity = Number(data.feedback.similarity);
      const percentage = rawSimilarity * 100;

      if (
        Number.isFinite(percentage) &&
        percentage >= 0 &&
        percentage <= 100
      ) {
        latestSimilarityScore = Number(percentage.toFixed(2));
        latestSimilarityTimestamp = Date.now();

        similarity.textContent =
          `${latestSimilarityScore.toFixed(2)}%`;
      }

const correction =
  data.feedback.feedback_text || "Keep practising gently.";

feedback.textContent = correction
  .replace(/^Similarity:\s*\d+(?:\.\d+)?%\s*/i, "")
  .trim();

      if (data.frame && annotatedImage) {
        annotatedImage.src =
          `data:image/jpeg;base64,${data.frame}`;
      }
    }
  }

  // --------------------------------------------------
  // SESSION CLEANUP
  // --------------------------------------------------

  function resetSession(message, isError = false) {
    stopSimilaritySampling();
    stopFrameSending();
    stopCamera();

    const oldSocket = socket;
    socket = null;

    if (oldSocket && oldSocket.readyState < WebSocket.CLOSING) {
      oldSocket.close();
    }

    sessionStarting = false;
    updateButtons(false);
    setStatus(message, isError);
  }

  function stopSession(message = "Yoga session stopped.") {
    if (socket && socket.readyState === WebSocket.OPEN) {
      try {
        socket.send(JSON.stringify({ command: "stop" }));
      } catch (error) {
        console.warn("Could not send stop command:", error);
      }
    }

    resetSession(message);
  }

  // --------------------------------------------------
  // START YOGA SESSION
  // --------------------------------------------------

  async function startSession() {
    if (sessionStarting || socket) return;

    sessionStarting = true;
    updateButtons(false);
    setStatus("Preparing your yoga session...");

    try {
      const session = Api.getSession();
      const token = session?.token;

      if (!token || token === "mock-token") {
        throw new Error(
          "Please log in using your real Clearing account before starting yoga."
        );
      }

      if (!navigator.mediaDevices?.getUserMedia) {
        throw new Error(
          "Camera access requires localhost or HTTPS."
        );
      }

      stream = await navigator.mediaDevices.getUserMedia({
        video: {
          width: { ideal: FRAME_WIDTH },
          height: { ideal: FRAME_HEIGHT },
          facingMode: "user"
        },
        audio: false
      });

      video.srcObject = stream;
      cameraContainer.style.display = "block";
      await video.play();

      const selectedPose = poseSelect.value;
      const currentSocket = new WebSocket(getWebSocketURL());

      socket = currentSocket;

      currentSocket.onopen = () => {
        if (socket !== currentSocket) return;

        currentSocket.send(JSON.stringify({
          token,
          pose_type: selectedPose
        }));
      };

      currentSocket.onmessage = handleServerMessage;

      currentSocket.onerror = () => {
        if (socket !== currentSocket) return;

        setStatus(
          "WebSocket connection failed. Check the backend.",
          true
        );
      };

      currentSocket.onclose = event => {
        if (socket !== currentSocket) return;

        socket = null;
        stopFrameSending();
        stopCamera();

        sessionStarting = false;
        updateButtons(false);

        if (event.code === 4401) {
          setStatus("Authentication failed. Please log in again.", true);
        } else if (event.code === 4400) {
          setStatus("Unsupported yoga pose.", true);
        } else {
          setStatus("Yoga session disconnected. You can try again.", true);
        }
      };

      setStatus("Connecting to the Yoga service...");

    } catch (error) {
      console.error("Yoga session start failed:", error);
      resetSession(
        error.message || "Could not start yoga session.",
        true
      );
    }
  }

  // --------------------------------------------------
  // TIMER FUNCTIONS
  // --------------------------------------------------

  function formatTimer(seconds) {
    const minutes = Math.floor(seconds / 60);
    const secs = seconds % 60;

    return `${String(minutes).padStart(2, "0")}:${String(secs).padStart(2, "0")}`;
  }

  function updateTimerDisplay() {
    if (timerDisplay) {
      timerDisplay.textContent = formatTimer(remainingSeconds);
    }
  }

  function stopTimerInterval() {
    if (timerInterval !== null) {
      clearInterval(timerInterval);
      timerInterval = null;
    }
  }


function finishYogaTimer() {
  stopTimerInterval();

  // Record the final scheduled sample, if applicable.
  elapsedSeconds = configuredDurationSeconds;

  while (nextSampleAt <= elapsedSeconds) {
    recordSimilaritySample(nextSampleAt);
    nextSampleAt += SIMILARITY_SAMPLE_INTERVAL;
  }

  remainingSeconds = 0;
  timerRunning = false;
  timerEndTime = null;

  stopSimilaritySampling();
  updateTimerDisplay();

  if (timerStart) timerStart.disabled = false;
  if (timerPause) timerPause.disabled = true;
  if (timerInput) timerInput.disabled = false;

  if (timerStatus) {
    timerStatus.textContent =
      "Time is up! Your results are ready below.";
  }

  // Calculate and display final results.
  showYogaSessionSummary();

  // Stop camera and WebSocket WITHOUT hiding the results.
  stopFrameSending();

  if (stream) {
    stream.getTracks().forEach(track => track.stop());
    stream = null;
  }

  video.srcObject = null;

  const oldSocket = socket;
  socket = null;

  if (oldSocket && oldSocket.readyState < WebSocket.CLOSING) {
    try {
      if (oldSocket.readyState === WebSocket.OPEN) {
        oldSocket.send(JSON.stringify({ command: "stop" }));
      }
      oldSocket.close();
    } catch (error) {
      console.warn("Yoga connection cleanup:", error);
    }
  }

  sessionStarting = false;
  updateButtons(false);

  setStatus(
    "Yoga session completed. Your similarity results are displayed below."
  );
}


  function runYogaTimer() {
    stopTimerInterval();

    timerRunning = true;
    timerEndTime = Date.now() + remainingSeconds * 1000;

    if (timerStart) timerStart.disabled = true;
    if (timerPause) timerPause.disabled = false;
    if (timerInput) timerInput.disabled = true;

    if (timerStatus) {
      timerStatus.textContent = "Your yoga session is in progress.";
    }

    startSimilaritySampling();

    timerInterval = setInterval(() => {
      remainingSeconds = Math.max(
        0,
        Math.ceil((timerEndTime - Date.now()) / 1000)
      );

      updateTimerDisplay();

      if (remainingSeconds <= 0) {
        finishYogaTimer();
      }
    }, 250);
  }

  // --------------------------------------------------
  // EVENT LISTENERS
  // --------------------------------------------------

  startButton.addEventListener("click", startSession);

  stopButton.addEventListener("click", () => {
    stopSession();
  });

  poseSelect.addEventListener("change", () => {
    updateYogaReference(poseSelect.value);

    if (!socket || socket.readyState !== WebSocket.OPEN) {
      return;
    }

    socket.send(JSON.stringify({
      pose_type: poseSelect.value
    }));

    setStatus(`Switching to ${poseSelect.value}...`);
  });

  // Timer start / resume
  if (timerStart && timerInput) {
    timerStart.addEventListener("click", () => {
      if (timerRunning) return;

      if (remainingSeconds <= 0) {
        const minutes = Number(timerInput.value);

        if (!Number.isInteger(minutes) || minutes < 1 || minutes > 180) {
          if (timerStatus) {
            timerStatus.textContent =
              "Please enter between 1 and 180 minutes.";
          }
          return;
        }

        remainingSeconds = minutes * 60;
      }

      runYogaTimer();
    });
  }

  // Timer pause
  if (timerPause) {
    timerPause.addEventListener("click", () => {
      if (!timerRunning) return;

      remainingSeconds = Math.max(
        0,
        Math.ceil((timerEndTime - Date.now()) / 1000)
      );

      elapsedSeconds = configuredDurationSeconds - remainingSeconds;

      stopTimerInterval();
      stopSimilaritySampling();

      timerRunning = false;
      timerEndTime = null;

      updateTimerDisplay();

      if (timerStart) timerStart.disabled = false;
      timerPause.disabled = true;
      if (timerInput) timerInput.disabled = false;

      if (timerStatus) {
        timerStatus.textContent =
          "Timer paused. Resume whenever you're ready.";
      }
    });
  }

  // Timer reset
  if (timerReset) {
    timerReset.addEventListener("click", () => {
      stopTimerInterval();
      stopSimilaritySampling();

      timerRunning = false;
      timerEndTime = null;

      const minutes = Number(timerInput?.value);

      if (!Number.isInteger(minutes) || minutes < 1 || minutes > 180) {
        if (timerStatus) {
          timerStatus.textContent =
            "Enter a duration between 1 and 180 minutes.";
        }
        return;
      }

      configuredDurationSeconds = minutes * 60;
      remainingSeconds = configuredDurationSeconds;
      elapsedSeconds = 0;
      nextSampleAt = SIMILARITY_SAMPLE_INTERVAL;

      clearSimilarityResults();
      updateTimerDisplay();

      if (timerStart) timerStart.disabled = false;
      if (timerPause) timerPause.disabled = true;
      if (timerInput) timerInput.disabled = false;

      if (timerStatus) {
        timerStatus.textContent = "Timer reset. Ready when you are.";
      }
    });
  }

  // Duration change
  if (timerInput) {
    timerInput.addEventListener("change", () => {
      if (timerRunning) return;

      const minutes = Number(timerInput.value);

      if (!Number.isInteger(minutes) || minutes < 1 || minutes > 180) {
        if (timerStatus) {
          timerStatus.textContent =
            "Enter a duration between 1 and 180 minutes.";
        }
        return;
      }

      configuredDurationSeconds = minutes * 60;
      remainingSeconds = configuredDurationSeconds;
      elapsedSeconds = 0;
      nextSampleAt = SIMILARITY_SAMPLE_INTERVAL;

      clearSimilarityResults();
      updateTimerDisplay();

      if (timerStatus) {
        timerStatus.textContent = "Ready when you are.";
      }
    });
  }

  // --------------------------------------------------
  // PAGE CLEANUP
  // --------------------------------------------------

  window.addEventListener("beforeunload", () => {
    stopTimerInterval();
    stopSimilaritySampling();
    stopFrameSending();

    if (socket && socket.readyState === WebSocket.OPEN) {
      socket.close();
    }

    if (stream) {
      stream.getTracks().forEach(track => track.stop());
    }
  });

  // --------------------------------------------------
  // INITIALIZE
  // --------------------------------------------------

  updateYogaReference(poseSelect.value);
  updateTimerDisplay();
  updateButtons(false);
});
