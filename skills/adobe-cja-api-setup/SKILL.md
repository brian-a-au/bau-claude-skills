---
name: adobe-cja-api-setup
description: Set up Adobe CJA and AEP API access with OAuth Server-to-Server auth. Use when configuring credentials for cja_auto_sdr or other CJA/AEP integrations, or troubleshooting OAuth 401/403, invalid_client, or invalid_scope errors. For the Adobe Analytics API 2.0, use adobe-analytics-api-setup instead.
---

# Adobe CJA / AEP API Setup

Configure OAuth Server-to-Server credentials for the Customer Journey Analytics (CJA) and Adobe Experience Platform (AEP) APIs. Use this for `cja_auto_sdr` and other CJA or AEP integrations.

For the Adobe Analytics report-suite tool (`aa_auto_sdr`), the setup is different (a different API and product profile). Use the `adobe-analytics-api-setup` skill for that.

## When to use

- Setting up credentials for `cja_auto_sdr` or another CJA/AEP integration.
- Diagnosing `401`, `403`, `invalid_client`, `invalid_scope`, or `unauthorized_client` errors on a CJA or AEP API call.

## Prerequisites

Confirm the user has:

- Access to Adobe Experience Cloud with CJA and/or AEP.
- Access to the Adobe Developer Console with permission to create integrations.
- A System Administrator or Developer role (needed to create OAuth credentials).
- The right product profiles assigned in the Admin Console.

## Developer Console setup

1. Open the [Adobe Developer Console](https://developer.adobe.com/console/), sign in, and confirm the correct organization (top-right).
2. Create a new project with a descriptive name.
3. Add the **Customer Journey Analytics** API. Choose **OAuth Server-to-Server**. Select a product profile that can reach the target Data Views.
4. Add the **Experience Platform API** as well. Choose **OAuth Server-to-Server** and a product profile.

Both APIs share the same OAuth credentials.

> **Add the AEP API even for CJA-only work.** It associates the service account with an Experience Platform product profile, which CJA API authentication requires. Missing this is the most common cause of `403` errors. This is specific to CJA. The Adobe Analytics API does not need it.

## Credentials

Collect these four values from the OAuth Server-to-Server credential:

| Credential | Where | Example |
|------------|-------|---------|
| Organization ID | Project overview | `ABC123DEF456@AdobeOrg` |
| Client ID | Credential details | `cm1234567890abcdef...` |
| Client Secret | "Retrieve client secret" | `YOUR_CLIENT_SECRET` |
| Scopes | Credential scopes | space/comma-separated scope string |

Copy the scopes string exactly as shown. Editing it causes `invalid_scope`.

## Configuration methods

`cja_auto_sdr` looks for credentials in this order: a profile (`--profile NAME` or `CJA_PROFILE`), then environment variables, then `config.json` or the file given with `--config-file`. Since 3.14.0 it loads the nearest `.env` file into the environment, from the working folder or a parent folder, so a `.env` file counts as environment variables. Field names are the same everywhere: `ORG_ID`, `CLIENT_ID`, `SECRET`, `SCOPES`. The files use the same names in lower case.

```json
// config.json
{
  "org_id": "ABC123DEF456@AdobeOrg",
  "client_id": "YOUR_CLIENT_ID",
  "secret": "YOUR_CLIENT_SECRET",
  "scopes": "your_scopes_from_developer_console"
}
```

```bash
# environment variables
export ORG_ID="ABC123DEF456@AdobeOrg"
export CLIENT_ID="YOUR_CLIENT_ID"
export SECRET="YOUR_CLIENT_SECRET"
export SCOPES="openid,AdobeID,read_organizations,additional_info.projectedProductContext"
```

For several orgs, `cja_auto_sdr --profile-add NAME` writes `~/.cja/orgs/NAME/config.json`, with mode 0600. A profile name starts with a letter or a digit, has 64 characters or fewer, and holds letters, digits, dots, underscores and hyphens. `cja-audit-log-monitor` 0.1.6 and newer reads the same profiles with `--profile NAME`. Its own order differs, so see the `cja-audit-log-monitor` skill. `chd` (cja-health-duckdb) reads them too, and the `cja-health-duckdb` skill covers its order. The tools warn when the group or other users can read a credential file. Run `chmod 600` on it.

Never commit credentials. Add `config.json` and `.env` to `.gitignore`. Use a secrets store in CI.

## Top errors

| Error | Likely cause | Fix |
|-------|--------------|-----|
| `invalid_client` | Wrong/expired Client ID or Secret | Re-copy both from Developer Console; check for stray spaces |
| `invalid_scope` | Scopes string edited | Paste scopes exactly as shown |
| `unauthorized_client` | OAuth S2S not the selected auth type | Confirm the credential is OAuth Server-to-Server |
| `403 Forbidden` | Service account not on a required product profile, or AEP API missing | Add both CJA + AEP APIs; assign product profiles; wait 5-10 min |
| `401 Unauthorized` | Expired token or regenerated credentials | Confirm Org ID and current Secret |

Check the setup with `cja_auto_sdr --show-config`, which shows the source and the masked client ID with no call to Adobe. Then run `cja_auto_sdr --profile-test NAME`. It reports sign-in and the data views call apart, and `--format json` names a failure with a code, e.g., `bad_secret` or `no_product_access`.

For the full error catalog, product-profile detail, and a step-by-step troubleshooting checklist, see [reference.md](reference.md).
