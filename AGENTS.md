# MarkItDown in Blood

A port of [microsoft/markitdown](https://github.com/microsoft/markitdown) 0.1.10 plus commit 3ad018d to [Blood](https://github.com/anomalyco/blood) 0.0.25. The goal is the Markdown the original gives, as fast as possible. A difference is fine when it makes the port faster or the output better, and README.md lists it. It also reads some formats that the original refuses.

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
- Tests assert output that the original produced. Get it by running the original, not by reasoning about it. For an added format, convert the file to one the original reads, for example with LibreOffice, and run the original on that.
- Threads must not change the result: take their answers in order, and stop at the same limit as one thread would. Ask `Tasks.width()` only when there is work for more than one thread, because its first answer costs as much as a small file.
- A parser of untrusted bytes also gets a `verify.property` test in `*_props_tests.blood`, with a right answer that does not come from the parser. Plant a bug in the parser to see the test fail.
- Give functions contracts (`requires`, `ensures`) wherever they say something: an index is in range, a cursor stays between its bounds, a node exists. They replace doc comments and let the compiler drop checks. A broken contract traps, so state only what the callers guarantee for every input. What comes from the input itself is checked in the code and fails with an error. Leave a contract out when it would repeat the type or the body, or scan data in a hot function. `blood profile markitdown.<name> --prove` counts the checks that are left.
- A format that the original refuses goes in `added` in `pkg/markitdown/converters.blood`. Those converters run when the name calls for none of the original's, and again after all of the original's have declined or failed. Recognize the format from its contents, and write the Markdown that the closest original converter would.

## Commands

- `blood pkg fetch` once in a new clone. `blood test pkg/<name>` while working; `blood check` and `blood lint` before committing. CI refuses lint warnings, not advice.
- `blood build markitdown.cli.main -o build/markitdown` builds the command. `./release.sh` builds both programs with a profile, in about a minute.
- `blood guide <topic>` explains the language.
