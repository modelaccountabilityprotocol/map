# Contributing to MAP

Thanks for helping. MAP is a draft protocol with one maintainer today, so changes go through review, and changes to the specification go through a proposal first.

## What goes where

| You want to… | Do this |
|---|---|
| Fix a typo, a broken link or an unclear sentence in the docs | Open a pull request. The "Edit page" link on a docs page takes you to the file. |
| Report a bug in the validator, a schema or a fixture | Open an issue with the bug form. A pull request with a failing test is welcome. |
| Ask a question or say what breaks for your implementation | Open an issue. |
| Change the specification (a field, a rule, a check, the meaning of anything normative) | Open an issue first. If the change is accepted for work, it becomes a proposal (MP-NNNN) from the [template](https://modelaccountabilityprotocol.io/proposals/template/). |
| Report a security problem | Do not open an issue. See [SECURITY.md](SECURITY.md). |

Pull requests that change `SPEC*.md`, `schemas/` or `proposals/` without an agreed issue or proposal will be closed, with a pointer to this page. That is not a judgment on the idea: it keeps the spec's history readable.

## Pull requests

- Keep each pull request to one change.
- Run the tests at the repo root: `pip install -e '.[dev]' && pytest`. For the docs site: `cd docs && npm ci && npm run build`.
- A spec change updates the text, the schemas and the fixtures together.
- CI must pass (the `ci-ok` check): the tests on Python 3.10, 3.12 and 3.13, the fixtures rebuilt with nothing changed or new, every valid fixture validated, and the docs site built.
- Every pull request needs a maintainer's review before it merges (see [CODEOWNERS](.github/CODEOWNERS)).

## License of contributions

By contributing you agree that your contribution is licensed under the terms in [LICENSE](LICENSE): Apache-2.0 for the specification, schemas and code, and CC-BY-4.0 for the documentation in `docs/src/content/`.
