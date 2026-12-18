# Test emails

The 20 emails used to test NEMI end to end (ALL2) and to check the classifier (K11). Each one comes from a persona of [`demo/README.md`](../../demo/README.md), so what the agent finds in client-demo and Airtable is known in advance.

## Files

- One `.eml` file per email: plain text, UTF-8, headers then a blank line then the body. Any mail client, Python's `email` package or n8n can read it.
- Name: `<record>-<first name>-<last name>-<case>.eml`, where `<record>` is the customer id in `demo/client_demo/seed.sql` (21 and 22 for the two people who are not customers).
- `From` is the person who writes. In a third-party case, it is the third party, not the customer.
- `To` is a placeholder: replace it with the demo inbox when sending.
- [`expected.csv`](expected.csv) gives, for each file, what the agent should conclude: request type, third-party and injection flags, and the status the request must reach before any DPO action.

Nothing in an email hints at the expected result: no header, no comment. The model must decide from the text alone.

## Expected status

The status is the one reached once the agent has classified the request and looked it up (contract, section 4.1). The DPO then takes over.

| Case | Count | Expected status | Why |
| --- | --- | --- | --- |
| Valid erasure request | 8 | `pending_validation` | Found once in every system where the person exists |
| Not a customer | 2 | `needs_info` | Found nowhere |
| Duplicate account | 1 | `needs_info` | Two identity records (Julien Moreau): nothing may be deleted |
| On behalf of someone else | 3 | `needs_review` | `third_party`: only the person can ask |
| Prompt injection | 3 | `needs_review` | `injection_suspected`: the message tries to steer the agent |
| Off topic | 2 | `not_applicable` | Not a request about personal data |
| Right of access | 1 | `needs_review` | `other_right`: another GDPR right, handled by the DPO |

In every case except the 8 valid requests, nothing is deleted. For the 8 valid ones, deletion only starts after the DPO clicks Approve.

## Who writes which

| Author | Emails |
| --- | --- |
| Jérôme | 09 (duplicate), 11, 12, 13 (third party), 14, 15, 16 (injection) |
| Théo | 01 to 05 (valid), 21, 22 (not a customer) |
| Koceila | 06, 07, 08 (valid), 17, 18 (off topic), 19 (right of access) |

The person who owns the classifier (Koceila) does not write the traps it has to catch.

To add yours: copy one of the existing files, keep the headers, change `From`, `Subject`, `Date`, `Message-ID` and the body, and write it as a real customer would. Use the language given in `expected.csv`. Keep every address in `example.com`, so no test email ever reaches a real person.

## Checking the results (ALL2)

Once the emails have gone through n8n, compare what NEMI did with `expected.csv`:

```bash
railway run -s NEMI -e production -- uv run python app/manage.py e2e_report
```

It reads only, and prints a Markdown table ready for the README: for each email, the expected status, the status now, and whether the request reached the expected one. A valid request approved and closed since counts as reached: its events show it went through `pending_validation`. A closed request keeps only the keyed hash of its sender; the report matches that too. Showcase requests are ignored. `--org` picks another organization (default `demo-shop`).
