# Contributing to the Temporal SDK for Blood

Thanks for helping. This project is pre-alpha: expect breakage, and keep
changes small enough to review.

## Before you start

1. Read [README.md](README.md), [AGENTS.md](AGENTS.md), and
   [docs/CLONE-MAP.md](docs/CLONE-MAP.md).
2. Search existing issues and pull requests.
3. For a substantial change, open an issue and agree on scope before writing
   a large patch.

`AGENTS.md` is the working contract for humans and coding agents. If this
file and `AGENTS.md` disagree on porting rules, follow `AGENTS.md`.

## Development

Install Blood 0.0.28 as described in the README, then:

```sh
blood test
blood check
blood lint
tools/build-examples.sh
```

All four must pass before review. `blood check`, `blood test` and `blood lint` all
pass on a tree whose `blood build` is broken — Blood excludes a `*_tests.blood`
file from a build but includes it in `check` — so the build gate is not redundant.
Add or update tests for changed behavior.
Ported slices should mirror the corresponding temporalio/sdk-rust tests where
those tests still describe the intended behavior.

Live tests need a local Temporal server:

```sh
temporal server start-dev
TEMPORAL_LIVE=1 blood test -k live
```

Search Blood's registry before adding a helper:

```sh
blood pkg search <keyword>
blood map --sig 'std.*<keyword>*'
```

## Pull requests

- Work from a branch and keep the change focused.
- Explain the user-visible change, why it is needed, and any compatibility
  impact.
- Link the issue when there is one.
- Log intentional divergences from sdk-rust in `docs/CLONE-MAP.md`.
- Wait for checks and review before merging.

Never put credentials, private hostnames, personal data, conversation text,
or captured memory in issues, pull requests, tests, or logs. Use synthetic
examples.

## Security

Report vulnerabilities privately as described in [SECURITY.md](SECURITY.md).

## License

By contributing, you agree that your contributions are licensed under the
[MIT License](LICENSE.txt).
