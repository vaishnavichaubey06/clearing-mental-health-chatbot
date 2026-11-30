/* ==========================================================================
   Clearing — profile.js
   ========================================================================== */

document.addEventListener("DOMContentLoaded", async () => {
  const user = await App.initShell("Profile");
  if (!user) return;

  Utils.qs("#profile-name").value = user.name;
  Utils.qs("#profile-email").value = user.email;
  Utils.qs("#notif-daily").checked = Boolean(user.notifications?.dailyCheckIn);
  Utils.qs("#notif-weekly").checked = Boolean(user.notifications?.weeklySummary);
  const wellbeingToggle = Utils.qs("#wellbeing-analysis-toggle");

try {
  const setting = await Api.getWellbeingAnalysisSetting();
  wellbeingToggle.checked = setting.wellbeing_analysis_enabled === true;
} catch (err) {
  wellbeingToggle.checked = false;
  wellbeingToggle.disabled = true;
  Utils.toast("Could not load wellbeing analysis preference.", "error");
}

  Utils.qs("#profile-form").addEventListener("submit", handleSaveProfile);
  Utils.qs("#notif-daily").addEventListener("change", handleNotificationChange);
  Utils.qs("#notif-weekly").addEventListener("change", handleNotificationChange);
  wellbeingToggle.addEventListener("change", handleWellbeingAnalysisChange);

  Utils.qs("#delete-data-btn").addEventListener("click", () => {
    Utils.qs("#delete-modal-overlay").style.display = "flex";
  });
  Utils.qs("#cancel-delete-btn").addEventListener("click", () => {
    Utils.qs("#delete-modal-overlay").style.display = "none";
  });
  Utils.qs("#confirm-delete-btn").addEventListener("click", handleDeleteData);
});

async function handleSaveProfile(event) {
  event.preventDefault();
  const name = Utils.qs("#profile-name").value.trim();
  const email = Utils.qs("#profile-email").value.trim();
  if (!name || !Utils.isEmail(email)) {
    Utils.toast("Enter a valid name and email.", "error");
    return;
  }
  const btn = Utils.qs("#save-profile-btn");
  btn.disabled = true;
  try {
    await Api.updateProfile({ name, email });
    Utils.toast("Profile updated.");
    Utils.qsa("[data-user-name]").forEach((n) => (n.textContent = name));
    Utils.qsa("[data-user-email]").forEach((n) => (n.textContent = email));
    Utils.qsa("[data-user-initial]").forEach((n) => (n.textContent = name.charAt(0).toUpperCase()));
  } catch (err) {
    Utils.toast(err.message, "error");
  } finally {
    btn.disabled = false;
  }
}

async function handleNotificationChange() {
  await Api.updateProfile({
    notifications: {
      dailyCheckIn: Utils.qs("#notif-daily").checked,
      weeklySummary: Utils.qs("#notif-weekly").checked,
    },
  });
  Utils.toast("Preferences saved.");
}

async function handleWellbeingAnalysisChange() {
  const toggle = Utils.qs("#wellbeing-analysis-toggle");
  const requestedValue = toggle.checked;

  toggle.disabled = true;

  try {
    const result = await Api.updateWellbeingAnalysisSetting(requestedValue);

    toggle.checked = result.wellbeing_analysis_enabled === true;
    Utils.toast("Wellbeing analysis preference saved.");
  } catch (err) {
    toggle.checked = !requestedValue;
    Utils.toast(err.message || "Could not save preference.", "error");
  } finally {
    toggle.disabled = false;
  }
}

async function handleDeleteData() {
  Utils.storageSet("conversations", []);
  Utils.storageSet("moods", []);
  Utils.storageSet("journalEntries", []);
  Utils.storageSet("activities", []);
  Utils.qs("#delete-modal-overlay").style.display = "none";
  Utils.toast("Your data has been deleted.");
}

/* Profile photo preview and local persistence */
(() => {
    const input = document.getElementById("profile-photo-input");
    const avatar = document.getElementById("profile-avatar");

    if (!input || !avatar) return;

    // Restore the previously selected photo
    const savedPhoto = localStorage.getItem("clearingProfilePhoto");
    if (savedPhoto) {
        avatar.style.backgroundImage = `url("${savedPhoto}")`;
        avatar.style.backgroundSize = "cover";
        avatar.style.backgroundPosition = "center";
        avatar.style.backgroundRepeat = "no-repeat";
        avatar.textContent = "";
    }

    input.addEventListener("change", () => {
        const file = input.files && input.files[0];
        if (!file) return;

        if (!["image/jpeg", "image/png", "image/webp"].includes(file.type)) {
            alert("Please select a JPG, PNG, or WebP image.");
            input.value = "";
            return;
        }

        // Limit local storage usage
        if (file.size > 1.5 * 1024 * 1024) {
            alert("Please choose a photo smaller than 1.5 MB.");
            input.value = "";
            return;
        }

        const reader = new FileReader();

        reader.onload = () => {
            const imageData = reader.result;

            try {
                localStorage.setItem("clearingProfilePhoto", imageData);
                avatar.style.backgroundImage = `url("${imageData}")`;
                avatar.style.backgroundSize = "cover";
                avatar.style.backgroundPosition = "center";
                avatar.style.backgroundRepeat = "no-repeat";
                avatar.textContent = "";
            } catch (error) {
                alert("Could not save this photo in browser storage. Please choose a smaller image.");
            }
        };

        reader.readAsDataURL(file);
    });
})();

