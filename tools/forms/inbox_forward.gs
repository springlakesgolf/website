/**
 * Website inquiries to the staff app's inbox (springlakes-tournaments Part IQ1, docs/INQUIRIES-SPEC.md).
 *
 * inboxForward_ sends one inquiry the sheet has already saved to the staff app (Office, Inquiries). It does nothing until both
 * Script Properties are set: inboxUrl (the app's /api/inquiries address) and inboxSecret (the same value as INQUIRY_INBOX_SECRET
 * on Vercel). It never throws and never changes what the golfer sees: if the app is down the sheet still has the row. It logs only
 * the answer code, never a name or an email. Each post carries its own id, so the app never keeps the same inquiry twice.
 */
function inboxForward_(form, fields, opt) {
  try {
    var props = PropertiesService.getScriptProperties();
    var url = props.getProperty('inboxUrl');
    var secret = props.getProperty('inboxSecret');
    if (!url || !secret) return null;
    // Optional Script Property inboxForms, a comma list (for example "contact"): only those forms are copied to the app; the rest stay sheet only.
    var only = String(props.getProperty('inboxForms') || '').toLowerCase().split(',').map(function (f) { return f.trim(); }).filter(String);
    if (only.length && only.indexOf(form) < 0) return null;
    var payload = {
      id: (opt && opt.id) || Utilities.getUuid(),
      form: form,
      received: (opt && opt.received) || new Date().toISOString(),
      fields: fields || {}
    };
    var res = UrlFetchApp.fetch(url, {
      method: 'post',
      contentType: 'application/json',
      payload: JSON.stringify(payload),
      headers: {Authorization: 'Bearer ' + secret},
      muteHttpExceptions: true,
      followRedirects: false
    });
    var code = res.getResponseCode();
    if (code !== 200) console.warn('Inbox forward answered ' + code);
    return code;
  } catch (err) {
    console.warn('Inbox forward failed: ' + err);
    return null;
  }
}

/**
 * Run once from the editor (function menu: inboxTest, then Run) after setting the two Script Properties. It asks for the permission
 * to reach the app if needed and sends one row named TEST to Office, Inquiries. Close that row in the app afterwards.
 */
function inboxTest() {
  var code = inboxForward_('contact', {
    name: 'TEST Inbox check', email: 'test@example.com', phone: '', interest: 'TEST',
    message: 'TEST row sent by inboxTest in the Apps Script. Close it.'
  });
  console.log(code === 200 ? 'ok: the TEST row is in Office, Inquiries.' : 'Not sent (answer ' + code + '). Check inboxUrl and inboxSecret.');
}
