// NEMI · n8n Code node "Build needs-info email" (workflow 01).
// Put it just before the Gmail node that asks the requester for more details, in "Run Once for
// Each Item" mode. Gmail node: Email Type = HTML, Subject = {{ $json.subject }},
// Message = {{ $json.html }}. Wording: app/templates/emails/needs_info.txt (J5).

// ---- Inputs: adapt the node names if yours differ ----
const ORG = 'Demo Shop';
const input = {
  requestId: $('Register once').item.json.request_id,
  receivedAt: $('Normalize message').item.json.received_at,
  firstName: $('Resolve target safely').item.json.classification?.first_name,
};

// ---- Helpers and layout: the same in the four emails, nothing to change ----
const FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif";
const MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace";
const C = {
  ink: '#0A0A25', muted: '#5B6474', line: '#E1E6F0', soft: '#F1F3F8', canvas: '#EEF3FD',
  brand: '#573EEC', action: '#2B2BA8', success: '#0F766E', warning: '#C2410C', warningSoft: '#FCEDE5',
};
const esc = (value) => String(value ?? '').replace(/[&<>"']/g, (c) => (
  { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]
));
const day = (value) => new Date(value).toLocaleDateString('en-GB', {
  day: 'numeric', month: 'long', year: 'numeric', timeZone: 'Europe/Paris',
});
const hello = (name) => {
  const first = String(name ?? '').trim().slice(0, 40);
  return `Hello${first ? ' ' + esc(first) : ''},`;
};
const p = (html, size = 15, color = C.ink) =>
  `<p style="margin:0 0 16px;font-family:${FONT};font-size:${size}px;line-height:1.6;color:${color};">${html}</p>`;
const note = (html, background, edge) =>
  `<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="margin:0 0 16px;"><tr>` +
  `<td style="background:${background};border-left:3px solid ${edge};border-radius:6px;padding:14px 16px;` +
  `font-family:${FONT};font-size:14px;line-height:1.6;color:${C.ink};">${html}</td></tr></table>`;
const button = (label, href, filled = true) =>
  `<table role="presentation" cellpadding="0" cellspacing="0" border="0" style="margin:4px 0 20px;"><tr>` +
  `<td bgcolor="${filled ? C.action : '#FFFFFF'}" style="border-radius:8px;${filled ? '' : `border:1px solid ${C.action};`}">` +
  `<a href="${esc(href)}" style="display:inline-block;padding:12px 22px;font-family:${FONT};font-size:15px;` +
  `font-weight:600;color:${filled ? '#FFFFFF' : C.action};text-decoration:none;border-radius:8px;">${label}</a>` +
  `</td></tr></table>`;

function layout({ subject, preheader, eyebrow, accent, title, body, requestId }) {
  return `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light">
<title>${esc(subject)}</title>
</head>
<body style="margin:0;padding:0;background:${C.canvas};">
<div style="display:none;max-height:0;overflow:hidden;opacity:0;">${esc(preheader)}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background:${C.canvas};">
<tr><td align="center" style="padding:32px 16px;">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="max-width:560px;">
<tr><td style="padding:0 4px 14px;font-family:${FONT};font-size:14px;font-weight:700;color:${C.ink};">${esc(ORG)}<span style="font-weight:400;color:${C.muted};"> &middot; Privacy team</span></td></tr>
<tr><td style="background:#FFFFFF;border:1px solid ${C.line};border-top:4px solid ${accent};border-radius:12px;padding:32px 28px;">
<p style="margin:0 0 6px;font-family:${FONT};font-size:12px;font-weight:600;letter-spacing:0.06em;text-transform:uppercase;color:${accent};">${eyebrow}</p>
<h1 style="margin:0 0 20px;font-family:${FONT};font-size:22px;line-height:1.3;font-weight:700;color:${C.ink};">${title}</h1>
${body}
<p style="margin:24px 0 0;font-family:${FONT};font-size:15px;line-height:1.6;color:${C.ink};">The ${esc(ORG)} privacy team</p>
</td></tr>
<tr><td style="padding:16px 4px 0;font-family:${FONT};font-size:12px;line-height:1.5;color:${C.muted};">Reference #${esc(requestId)} &middot; This email answers a request about your personal data under the GDPR. Reply to it to reach our privacy team.</td></tr>
</table>
</td></tr>
</table>
</body>
</html>`;
}

// ---- Needs info ----
const received = input.receivedAt ? new Date(input.receivedAt) : new Date();
const due = new Date(received.getTime() + 30 * 24 * 60 * 60 * 1000);
const id = esc(input.requestId);
const li = (html) =>
  `<li style="margin:0 0 6px;font-family:${FONT};font-size:15px;line-height:1.6;color:${C.ink};">${html}</li>`;

const subject = 'We need a little more information about your request';
const html = layout({
  subject,
  preheader: 'Reply to this email so that we can find your account.',
  eyebrow: 'Action needed',
  accent: C.warning,
  title: 'We need a little more information',
  requestId: input.requestId,
  body:
    p(hello(input.firstName)) +
    p(`Thank you for your request of <strong>${day(received)}</strong> (reference <strong>#${id}</strong>).`) +
    p('We could not match it to a single customer account with the details we received. To make sure we act on your data, and only yours, please <strong>reply to this email</strong> with:') +
    `<ul style="margin:0 0 16px;padding-left:22px;">` +
    li('the email address you used with us, if it is not the one you wrote from;') +
    li('an order number, if you have one.') +
    `</ul>` +
    note('<strong>Please do not send a copy of an identity document.</strong> We do not need it.', C.warningSoft, C.warning) +
    p(`Your request stays open. We will continue as soon as we receive your reply, and we will answer you by <strong>${day(due)}</strong> at the latest.`),
});

return { json: { ...$json, subject, html } };
