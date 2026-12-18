// NEMI · n8n Code node "Build acknowledgement email" (workflow 01).
// Put it just before the Gmail node that sends the acknowledgement, in "Run Once for Each Item"
// mode. Gmail node: Email Type = HTML, Subject = {{ $json.subject }}, Message = {{ $json.html }}.
// Wording: app/templates/emails/acknowledgement.txt (J5).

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

// ---- Acknowledgement ----
const received = input.receivedAt ? new Date(input.receivedAt) : new Date();
const due = new Date(received.getTime() + 30 * 24 * 60 * 60 * 1000);
const id = esc(input.requestId);
const step = (label, detail, done) =>
  `<td width="33%" valign="top" style="padding:0 4px;">` +
  `<div style="height:4px;line-height:4px;font-size:0;border-radius:2px;background:${done ? C.success : C.line};">&nbsp;</div>` +
  `<p style="margin:8px 0 0;font-family:${FONT};font-size:13px;font-weight:600;color:${C.ink};">${label}</p>` +
  `<p style="margin:2px 0 0;font-family:${FONT};font-size:12px;line-height:1.4;color:${C.muted};">${detail}</p></td>`;
const timeline =
  `<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="margin:4px 0 24px;"><tr>` +
  step('Received', day(received), true) +
  step('Review', 'By our data protection officer', false) +
  step('Answer', `By ${day(due)}`, false) +
  `</tr></table>`;

const subject = 'We received your request about your personal data';
const html = layout({
  subject,
  preheader: `Reference #${input.requestId}: our answer by ${day(due)} at the latest.`,
  eyebrow: 'Request received',
  accent: C.brand,
  title: 'We received your request',
  requestId: input.requestId,
  body:
    p(hello(input.firstName)) +
    p(`We received your request about your personal data on <strong>${day(received)}</strong>. Its reference is <strong>#${id}</strong>.`) +
    timeline +
    p(`Our data protection officer reviews every request before anything is done with your data. You will receive our answer by <strong>${day(due)}</strong> at the latest, within the one-month limit set by Article 12(3) of the GDPR.`) +
    note('If we need more information to identify you, we will reply to this email. <strong>You do not need to do anything for now.</strong>', C.soft, C.brand),
});

return { json: { ...$json, subject, html } };
