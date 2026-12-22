// AgriSmart AI - Frontend helper interactions

function getCookie(name) {
  let cookieValue = null;
  if (document.cookie && document.cookie !== "") {
    const cookies = document.cookie.split(";");
    for (let i = 0; i < cookies.length; i++) {
      const cookie = cookies[i].trim();
      if (cookie.substring(0, name.length + 1) === name + "=") {
        cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
        break;
      }
    }
  }
  return cookieValue;
}

// Auto-dismiss flash alerts gently after 6s
document.addEventListener("DOMContentLoaded", function () {
  document.querySelectorAll(".alert-auto-dismiss").forEach(function (el) {
    setTimeout(function () {
      try {
        bootstrap.Alert.getOrCreateInstance(el).close();
      } catch (e) {}
    }, 6000);
  });

  // Live clock on dashboard
  const clockEl = document.getElementById("liveClock");
  if (clockEl) {
    const updateClock = () => {
      const now = new Date();
      clockEl.textContent = now.toLocaleString("en-IN", {
        weekday: "short",
        day: "2-digit",
        month: "short",
        year: "numeric",
        hour: "2-digit",
        minute: "2-digit",
      });
    };
    updateClock();
    setInterval(updateClock, 30000);
  }
});

// Send command to Robot Control Django JSON endpoint
window.sendRobotCommand = async function (robotId, action, modeValue = null) {
  const csrf = getCookie("csrftoken");
  const formData = new FormData();
  formData.append("action", action);
  if (modeValue) formData.append("mode", modeValue);

  try {
    const resp = await fetch(`/robot/${robotId}/command/`, {
      method: "POST",
      headers: { "X-CSRFToken": csrf },
      body: formData,
    });
    const data = await resp.json();
    if (!resp.ok || !data.ok) {
      alert(data.error || "Command failed. Please try again.");
      return;
    }
    const bot = data.robot;
    updateRobotUI(bot);
  } catch (err) {
    alert("Could not reach the server. Make sure Django is running.");
  }
};

function updateRobotUI(bot) {
  const statusBadge = document.getElementById(`robot-status-${bot.id}`);
  if (statusBadge) {
    statusBadge.textContent = bot.status;
    statusBadge.className = "badge rounded-pill px-3 py-2 ";
    if (bot.status === "Active") statusBadge.className += "badge-soft-success";
    else if (bot.status === "Charging" || bot.status === "Returning") statusBadge.className += "badge-soft-warning";
    else if (bot.status === "Emergency Stop") statusBadge.className += "badge-soft-danger";
    else statusBadge.className += "badge-soft-secondary";
  }

  const batteryText = document.getElementById(`robot-battery-text-${bot.id}`);
  const batteryBar = document.getElementById(`robot-battery-bar-${bot.id}`);
  if (batteryText) batteryText.textContent = `${bot.battery_pct}%`;
  if (batteryBar) {
    batteryBar.style.width = `${bot.battery_pct}%`;
    batteryBar.className = "progress-bar " + (bot.battery_pct < 25 ? "bg-danger" : bot.battery_pct < 55 ? "bg-warning" : "bg-success");
  }

  const tankText = document.getElementById(`robot-tank-text-${bot.id}`);
  const tankBar = document.getElementById(`robot-tank-bar-${bot.id}`);
  if (tankText) tankText.textContent = `${bot.tank_pct}%`;
  if (tankBar) tankBar.style.width = `${bot.tank_pct}%`;

  const speedEl = document.getElementById(`robot-speed-${bot.id}`);
  if (speedEl) speedEl.textContent = `${bot.speed_kmh} km/h`;

  const zoneEl = document.getElementById(`robot-zone-${bot.id}`);
  if (zoneEl) zoneEl.textContent = bot.current_zone;

  const cmdEl = document.getElementById(`robot-cmd-${bot.id}`);
  if (cmdEl) cmdEl.textContent = bot.last_command;

  const areaEl = document.getElementById(`robot-area-${bot.id}`);
  if (areaEl) areaEl.textContent = `${bot.area_covered_acres} acres`;

  const modeEl = document.getElementById(`robot-mode-${bot.id}`);
  if (modeEl) modeEl.value = bot.mode;

  // Move marker on the field grid map
  const marker = document.getElementById(`map-robot-${bot.id}`);
  const dot = document.getElementById(`map-dot-${bot.id}`);
  if (marker) {
    marker.style.left = `${bot.pos_x}%`;
    marker.style.top = `${bot.pos_y}%`;
  }
  if (dot) {
    dot.className = "robot-dot";
    if (bot.status === "Active") dot.classList.add("status-active");
    else if (bot.status === "Emergency Stop") dot.classList.add("status-stop");
    else if (bot.status === "Charging" || bot.status === "Returning") dot.classList.add("status-charging");
  }
}
