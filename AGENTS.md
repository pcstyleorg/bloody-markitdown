# MarkItDown in Blood

A port of [microsoft/markitdown](https://github.com/microsoft/markitdown) 0.1.10 (commit 3ad018d) to [Blood](https://github.com/anomalyco/blood) 0.0.19. The goal is the same Markdown, byte for byte, as the original gives for the same input.

## Layout

- `pkg/core`: `StreamInfo`, `Options`, `Converted`, `Error`, `Budget`, the `Llm` service, and Python's string rules.
- `pkg/<name>`: one package per format or shared layer, in namespace `markitdown.<name>`. A converter is a pair of functions, `accepts` and `convert`. Only `pkg/markitdown` knows every converter; it guesses the input's type and tries them in the original's order.
- `apps/cli` and `apps/mcp`: the two programs.
- `testdata/files`: the original's fixtures. `testdata/expected`: what the original prints for each, written by `testdata/generate.py`.

## Rules

- The original's behavior is the specification, including the behavior of the Python libraries it calls. Read the Python source, not its documentation. When the port has to differ, say so in the doc comment of the function that differs.
- Converters that only need bytes are pure: `caps: []` in their manifest. Ask for services with `needs` only where the original does I/O.
- An ordinary Python exception becomes `fail markitdown.core.failed("<Python exception name>", "<its message>")`. A resource limit becomes `fail budget.exceeded(...)`, which stops the whole conversion.
- Input is untrusted. No input may trap the program: check bounds, sizes and arithmetic before using them, and bound recursion.
- Tests assert output that the original produced. Get it by running the original, not by reasoning about it.
- A parser of untrusted bytes also gets a `verify.property` test in `*_props_tests.blood`, with a right answer that does not come from the parser. Plant a bug in the parser to see the test fail. Do not use `requires` or `ensures` on what input can reach: a broken one traps.

## Commands

- `blood pkg fetch` once in a new clone. `blood test pkg/<name>` while working; `blood check` and `blood lint` before committing. CI refuses lint warnings, not advice.
- `blood build markitdown.cli.main -o build/markitdown` builds the command. `./release.sh` builds both programs with a profile, in about a minute.
- `blood guide <topic>` explains the language.
