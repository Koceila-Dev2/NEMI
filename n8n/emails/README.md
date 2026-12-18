# HTML emails for n8n

The four emails sent to the requester, as HTML, with the wording of `app/templates/emails/` (J5).
Each file is the code of one n8n Code node that builds the email; the Gmail node after it sends it.

| File | Workflow | Put the Code node before |
| --- | --- | --- |
| `acknowledgement.js` | 01 | the Gmail node "Acknowledge sender only" |
| `needs_info.js` | 01 | the Gmail node that asks the requester for more details |
| `confirmation.js` | 02 | the Gmail node "Send confirmation" |
| `refusal.js` | 03 | the Gmail node "Send refusal" |

## Set up one email

1. Add a Code node just before the Gmail node, in **Run Once for Each Item** mode, and paste the file.
2. Check the **Inputs** block at the top: node names and fields must match the workflow.
3. In the Gmail node, set **Email Type** to **HTML**, **Subject** to `{{ $json.subject }}` and
   **Message** to `{{ $json.html }}`. Keep the recipient expression as it is.

The Code node passes its input through (`...$json`), so the nodes after it see the same data.

## Preview

```
node n8n/emails/preview.mjs /tmp/nemi-emails
```

Renders the four emails with invented data into HTML files to open in a browser.
