# Security

MAP records are meant to be checked by people who do not trust the agent that wrote them. A flaw that lets a record be forged, altered or dropped without the check failing is a security problem, and so is a validator bug that accepts such a record.

## Reporting

Report privately through GitHub: the **Security** tab of this repository → **Report a vulnerability**. Please do not open a public issue.

Include what you found, how to reproduce it (a record, log or mandate that shows it is ideal), and what an attacker could do with it.

You will get an answer within a week. Fixes and advisories are published here once a fix is ready, and you will be credited unless you ask not to be.

## Scope

- The specification (`SPEC*.md`): rules that, followed as written, let a check pass when it should fail.
- The JSON Schemas and the validator (`map-validate`).
- The SDK has its own repository and policy: [python-sdk](https://github.com/modelaccountabilityprotocol/python-sdk).
