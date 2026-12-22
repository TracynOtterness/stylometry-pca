# Review guide

A failure here means something a reader would act on is wrong: a wrong number in the viewer, a broken test, a feature that doesn't do what the acceptance test says, or a label leaking into the fit (README: method principles).

- Give a file and line for every finding.
- Skip what CI already checks: lint, types, build and the acceptance tests all run in `scripts/check.sh`.
- Cap style nits at five, and say which ones are optional.
