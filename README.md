# C-minus Compiler

A one-pass compiler for **C-minus**, a small subset of C, written in plain Python for the
Compiler Design course at Sharif University of Technology. It translates a C-minus program
into three-address code (quadruples) that runs on the course's three-address-code
interpreter.

The language has `int`/`void`, global and local variables, one-dimensional arrays,
functions with scalar and array parameters, `if`/`else`, `while`, `break`, `return`,
`goto` with labels, and `switch`/`case`/`default`. There is also a built-in
`void output(int)`.

## Pipeline

All stages run in a single pass, driven by the parser.

1. **Scanner** (`cminus/scanner.py`): a hand-written scanner that works on character
   classes. It produces `KEYWORD`, `ID`, `NUM` and `SYMBOL` tokens and skips whitespace
   and `/* ... */` comments. Malformed lexemes (invalid characters, numbers such as
   `0123` or `12ab`, unclosed or unmatched comments) are recorded and skipped.
2. **Parser** (`cminus/grammar.py`, `cminus/parser.py`): a predictive recursive-descent
   parser for an LL(1) grammar (57 non-terminals, 103 productions). FIRST and FOLLOW sets
   and the LL(1) table, including `synch` entries, are computed from the grammar when the
   program starts. Errors are handled with panic-mode recovery:
   - a missing terminal is reported (`missing X`) and treated as inserted;
   - a `synch` entry pops the non-terminal (`missing NonTerminal`);
   - a token with no table entry is skipped (`illegal X`).

   `case`/`default` are rejected outside a `switch`. The parser also builds a parse tree.
3. **Semantic analysis and code generation** (`cminus/codegen.py`, `cminus/semantic.py`,
   `cminus/symbol_table.py`): the grammar contains 39 action symbols. The parser passes
   each one to `CodeGen.code_gen`, which runs the matching semantic routine on a semantic
   stack, following the syntax-directed translation scheme from the course. Each routine
   checks the code and emits instructions in the same step.
   - Semantic checks: undeclared identifiers, `void` variables or arrays, the wrong
     number of arguments, argument type mismatches (`int`, `array`, `void`), operand
     type mismatches in arithmetic, comparison, assignment and indexing, and `break`
     outside a `while` or `switch`. At most one error is reported per line.
   - Code generation: quadruples `ADD, SUB, MULT, DIV, EQ, LT, ASSIGN, JPF, JP, PRINT`,
     using direct (`100`), indirect (`@100`) and immediate (`#100`) addressing. Jumps
     are backpatched. A `switch` is compiled into case bodies that fall through, with
     the dispatch tests emitted after them. A `goto` can jump forward or backward within
     its function.
   - Recursion: every variable has a static address. To make recursion work, each
     function's prologue copies its whole frame onto a runtime stack, and the epilogue
     copies it back. Arguments, the return address and the return value go through
     fixed memory cells.

## Output files

`python3 compiler.py` reads `input.txt` from the current directory and writes:

| File | Contents |
| --- | --- |
| `parse_tree.txt` | The parse tree, drawn with box-drawing characters |
| `syntax_errors.txt` | `#line : syntax error, ...` lines, or `There is no syntax error.` |
| `semantic_errors.txt` | `#line : Semantic Error! ...` lines, or `The input program is semantically correct.` |
| `output.txt` | Numbered quadruples, or `The output code has not been generated.` if the program has syntax or semantic errors |

## Requirements

There are no third-party dependencies; only the standard library is used.

## Usage

```sh
cp tests/testcases/R1/input.txt input.txt   # any C-minus source, saved as input.txt
python3 compiler.py                         # or: python3 -m cminus
cat output.txt
```

## Tests

`tests/testcases/` holds three groups of tests:

- `T*`: code generation. The generated code is executed and its `PRINT` output is
  compared with `expected.txt`.
- `S*`: semantic errors. `semantic_errors.txt` must match exactly.
- `R*`: recursive programs, checked the same way as `T*`.

`tests/judge.py` compiles each test in a temporary directory and checks the result. It
includes a small interpreter for the three-address code.

```sh
python3 tests/run_tests.py            # all three groups
python3 tests/judge.py compiler.py --mode S --tests tests/testcases   # one group
```

## Project layout

```
compiler.py            entry point (python3 compiler.py)
cminus/
  tokens.py            keywords, symbol set, character classes
  scanner.py           lexical analyser
  grammar.py           LL(1) grammar with action symbols, FIRST/FOLLOW, parse table
  parser.py            predictive recursive-descent parser with panic-mode recovery
  parse_tree.py        parse tree nodes and rendering
  codegen.py           semantic routines and three-address code generation
  semantic.py          semantic stack item and error helpers
  symbol_table.py      scoped symbol lookup
  driver.py            reads input.txt, writes the output files
tests/
  judge.py             test runner with a three-address-code interpreter
  run_tests.py         runs every test group
  testcases/           T*, S*, R* test cases
```
