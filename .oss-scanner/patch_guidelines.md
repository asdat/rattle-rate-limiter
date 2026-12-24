# Patch guidelines

- Keep fixes narrow. Change only what the finding needs and keep the public `step` signature and the README protocol unless the finding is in the protocol itself.
- Every fix comes with a regression test that fails before the patch.
- If you change `limiter/src/lib.rt`, keep the restricted subset that `proof/source.py` and `proof/mir.py` accept: one `step` function, `if` blocks with early returns and a final `reject`.
- If the fix adds a property, add it to `proof/verify.py`, add a mutation in `tests/mutations.py` that the new property catches, and regenerate `VERIFICATION.txt` from `./check.sh`.
- Add replay lines to `tests/*.txt` and `tests/*.expected` when the example host's behaviour changes.
- Contract changes in `.rt` files must also pass the native AnTT proof: `./native.sh` with a bootstrapped toolchain, the `native` target of `.oss-scanner/Dockerfile`, or the Native Rattle workflow.

## Commands

- Tests (offline, in the image): `./check.sh > /tmp/results.txt && diff -u VERIFICATION.txt /tmp/results.txt`
- Formatting: CI enforces no formatter. Match the surrounding style and do not reformat unrelated code (the existing files are not rustfmt-clean).
- Native proof: `./native.sh` with `RATTLE_HOME` pointing at a bootstrapped Rattle checkout (Linux x86-64 with AVX2, Bazel 9.3.1).
