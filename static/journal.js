/* Daily Journal — small, dependency-free enhancements.
   Everything here is optional: with JavaScript off, the app still works. */
(function () {
  'use strict';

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

  /* 4. Click a saved photo to open it full-size in a lightbox. */
  var savedPhoto = document.querySelector('.photo.view img');
  if (savedPhoto && savedPhoto.getAttribute('src')) {
    var figure = savedPhoto.closest('.photo');
    var openPhoto = function () {
      if (document.querySelector('.lightbox')) return;
      var box = document.createElement('div');
      box.className = 'lightbox';
      box.setAttribute('role', 'dialog');
      box.setAttribute('aria-label', savedPhoto.alt || 'Photo');
      var big = document.createElement('img');
      big.src = savedPhoto.currentSrc || savedPhoto.src;
      big.alt = savedPhoto.alt || '';
      var hint = document.createElement('span');
      hint.className = 'lightbox-hint';
      hint.textContent = 'Click anywhere or press Esc to close';
      box.appendChild(big);
      box.appendChild(hint);
      var close = function () {
        box.remove();
        document.removeEventListener('keydown', onKey);
      };
      var onKey = function (e) { if (e.key === 'Escape') close(); };
      box.addEventListener('click', close);
      document.addEventListener('keydown', onKey);
      document.body.appendChild(box);
    };
    figure.addEventListener('click', openPhoto);
    figure.setAttribute('tabindex', '0');
    figure.setAttribute('role', 'button');
    figure.setAttribute('aria-label', 'Open photo full size');
    figure.addEventListener('keydown', function (e) {
      if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); openPhoto(); }
    });
  }

  /* The page-turn between navigations is now handled by the browser's
     cross-document View Transitions (see style.css); no script needed. */
})();
