# Security policy

## Supported versions

Only the latest commit on `main` is supported. The project has no releases; fixes land on `main`.

## Reporting a vulnerability

Report privately through GitHub: https://github.com/asdat/rattle-rate-limiter/security/advisories/new

Please do not open a public issue for a suspected vulnerability. Include the commit, the input state and command (or the property and Z3 model), what the README or the contracts promise, and what the code does instead. [`.oss-scanner/threat_model.md`](.oss-scanner/threat_model.md) lists what is in scope.

## What to expect

- An acknowledgement within 7 days.
- An assessment within 30 days, with a fix and a regression test for confirmed issues.
- Credit in the published advisory, unless you prefer to stay anonymous.

This is a research prototype without persistence or network code. Hosts that embed the kernel remain responsible for authentication, storage and serialization.
