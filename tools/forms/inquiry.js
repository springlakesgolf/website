/* Website forms that post to the club inquiry Apps Script (the same script as
   springlakesgolf.github.io/membership; its code is doPost in tools/forms/build_forms.gs).
   Each form carries a hidden "form" field naming it (membership, events, renewal, contact),
   and the script files each one into its own sheet tab. The hidden "website" field is a honeypot.
   Copied to assets/js/inquiry.js by tools/build.py. */
(function(){
  var FAIL = 'That did not go through. Please call the clubhouse at 905-640-3633.';
  var EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;
  var THANKS = {
    membership: 'Our team will be in touch soon.',
    events: 'Our team will be in touch about your event soon.',
    renewal: 'Our team will confirm your renewal and arrange payment.',
    contact: 'Our team will be in touch soon.'
  };
  // the Dining page links to the membership form with ?interest=social (staff edit E14)
  var mem = document.getElementById('mem-inquiry');
  if (mem && /[?&]interest=social(&|$)/.test(location.search)) mem.elements.interest.value = 'Social membership (clubhouse)';

  function wire(f){
    var kind = f.elements.form.value;
    var note = f.querySelector('.form-note'), btn = f.querySelector('button[type=submit]');
    var label = btn.textContent;
    function val(n){ var el = f.elements[n]; return el && el.value != null ? el.value.trim() : ''; }
    function say(msg, bad){ note.style.display = 'block'; note.textContent = msg; note.style.color = bad ? '#a3261d' : ''; }
    function fail(msg, el){ say(msg, true); btn.disabled = false; btn.textContent = label; if (el) el.focus(); }
    function payload(){
      if (kind === 'membership') return {form: kind, name: val('name'), email: val('email'), membership: val('interest'),
        year: val('year'), referral: val('referral'), club: val('club'), index: val('index'), website: val('website')};
      var p = {};
      Array.prototype.forEach.call(f.elements, function(el){ if (el.name) p[el.name] = el.value.trim(); });
      return p;
    }
    // the first empty required field, or a bad email, stops the send
    function check(){
      var els = f.elements;
      for (var i = 0; i < els.length; i++) {
        var el = els[i];
        if (!el.name || el.name === 'website' || el.type === 'hidden') continue;
        var v = el.value.trim();
        if (el.required && !v) return fail('Please fill in ' + (f.querySelector('label[for="' + el.id + '"]') || {textContent: 'this field'}).textContent.toLowerCase() + '.', el), false;
        if (el.type === 'email' && v && !EMAIL.test(v)) return fail('Please add a valid email address.', el), false;
      }
      if (kind === 'membership') {
        if (!val('name')) return fail('Please add your name.', els.name), false;
        if (!EMAIL.test(val('email'))) return fail('Please add a valid email address.', els.email), false;
        if (!val('interest')) return fail('Please choose what you are interested in.', els.interest), false;
        if (!val('year')) return fail('Please choose when you would like to join.', els.year), false;
      }
      return true;
    }
    f.addEventListener('submit', function(e){
      e.preventDefault();
      if (!check()) return;
      var p = payload();
      btn.disabled = true; btn.textContent = 'Sending';
      fetch(f.getAttribute('data-exec'), {method: 'POST', body: JSON.stringify(p)})
        .then(function(r){ return r.json(); })
        .then(function(res){
          if (!res || !res.ok) return fail((res && res.message) || FAIL);
          // a script that does not know this form answers without naming it: treat that as not sent
          if (kind !== 'membership' && res.form !== kind) return fail(FAIL);
          var who = (p.name || p['rn-name'] || '').split(' ')[0];
          f.reset(); btn.disabled = false; btn.textContent = label;
          say('Thank you' + (who ? ', ' + who : '') + '. ' + THANKS[kind]);
        })
        .catch(function(){ fail(FAIL); });
    });
  }
  Array.prototype.forEach.call(document.querySelectorAll('form[data-exec] input[type=hidden][name=form]'), function(i){ wire(i.form); });
})();
