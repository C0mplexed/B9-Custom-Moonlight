# Project instructions

- Communicate in Swedish unless asked otherwise.
- Prefer focused experiments and usable builds; do not repeat already verified diagnostics.
- Every SSH diagnostic whose output the owner must return: provide both normal output and a single-line variant, e.g. (command) | tr '\n' '|'; echo. Android webOS Dev Manager can select only one line.
- Keep stock LG firmware and system libraries unchanged. Keep a separate app ID and preserve a rollback path. Never install to the TV automatically.
- Treat strings as evidence of available names, not proof of accepted parameters, units, or working features.
- Distinguish owner-reported observations from hypotheses and untested changes. Never mark CI or TV tests successful without evidence.
- Keep AC3 and video experiments isolated. Prefer small commits with test steps. Record actual upstream commits and submodule revisions.
- Maintain upstream licensing and notices. Do not commit credentials, private keys, paired-host data, proprietary LG libraries, or generated binaries.
- Hardware and prior tests: docs/development.md. Do not redo the offline AC3 test merely to confirm the already reported ARC/channel result.
