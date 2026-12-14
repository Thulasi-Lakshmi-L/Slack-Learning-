# Day 7 Slack + Salesforce + MuleSoft integration labs

This starter project covers Labs 7.1–7.4 from the training sheet.

## Requirements
- Python 3.10+
- A Slack test workspace and Slack app
- Salesforce sandbox/developer org with API access for Lab 7.2
- Optional MuleSoft API; Lab 7.3 has a local mock ERP endpoint

## 1. Create and prepare the project (Windows PowerShell)

```powershell
mkdir day7-integration-lab
cd day7-integration-lab
# Copy the supplied project files into this folder.
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env`. Never commit `.env` or paste tokens into chat.

## 2. Configure the Slack app for Labs 7.2 and 7.3

At https://api.slack.com/apps create an app in a development/test workspace.

Under **OAuth & Permissions**, add Bot Token Scopes:
- `commands`
- `chat:write`

Install/reinstall the app to the test workspace and copy the Bot User OAuth Token (`xoxb-...`) into `SLACK_BOT_TOKEN`.

Under **Basic Information**, copy the Signing Secret into `SLACK_SIGNING_SECRET`.

Create slash commands under **Slash Commands**:
- `/account` Request URL: `https://YOUR_PUBLIC_HOST/slack/events`
- `/order` Request URL: `https://YOUR_PUBLIC_HOST/slack/events`

For local testing, expose port 3000 using a trusted HTTPS tunnel such as ngrok, then use its HTTPS URL. Start the app before verifying the request URL.

Invite the bot to the channel if you want it to post there. Slash command responses in this project are ephemeral (visible only to the person who ran the command).

## 3. Lab 7.1 — deal-won incoming webhook

In Slack, create an Incoming Webhook for a private test channel and copy its URL to `SLACK_INCOMING_WEBHOOK_URL`.

Set a long random value for `WEBHOOK_SHARED_SECRET`.

Run the app:

```powershell
python app.py
```

In a second PowerShell window, test the webhook:

```powershell
$body = @{
  opportunity_name = "FMCG Regional Supply Agreement"
  account_name = "ABC Retailers"
  amount = 125000
  owner = "Demo Sales Rep"
  closed_at = "2026-12-07T09:30:00+05:30"
} | ConvertTo-Json

Invoke-RestMethod -Method Post `
  -Uri "http://127.0.0.1:3000/webhooks/deal-won" `
  -Headers @{"X-Webhook-Secret"="replace-with-a-long-random-secret"} `
  -ContentType "application/json" -Body $body
```

Expected: a formatted “Deal won!” Block Kit card appears in the webhook channel.
Wrong/missing secret should return HTTP 401. Missing required fields should return HTTP 400.

This simulates Salesforce making an outbound HTTP call. For a real Salesforce Flow callout, use a Named Credential / External Credential and an approved authentication design; do not hardcode the secret in Apex or Flow text.

## 4. Lab 7.2 — `/account <name>`

### Salesforce access
The app needs a Salesforce REST API access token and instance URL. Use a Salesforce sandbox/developer org and an approved OAuth flow. Salesforce recommends External Client Apps for new integrations; creation of new Connected Apps is restricted beginning Spring '26.

For a quick local sandbox exercise, you can authenticate with Salesforce CLI and use an access token for testing, but remember that CLI tokens are temporary and are not a production credential-management solution:

```powershell
sf org login web --alias day7-sandbox --instance-url https://test.salesforce.com
sf org display --target-org day7-sandbox --verbose
```

Copy the access token and instance URL into `.env` as `SF_ACCESS_TOKEN` and `SF_INSTANCE_URL`. Keep the terminal output private because it contains credentials.

The Salesforce integration user must have API Enabled and read access to Account, Opportunity, Owner, and the fields queried in `salesforce_client.py`.

Run/restart the app, then in Slack:
- `/account Acme`
- `/account a` (may return several matches)
- `/account ThisNameShouldNotExist` (no results)

Expected: an account card with owner, opportunities, last activity, and an **Open in Salesforce** link. The app caps results at five, handles no results, and reports API errors without exposing credentials.

## 5. Lab 7.3 — order API with timeout and retries

No MuleSoft environment? Leave `MULESOFT_API_BASE_URL` blank. The project uses a local mock ERP service.

Try these Slack commands:
- `/order ORD-1001` → Shipped
- `/order ORD-1002` → Processing
- `/order ORD-1003` → Credit Hold
- `/order ORD-9999` → not found / HTTP 404

The client has an 8-second read timeout and retries transient GET failures (429, 500, 502, 503, 504) with exponential back-off. Logs show the failure path. For a real MuleSoft API, set `MULESOFT_API_BASE_URL` and optionally `MULESOFT_API_KEY` in `.env`. Confirm the exact API path, auth method, and header with the MuleSoft API owner.

## 6. Lab 7.4 — OAuth installation into a second workspace

This is a separate OAuth-enabled app entry point (`app_oauth.py`).

Add to `.env`:
```dotenv
SLACK_CLIENT_ID=your-client-id
SLACK_CLIENT_SECRET=your-client-secret
```

In the Slack app settings:
1. **OAuth & Permissions** → Redirect URLs → add `https://YOUR_PUBLIC_HOST/slack/oauth_redirect`.
2. Ensure the app has `commands` and `chat:write` scopes.
3. Enable distribution / allow installation into the second test workspace according to your Slack app's distribution settings.
4. Run `python app_oauth.py` behind HTTPS.
5. Open `https://YOUR_PUBLIC_HOST/slack/install` and authorize installation in the second test workspace.
6. Confirm a separate installation folder is created under `data/installations`.

Use a persistent, access-controlled database-backed installation store for production. The file store is only for this lab. Keep `data/`, `.env`, access tokens and client secrets private.

## 7. Python self-study topics from the sheet

- **OAuth:** delegated authorization; an app receives scoped tokens after a workspace/org authorizes it.
- **Datetime/time zones:** store timestamps in UTC (ISO 8601), convert to local zones only for display. Use `zoneinfo.ZoneInfo("Asia/Kolkata")` for IST and `zoneinfo.ZoneInfo("Australia/Adelaide")` for Adelaide (AEDT applies only during daylight-saving periods).
- **Regex:** use `re.fullmatch()` for strict ID validation, e.g. `re.fullmatch(r"ORD-[0-9]{4}", order_id)`.
- **Retries:** retry transient failures, not validation errors or most 4xx responses. Use timeouts and bounded exponential back-off.

## 8. FMCG distribution use case: source of truth

| Information | System of record | Why |
|---|---|---|
| Account, sales rep/owner, opportunities, CRM activity | Salesforce | CRM/customer and sales relationship data |
| Dealer order status, fulfilment, inventory, credit limit | ERP exposed through MuleSoft | Operational transaction data |
| Slack message/card | Slack | Presentation and collaboration, not the system of record |

A real credit-limit check should come from the ERP through MuleSoft, not be guessed from Salesforce. Slack should display only the minimum business data needed by the channel.

## 9. Submission checklist

- [ ] Day 7 Daily Output Record
- [ ] Git commit link(s)
- [ ] Lab 7.1 screenshot: deal-won Block Kit card in Slack
- [ ] Lab 7.2 screenshot: account card with owner, opportunities, last activity and Open in Salesforce
- [ ] Lab 7.2 evidence: no-result and multiple-match behavior
- [ ] Lab 7.3 screenshot: order status card
- [ ] Lab 7.3 log evidence: retry/timeout behavior (you can temporarily point to an unavailable test URL to trigger connection failures)
- [ ] Lab 7.4 screenshot: app installed in the second sandbox workspace

## Important safety notes
- Use test workspaces and sandbox data.
- Do not commit `.env`, tokens, client secrets, or webhook URLs.
- Use HTTPS for Slack request URLs.
- Use least-privilege Slack scopes and Salesforce permissions.
- The included mock MuleSoft endpoint is demo-only, not a production ERP integration.
