/* Daily Journal — small, dependency-free enhancements.
   Everything here is optional: with JavaScript off, the app still works. */
(function () {
  'use strict';
  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)');
  var portrait = window.matchMedia('(max-aspect-ratio: 1/1)');

  /* 1. Keep the handwritten date in step with the hidden date picker. */
  var picker = document.getElementById('entry-date');
  var dateText = document.getElementById('date-text');
  if (picker && dateText) {
    picker.addEventListener('change', function () {
      if (!picker.value) return;
      var part = function (o) {
        return new Date(picker.value + 'T00:00').toLocaleDateString('en-US', o);
      };
      dateText.textContent = part({ weekday: 'short' }) + ', ' +
        part({ month: 'short', day: 'numeric', year: 'numeric' });
    });
    picker.addEventListener('click', function () {
      try { picker.showPicker(); } catch (e) { /* older browsers: native focus */ }
    });
  }

  /* 2. Reveal the custom-time field only when "Custom" is chosen. */
  var slot = document.getElementById('time-slot');
  var customTime = document.getElementById('custom-time');
  if (slot && customTime) {
    slot.addEventListener('change', function () {
      var custom = slot.value === 'custom';
      customTime.hidden = !custom;
      if (custom) customTime.focus();
    });
  }

  /* 3. Preview a freshly chosen photo inside the polaroid. */
  var photoInput = document.getElementById('photo');
  var preview = document.getElementById('photo-preview');
  var polaroid = document.querySelector('.photo');
  if (photoInput && preview) {
    photoInput.addEventListener('change', function () {
      var file = photoInput.files && photoInput.files[0];
      if (!file) return;
      preview.src = URL.createObjectURL(file);
      preview.hidden = false;
      if (polaroid) polaroid.classList.add('has');
      var remove = document.querySelector('input[name="remove_photo"]');
      if (remove) remove.checked = false;
    });
  }

  /* 4. A 3D paper turn when the pager arrows are used. */
  var scene = document.querySelector('.scene');
  var busy = false;
  function pageTurn(href, forward) {
    if (busy || !scene) { window.location.href = href; return; }
    busy = true;
    var sheet = document.createElement('div');
    sheet.className = 'flip-sheet ' + (forward ? 'fwd' : 'back');
    scene.appendChild(sheet);
    var go = function () { window.location.href = href; };
    sheet.addEventListener('animationend', go, { once: true });
    setTimeout(go, 700); // safety net if animationend never fires
  }
  document.querySelectorAll('.pager a.arrow').forEach(function (a) {
    a.addEventListener('click', function (e) {
      if (reduce.matches || portrait.matches ||
          e.metaKey || e.ctrlKey || e.shiftKey || e.button) return;
      e.preventDefault();
      pageTurn(a.getAttribute('href'), a.getAttribute('aria-label') === 'Next page');
    });
  });
})();
