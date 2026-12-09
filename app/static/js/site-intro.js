(function () {
  "use strict";

  var template = document.getElementById("site-intro-template");
  var app = document.querySelector(".app-shell");
  var sessionKey = "pobs_intro_visit_state_v1";
  var fallbackCookie = "pobs_intro_visit_state_v1";

  if (!template || !app) return;

  var storedState = null;
  var canUseSessionStorage = false;

  try {
    storedState = window.sessionStorage.getItem(sessionKey);
    // Do not honor stale values written by previous implementations.
    window.sessionStorage.removeItem("pobs_intro_seen");
    window.sessionStorage.removeItem("pobs-intro-seen");
    canUseSessionStorage = true;
  } catch (_error) {
    // Use a session-only cookie if browser storage is unavailable.
  }

  var fallbackState = null;
  if (!canUseSessionStorage) {
    document.cookie.split(";").some(function (cookie) {
      var entry = cookie.trim().split("=");
      if (entry[0] === fallbackCookie) {
        fallbackState = entry[1] || null;
        return true;
      }
      return false;
    });
  }

  function saveVisitState(state) {
    if (canUseSessionStorage) {
      try {
        window.sessionStorage.setItem(sessionKey, state);
        return;
      } catch (_error) {
        canUseSessionStorage = false;
      }
    }
    // No Max-Age/Expires: this fallback cookie ends with the browser session.
    document.cookie = fallbackCookie + "=" + state + "; Path=/; SameSite=Lax"
      + (window.location.protocol === "https:" ? "; Secure" : "");
  }

  // Expire the old cookie; it is never consulted for display decisions.
  document.cookie = "pobs_intro_seen=; Max-Age=0; Path=/; SameSite=Lax";

  if (["started", "completed", "skipped"].indexOf(storedState) !== -1) return;
  if (!canUseSessionStorage && ["started", "completed", "skipped"].indexOf(fallbackState) !== -1) return;

  // Record an attempt before playback to prevent reloads from replaying it.
  // Completion is recorded separately and only after the media's `ended` event.
  saveVisitState("started");

  var fragment = template.content.cloneNode(true);
  document.body.appendChild(fragment);
  var overlay = document.getElementById("site-intro");
  var video = document.getElementById("site-intro-video");
  var actions = document.getElementById("site-intro-actions");
  var playButton = document.getElementById("site-intro-play");
  var skipButton = document.getElementById("site-intro-skip");
  if (!overlay || !video || !actions || !playButton || !skipButton) {
    saveVisitState("skipped");
    return;
  }

  overlay.hidden = false;
  app.inert = true;
  document.body.classList.add("site-intro-open");

  var finished = false;
  function finishIntro(completed) {
    if (finished) return;
    finished = true;
    window.clearTimeout(fallbackTimer);
    if (completed) saveVisitState("completed");
    video.pause();
    overlay.hidden = true;
    app.inert = false;
    document.body.classList.remove("site-intro-open");
  }

  function showPlaybackFallback() {
    actions.hidden = false;
    playButton.focus();
  }

  var fallbackTimer = window.setTimeout(showPlaybackFallback, 8000);
  video.addEventListener("playing", function () {
    window.clearTimeout(fallbackTimer);
    actions.hidden = true;
  });

  function playFromUserGesture() {
    actions.hidden = true;
    var attempt;
    try {
      attempt = video.play();
    } catch (_error) {
      showPlaybackFallback();
      return;
    }
    if (attempt && typeof attempt.catch === "function") {
      attempt.catch(showPlaybackFallback);
    }
  }

  video.muted = false;
  video.addEventListener("ended", function () { finishIntro(true); }, { once: true });
  video.addEventListener("error", showPlaybackFallback);
  playButton.addEventListener("click", playFromUserGesture);
  skipButton.addEventListener("click", function () {
    saveVisitState("skipped");
    finishIntro(false);
  });
  playFromUserGesture();
})();
