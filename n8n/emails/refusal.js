// NEMI · n8n Code node "Build refusal email" (workflow 03).
// Put it just before the Gmail node "Send refusal", in "Run Once for Each Item" mode.
// Gmail node: Email Type = HTML, Subject = {{ $json.subject }}, Message = {{ $json.html }}.
// Wording: app/templates/emails/refusal.txt (J5).

// ---- Inputs: adapt the node names if yours differ ----
const ORG = 'Demo Shop';
const input = {
  requestId: $('Configure Django and tenant').item.json.request_id,
  firstName: $('Configure Django and tenant').item.json.first_name,
  reason: $('Configure Django and tenant').item.json.reason,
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

// ---- Refusal ----
const id = esc(input.requestId);
const reason = esc(String(input.reason || '').trim()).replace(/\r?\n/g, '<br>');

const subject = 'Our answer to your request about your personal data';
const html = layout({
  subject,
  preheader: `Reference #${input.requestId}: our decision and your right to complain to the CNIL.`,
  eyebrow: 'Our decision',
  accent: C.action,
  title: 'Our answer to your request',
  requestId: input.requestId,
  body:
    p(hello(input.firstName)) +
    p(`We have reviewed your request (reference <strong>#${id}</strong>). We cannot act on it, for the following reason:`) +
    note(reason, C.soft, C.muted) +
    p('If you disagree with this decision, you can lodge a complaint with the CNIL, the French data protection authority:') +
    button('Lodge a complaint with the CNIL', 'https://www.cnil.fr/fr/plaintes', false) +
    p('By post: CNIL, 3 place de Fontenoy, TSA 80715, 75334 Paris Cedex 07, France.', 13, C.muted) +
    p('You can also take the matter to court (Article 12(4) of the GDPR). For any question, reply to this email.'),
});

return { json: { ...$json, subject, html } };
