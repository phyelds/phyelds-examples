# CLAUDE.md

Runnable examples of [phyelds](https://github.com/phyelds/phyelds), a lightweight Python
library for aggregate computing. Each example is one script in `src/`, its tests in
`tests/` (`src/counter.py` → `tests/test_counter.py`). The examples depend on the
releases of phyelds on PyPI (`phyelds`, `phyelds-simulator`, `phyelds-vmas`,
`phyelds-gpu`), never on a local checkout. The notebook in `binder/` runs in Binder and
Colab, with the dependencies of `binder/requirements.txt`. The style rules are those of
the phyelds repository: keep the two files aligned.

## Commands

```bash
poetry install                                            # set up the environment (Python 3.12–3.13)
PYTHONPATH=src poetry run python -m unittest discover -s tests -v   # all the tests, as in CI
PYTHONPATH=src poetry run python -m unittest tests.test_counter     # a single test module
poetry run python src/counter.py                          # run an example
poetry run python src/readme_gifs.py                      # regenerate the gifs of the README
```

A change is done only when the tests pass: CI runs exactly the command above. When a
change adds or changes an example, also update the tables and the commands of the
README.

## Workflow: pull requests

Work on a branch, never on `main`, and open a pull request for every change
(`gh pr create`). Dependabot opens the dependency updates as pull requests, which merge
themselves once CI passes.

## Workflow: test-driven development

Every feature and every bug fix follows red → green → refactor. Do not write
production code that no failing test asks for.

1. **Understand.** First check the open issues (`gh issue list`) for one the
   request addresses, and say which; its text may add requirements. Restate the
   requested behaviour as a short list of observable cases (normal case, edge
   cases, error cases). If a requirement is ambiguous, ask before writing code.
2. **Red.** Write *one* test for the next case and run it. It must fail, and fail
   for the expected reason (an assertion or a missing name, not a typo or an
   import error elsewhere). Do not write the implementation in the same step.
3. **Green.** Write the minimum code that makes that test pass. Run the whole
   suite, not only the new test.
4. **Refactor.** With the suite green, remove duplication and improve names and
   structure, in both production and test code. Run the suite after each change.
5. **Commit** (see below), then repeat from step 2 for the next case.

Rules:

- Never change or delete an existing test just to make it pass. If a test is
  wrong, say so, explain why, and fix it in its own commit.
- Never skip or weaken an assertion to get to green.
- For a bug, first write a test that reproduces it; the fix comes after.
- Test behaviour through the public API of the example, not implementation details.
- Name tests after the behaviour: `test_<unit>_<does_what>_<when>`, and lay them
  out as Arrange / Act / Assert.
- Keep tests fast and deterministic: fix random seeds, keep simulations small, and do
  not render.

## Commits

Commit small and often: one logical change per commit, each one leaving the
suite green.

- Use [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/):
  `<type>(<optional scope>): <description>`, with the types `feat`, `fix`, `test`,
  `refactor`, `docs`, `style`, `perf`, `build`, `ci`, `chore`.
- Subject: imperative mood, lowercase, no trailing period, ≤ 72 characters.
- No body: the subject alone, without an extended description. Only footers
  (`Closes #<n>`, `Refs #<n>`, `BREAKING CHANGE:`) may follow it, after a
  blank line.
- When the work resolves an open issue, close it: add a `Closes #<n>` footer
  to the commit that completes it, and `Refs #<n>` to the earlier ones.
- Stage files explicitly (`git add <path>`), never `git add -A` / `git add .`.
- Never use `--no-verify`; if a pre-commit hook fails, fix the cause.
- Never amend or rewrite commits that are already pushed.
- **No AI attribution.** Do not add `Co-Authored-By: Claude …`, "Generated
  with Claude Code", emoji or any other reference to AI tools in commit
  messages, PR titles or PR descriptions. Commits are authored by the git user
  only.

## Python style

Follow [PEP 8](https://peps.python.org/pep-0008/),
[PEP 257](https://peps.python.org/pep-0257/) and the
[Google Python Style Guide](https://google.github.io/styleguide/pyguide.html), with a
maximum line length of 120. Match the surrounding code first.

### Design and modularity

- One example, one script: an example shows one idea, and reads top to bottom.
  Shared rendering helpers live in `CustomRenderMonitor.py`, `CustomDrawings.py` and
  `VMASRenderMonitor.py`; reuse them instead of writing new ones.
- Use phyelds through its public API, as a user would; if an example needs something
  phyelds lacks, open an issue on phyelds instead of working around it here.
- Small, focused functions; a function longer than ~40 lines or with deep
  nesting is a signal to split it. Prefer early returns over nested `if`s.
- Prefer plain functions over class hierarchies; use `dataclass` for data carriers.
- Keep side effects (rendering, saving files) in `main()`, and the program and the
  set-up in functions the tests can call.
- No mutable module-level state; constants only.
- Do not add a dependency without asking.

### Code

- Type-annotate every public function, method and attribute. Use modern
  syntax: `list[int]`, `X | None`, `collections.abc` abstract types for
  parameters (`Sequence`, `Mapping`, `Callable`).
- Naming: `lower_with_under` for modules, functions and variables, `CapWords`
  for classes, `CAPS_WITH_UNDER` for constants, a leading `_` for internals.
  Descriptive names, no type in the name, no single letters outside short
  loops or maths. Do not shadow builtins (`max`, `min`, `id`, `list`, …).
  New example scripts are named `lower_with_under.py`.
- Imports: absolute (`from phyelds.calculus import aggregate`), grouped as
  standard library / third party / local, no wildcard imports.
- Never use mutable default arguments; default to `None` and build the value
  inside.
- Exceptions: raise specific built-in ones (`ValueError`, `TypeError`) or a
  custom one ending in `Error`; no bare `except:`, no broad `except Exception`
  unless re-raising; keep `try` blocks small.
- Comprehensions only when they stay simple; otherwise use a loop.
- Use f-strings, `pathlib` and context managers (`with`) for resources.
- Executable scripts put their logic in `main()` behind
  `if __name__ == "__main__":`.

### Docstrings and comments

- Every module, class and public function has a docstring in Google style: a
  one-line summary ending with a period, then `Args:`, `Returns:` (or
  `Yields:`) and `Raises:` when relevant. The module docstring of an example says
  what it shows and how to run it.
- Comments explain *why*, not *what*. Do not leave commented-out code, TODOs
  without context, or comments describing the change you just made.
