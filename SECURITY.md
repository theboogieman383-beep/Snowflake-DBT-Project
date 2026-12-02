# Security and repository hygiene

This repository intentionally excludes local credentials, private connection profiles, cloud key files, database dumps, and Python virtual environments.

- Use `profiles.yml.example` only as a template. Copy it to `profiles.yml` and fill credentials locally.
- Never commit passwords, API tokens, AWS keys, Snowflake passwords, private keys, or service-account files.
- Recreate Python environments from `requirements.txt`; `.venv/` is not repository content.
- Review staged files before committing. `.gitignore` cannot remove a secret already committed to Git history.
- If a real secret was previously pushed, rotate/revoke it and purge it from Git history using an approved history-rewrite procedure.
