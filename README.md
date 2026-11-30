# UEdge

UEdge is a small programming-language project for the CIIC-4030 course. The
project is following the **Memory-Aware (Memory) track**: functions can be
annotated with memory budgets, with the goal of checking whether their memory
usage stays within those budgets.

## Current implementation

The current implementation in `src/main.py` is a lexer, parser, and interpreter
built with [PLY](https://www.dabeaz.com/ply/). It recognizes:

- Variable declarations and assignments (`let` and `=`)
- Function declarations, parameters, calls, and return statements
- `if`/`else`, `while`, and `for` statements
- Integer, floating-point, string, and Boolean literals
- Arithmetic and comparison operators
- `print(...)` expressions and `//` comments
- Memory annotations on functions, such as `@memory(40kb)`
- `array(int, length)` and `array(float, length)` allocations
- Per-call memory budgets for annotated functions

## Requirements

- Python
- PLY

Install PLY if it is not already available:

```powershell
python -m pip install ply
```

## Run a program

From the project root, pass a `.uedge` file to the interpreter:

```powershell
python src\main.py tests\Parsing\working_examples\core\01_hello.uedge
```

For a valid file, the interpreter executes it and prints its output. For example:

```text
Hello, UPRM-Edge!
```

Run the memory-aware examples with:

```powershell
python src\main.py tests\interpreter\memory\01_buffer_report.uedge
python src\main.py tests\Parsing\working_examples\memory_track\01_within_budget.uedge
python src\main.py tests\Parsing\working_examples\memory_track\02_over_budget.uedge
```

The first two programs execute within budget. The last reports a memory-budget
error.

## Project layout

```text
.
├── grammars/
│   ├── uedge grammar draft.txt
│   └── uedge grammar enhanced.txt
├── src/
│   └── main.py
└── tests/
    ├───interpreter/
    └───Parsing/
        ├───Core/
        └───working_examples/
            ├───core/
            └───memory_track/
```

- `grammars/` contains the language grammar drafts.
- `src/main.py` contains the lexer, parser, and command-line entry point.
- `tests/interpreter/` contains interpreter examples, including memory tests.
- `tests/Parsing/working_examples/` contains valid language examples.

## Memory annotation syntax

Place `@memory` immediately before a function definition. The annotation takes
an integer amount followed by a unit:

```uedge
@memory(40kb)
func readSensorBuffer() {
    let buffer = array(int, 1000);
    print("done");
}
```

The interpreter recognizes `kb`, `Mb`, `Gb`, `Tb`, `Pb`, `Eb`, `Zb`, and `Yb`.
Each `int` or `float` array element is accounted as 4 bytes. Allocations are
charged to the currently executing function call, and its budget is released
when that call returns. Only array allocations count toward the budget.


## Interpreter

### Important Design Desicions

- The language will use Lexical Scoping `Local Scope -> Enclosing blocks -> Global Scope`  