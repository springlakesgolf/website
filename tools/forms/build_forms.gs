/**
 * Two parts. doPost at the bottom is the club inquiry web app every website form posts to.
 * buildAll builds the three Google Forms the website links to (staff edits E6 and E8, 2026-10-16):
 *   1. 2027 Camp Waitlist      open now, each entry emails Braeden
 *   2. 2027 Camp Registration  built closed; open it in December
 *   3. Lost Item Report        open now, each report emails reception
 * Each form gets its own response Sheet in the same Drive.
 *
 * Run once: script.google.com > New project > paste this file > run buildAll.
 * Approve the permissions, then copy the three "live" links from the log into
 * tools/forms/config.json. Running it again makes a second set, so run it once.
 */

// Who gets each alert: Script Properties > alerts, JSON {"waitlist": ..., "registration": ..., "lost": ...}.
// Kept out of this file because the repo is public. A missing address just skips that alert.
var ALERTS = JSON.parse(PropertiesService.getScriptProperties().getProperty('alerts') || '{}');

var WEEKS = ['Week 1: July 5 to 9', 'Week 2: July 19 to 23', 'Week 3: August 2 to 6', 'Week 4: August 16 to 20'];
var AGES = ['6', '7', '8', '9', '10', '11', '12', '13', '14'];

function buildAll() {
  var out = {
    waitlist: buildWaitlist_(),
    registration: buildRegistration_(),
    lost: buildLost_()
  };
  var ids = {};
  Object.keys(out).forEach(function (k) { ids[out[k].form.getId()] = k; });
  PropertiesService.getScriptProperties().setProperty('forms', JSON.stringify(ids));
  Object.keys(out).forEach(function (k) {
    ScriptApp.newTrigger('notify').forForm(out[k].form).onFormSubmit().create();
    Logger.log('%s live: %s', k, out[k].form.getPublishedUrl());
    Logger.log('%s edit: %s', k, out[k].form.getEditUrl());
    Logger.log('%s responses: %s', k, out[k].sheet.getUrl());
  });
}

function newForm_(title, description, confirmation) {
  var form = FormApp.create(title);
  form.setDescription(description);
  form.setConfirmationMessage(confirmation);
  form.setCollectEmail(false);
  form.setShowLinkToRespondAgain(false);
  try { form.setRequireLogin(false); } catch (e) {}
  var sheet = SpreadsheetApp.create(title + ' (responses)');
  form.setDestination(FormApp.DestinationType.SPREADSHEET, sheet.getId());
  return {form: form, sheet: sheet};
}

function text_(form, title, required, help) {
  var it = form.addTextItem().setTitle(title).setRequired(!!required);
  if (help) it.setHelpText(help);
  return it;
}

function email_(form) {
  text_(form, 'Email', true).setValidation(FormApp.createTextValidation().requireTextIsEmail().build());
}

function contact_(form, who) {
  text_(form, who, true);
  email_(form);
  text_(form, 'Phone', true);
}

function camper_(form) {
  text_(form, 'Camper name', true);
  form.addListItem().setTitle('Camper age next summer').setChoiceValues(AGES).setRequired(true);
  form.addCheckboxItem().setTitle('Which weeks?').setChoiceValues(WEEKS).setRequired(true);
  form.addMultipleChoiceItem().setTitle('Are you a Spring Lakes member family?').setChoiceValues(['Yes', 'No']).setRequired(true);
}

function buildWaitlist_() {
  var f = newForm_('Spring Lakes Summer Camp 2027 Waitlist',
    'Join the list for Spring Lakes Summer Camp 2027, for golfers aged 6 to 14. We will contact you when registration opens in December. ' +
    'One form per camper, please.',
    'Thank you. You are on the 2027 camp list, and our team will be in touch when registration opens.');
  contact_(f.form, 'Parent or guardian name');
  camper_(f.form);
  f.form.addParagraphTextItem().setTitle('Anything we should know?');
  return f;
}

function buildRegistration_() {
  var f = newForm_('Spring Lakes Summer Camp 2027 Registration',
    'Register a camper for Spring Lakes Summer Camp 2027. Ages 6 to 14, 9 am to 4 pm, five days a week. ' +
    'Camp is $599 per camper and includes a golf polo, lunch and a freezie every day. ' +
    'Spots are first come, first served. One form per camper, please.',
    'Thank you. Our team will contact you to arrange payment, and your spot is confirmed once payment is received.');
  contact_(f.form, 'Parent or guardian name');
  camper_(f.form);
  f.form.addListItem().setTitle('Polo size').setChoiceValues(['Youth XS', 'Youth S', 'Youth M', 'Youth L', 'Youth XL', 'Adult S', 'Adult M']).setRequired(true);
  f.form.addMultipleChoiceItem().setTitle('Golf experience').setChoiceValues(['New to golf', 'Some experience', 'Plays regularly']).setRequired(true);
  f.form.addParagraphTextItem().setTitle('Allergies or medical notes').setHelpText('Write "None" if there are none.').setRequired(true);
  text_(f.form, 'Emergency contact name', true, 'Someone other than the parent above, if possible.');
  text_(f.form, 'Emergency contact phone', true);
  f.form.addMultipleChoiceItem().setTitle('May we include your camper in club photos?').setChoiceValues(['Yes', 'No']).setRequired(true);
  f.form.addCheckboxItem().setTitle('Camp fee')
    .setChoiceValues(['I understand camp is $599 per camper, and our team will contact me to arrange payment.']).setRequired(true);
  f.form.addParagraphTextItem().setTitle('Anything we should know?');
  f.form.setAcceptingResponses(false);
  f.form.setCustomClosedFormMessage('Registration for Spring Lakes Summer Camp 2027 opens in December. Join the waitlist to hear first.');
  return f;
}

function buildLost_() {
  var f = newForm_('Spring Lakes Lost Item Report',
    'Lost something at the club? Tell us what it is and where you last had it. Our team checks this list against items turned in to the pro shop and clubhouse, and will call you if it turns up.',
    'Thank you. Our team will contact you if your item is turned in.');
  contact_(f.form, 'Your name');
  text_(f.form, 'What did you lose?', true, 'For example: 7 iron, rangefinder, black jacket.');
  f.form.addParagraphTextItem().setTitle('Description').setHelpText('Brand, colour, any name or markings.').setRequired(true);
  f.form.addMultipleChoiceItem().setTitle('Where?')
    .setChoiceValues(['North Course', 'East Course', 'South Course', 'Practice range', 'Clubhouse or patio', 'Parking lot', 'Not sure']).setRequired(true);
  text_(f.form, 'Hole or area', false);
  f.form.addDateItem().setTitle('Date lost').setRequired(true);
  return f;
}

/** Runs on every submission: emails the answers to that form's alert address. */
function notify(e) {
  var ids = JSON.parse(PropertiesService.getScriptProperties().getProperty('forms') || '{}');
  var key = ids[e.source.getId()];
  if (!key || !ALERTS[key]) return;
  var lines = e.response.getItemResponses().map(function (r) {
    var a = r.getResponse();
    return r.getItem().getTitle() + ': ' + (Array.isArray(a) ? a.join(', ') : a);
  });
  MailApp.sendEmail(ALERTS[key], 'New ' + e.source.getTitle().replace('Spring Lakes ', ''), lines.join('\n') +
    '\n\nAll responses: ' + SpreadsheetApp.openById(e.source.getDestinationId()).getUrl());
}

/* ==========================================================================
 * Website inquiry forms (go-live audit 2026-12-07, website blocker 2).
 * This doPost is the code of the club inquiry Apps Script, the one web app every website form posts to
 * (INQUIRY_EXEC in tools/build.py, also used by springlakesgolf.github.io/membership). Each post is JSON
 * with a "form" field naming the form, and each form is filed into its own tab of the script's sheet:
 *   membership  Membership       events  Events       renewal  Renewal       contact  Contact
 * A post with no "form" field is a membership inquiry with today's field names, so redeploying this cannot
 * break the live Memberships form. The tab gets its header row the first time; columns are matched by header
 * name, so an existing tab keeps its own order and a missing header is added at the end.
 * A filled "website" honeypot is answered ok and dropped. Cells that start like a formula are kept as text.
 * The answer names the form back ({ok: true, form: ...}); the website only thanks the golfer when it does.
 * Alerts: Script Properties > alerts may also hold "membership", "events", "renewal", "contact" addresses.
 * Sheet: the spreadsheet this script is bound to, or Script Properties > SHEET_ID for a standalone script.
 * The Membership tab name can be set with Script Properties > membershipTab (to keep an existing tab).
 * ======================================================================== */

var INQUIRY_FAIL = 'That did not go through. Please call the clubhouse at 905-640-3633.';
var INQUIRY_MAX = 10 * 1024;  // bytes per post
var INQUIRY_FORMS = {
  membership: {tab: 'Membership', cols: [['Name', 'name'], ['Email', 'email'], ['Interest', 'membership'],
                                        ['Year', 'year'], ['Referral', 'referral'],
                                        ['Current club', 'club'], ['Handicap index', 'index']]},
  events: {tab: 'Events', cols: [['Name', 'name'], ['Email', 'email'], ['Phone', 'phone'], ['Message', 'message']]},
  renewal: {tab: 'Renewal', cols: [['Full name', 'rn-name'], ['Membership number', 'rn-no'], ['Membership category', 'rn-cat'],
                                   ['Email', 'rn-email'], ['Phone', 'rn-phone'], ['Preferred payment', 'rn-pay'], ['Notes', 'rn-notes']]},
  contact: {tab: 'Contact', cols: [['Name', 'name'], ['Email', 'email'], ['Phone', 'phone'], ['Topic', 'interest'], ['Message', 'message']]}
};

function doPost(e) {
  try {
    var raw = e && e.postData && e.postData.contents || '';
    if (!raw || raw.length > INQUIRY_MAX) return inquiryJson_({ok: false, message: INQUIRY_FAIL});
    var b = JSON.parse(raw);
    var kind = String(b.form || 'membership').trim().toLowerCase();
    var spec = INQUIRY_FORMS[kind];
    if (!spec) return inquiryJson_({ok: false, message: INQUIRY_FAIL});
    if (String(b.website || '').trim()) return inquiryJson_({ok: true, form: kind});  // honeypot: drop it quietly
    var row = {Received: Utilities.formatDate(new Date(), 'America/Toronto', 'yyyy-MM-dd HH:mm')};
    spec.cols.forEach(function (c) { row[c[0]] = inquirySafe_(b[c[1]]); });
    var email = row['Email'];
    if (!email || !/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(email)) return inquiryJson_({ok: false, message: INQUIRY_FAIL});
    var lock = LockService.getScriptLock();
    lock.waitLock(10000);
    try { inquiryAppend_(inquiryTab_(kind, spec), row); } finally { lock.releaseLock(); }
    if (typeof inboxForward_ === 'function') {  // inbox_forward.gs: a copy to the staff app's Inquiries inbox, off until its Script Properties are set
      var sent = {};
      spec.cols.forEach(function (c) { sent[c[1]] = b[c[1]]; });
      inboxForward_(kind, sent);
    }
    inquiryAlert_(kind, spec, row);
    return inquiryJson_({ok: true, form: kind});
  } catch (err) {
    console.error(err);
    return inquiryJson_({ok: false, message: INQUIRY_FAIL});
  }
}

function inquiryJson_(o) { return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON); }

// a cell that starts with = + - or @ would run as a formula in Sheets
function inquirySafe_(v) {
  v = String(v == null ? '' : v).replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f]/g, '').trim().slice(0, 2000);
  return /^[=+\-@]/.test(v) ? "'" + v : v;
}

function inquiryBook_() {
  var id = PropertiesService.getScriptProperties().getProperty('SHEET_ID');
  return id ? SpreadsheetApp.openById(id) : SpreadsheetApp.getActiveSpreadsheet();
}

function inquiryTab_(kind, spec) {
  var ss = inquiryBook_();
  var name = (kind === 'membership' && PropertiesService.getScriptProperties().getProperty('membershipTab')) || spec.tab;
  var sh = ss.getSheetByName(name);
  if (!sh) {
    sh = ss.insertSheet(name);
    var head = ['Received'].concat(spec.cols.map(function (c) { return c[0]; }));
    sh.getRange(1, 1, 1, head.length).setValues([head]).setFontWeight('bold').setBackground('#323C60').setFontColor('#ffffff');
    sh.setFrozenRows(1);
  }
  return sh;
}

// appends one row, matching columns by header name; a header the tab lacks is added at the end
function inquiryAppend_(sh, row) {
  var width = Math.max(sh.getLastColumn(), 1);
  var head = sh.getRange(1, 1, 1, width).getDisplayValues()[0].map(function (h) { return String(h).trim(); });
  Object.keys(row).forEach(function (k) {
    if (head.indexOf(k) < 0) {
      var at = head[head.length - 1] === '' && head.length === 1 ? 0 : head.length;
      head[at] = k;
      sh.getRange(1, at + 1).setValue(k).setFontWeight('bold');
    }
  });
  sh.appendRow(head.map(function (h) { return row.hasOwnProperty(h) ? row[h] : ''; }));
}

function inquiryAlert_(kind, spec, row) {
  if (!ALERTS[kind]) return;
  var lines = ['Received'].concat(spec.cols.map(function (c) { return c[0]; })).map(function (h) { return h + ': ' + row[h]; });
  try {
    MailApp.sendEmail({to: ALERTS[kind], replyTo: row['Email'], subject: 'New website ' + kind + ' form',
                       body: lines.join('\n') + '\n\nAll entries: ' + inquiryBook_().getUrl()});
  } catch (err) { console.error(err); }
}
