# Security policy

## Supported versions

Only the latest release of ShockwaveTR (2.0) receives security fixes.

## Reporting a vulnerability

**Please do not open a public issue for a security problem.**

Use GitHub's private reporting instead:

1. Go to the **Security** tab of this repository.
2. Click **Report a vulnerability**.
3. Describe what you found and how to reproduce it.

I will do my best to reply within about a week, keep you updated, and credit you in the fix if you wish.

## What counts as a vulnerability

- Command or code injection through anything the tool accepts (targets, usernames, URLs, file names, environment variables).
- Writing or reading files outside the data folders (history, reports, preferences).
- Leaking secrets, for example an API key showing up in output, history, reports or logs.
- Unsafe handling of data returned by external services.

## What does not

- Results being inaccurate or incomplete. Geolocation, carrier and username results come from third parties and are documented as approximate.
- Using the tool against people. ShockwaveTR is meant for public information and legitimate analysis; misuse is a conduct issue, not a vulnerability. See *Responsible use* in the README.
- Problems in the third-party services the tool queries.

## Handling your own data

- Queries and reports are saved **in plain text** on your machine. See *Privacy* in the README for what leaves it and how to turn history off.
- Keep your `.env` file (and any API key) out of version control. It is already in `.gitignore`.
