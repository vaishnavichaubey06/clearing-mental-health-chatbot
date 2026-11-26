
document.addEventListener("DOMContentLoaded", async () => {
  const user = await App.initShell("Mental Health Support");
  if (!user) return;

  const locationBtn = document.getElementById("location-btn");
  const locationStatus = document.getElementById("location-status");
  const pincodeInput = document.getElementById("pincode-input");
  const pincodeBtn = document.getElementById("pincode-search-btn");

  const categories = {
    hospital: "hospitals",
    psychiatrist: "psychiatrists",
    psychologist: "psychologists",
    therapist: "therapists"
  };

  let supportLocation = null;

  // Detect live location
  locationBtn.addEventListener("click", () => {
    if (!navigator.geolocation) {
      locationStatus.textContent =
        "Your browser does not support location detection.";
      return;
    }

    locationBtn.disabled = true;
    locationStatus.textContent = "Detecting your location...";

    navigator.geolocation.getCurrentPosition(
      (position) => {
        supportLocation = {
          latitude: position.coords.latitude,
          longitude: position.coords.longitude
        };

        locationStatus.textContent =
          "Location detected! Select a support category.";

        locationBtn.textContent = "✓ Location Detected";
        locationBtn.disabled = false;
      },
      (error) => {
        locationStatus.textContent =
          error.code === 1
            ? "Please allow location access in browser settings."
            : "Unable to detect location. Please try again.";

        locationBtn.disabled = false;
      },
      {
        enableHighAccuracy: true,
        timeout: 15000,
        maximumAge: 300000
      }
    );
  });

  // Search PIN code using existing backend API
  pincodeBtn.addEventListener("click", async () => {
    const pincode = pincodeInput.value.trim();

    if (!/^\d{6}$/.test(pincode)) {
      locationStatus.textContent =
        "Please enter a valid six-digit PIN code.";
      return;
    }

    pincodeBtn.disabled = true;
    locationStatus.textContent = "Finding your PIN-code location...";

    try {
      const result = await Api.resolveSupportPincode(pincode);

      supportLocation = {
        latitude: result.latitude,
        longitude: result.longitude
      };

      locationStatus.textContent =
        "Location found! Select a support category.";

    } catch (error) {
      locationStatus.textContent =
        error.message || "Unable to find this PIN code.";
    } finally {
      pincodeBtn.disabled = false;
    }
  });

  // Open Google Maps when a category is selected
  document.querySelectorAll(".support-category").forEach((button) => {
    button.addEventListener("click", () => {
      if (!supportLocation) {
        locationStatus.textContent =
          "Please enter your PIN code or detect your current location first.";
        return;
      }

      const category = categories[button.dataset.category];

      if (!category) return;

      const query = encodeURIComponent(
        `${category} near ${supportLocation.latitude},${supportLocation.longitude}`
      );

      const mapsUrl =
        `https://www.google.com/maps/search/?api=1&query=${query}`;

      window.open(mapsUrl, "_blank", "noopener,noreferrer");
    });
  });
});
