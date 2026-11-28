<div class="lupaxa-page-card" markdown>

# Internals

These pages follow the reference interpreter from a source file to a running
program. Each page explains one piece: what it is responsible for, and why
the implementation keeps it separate. The language rules live in
[Usage](../usage.md) and the [Reference](../reference.md).

The pipeline is fixed. Source text is loaded, split into tokens, parsed into
a tree, and then walked. Nothing in that pipeline passes Lupe source to
Python's `eval` or `exec`.

## Sections

- [Lexer](lexer.md) turns characters into tokens and drops comments.
- [Parser](parser.md) turns tokens into a syntax tree.
- [Interpreter](interpreter.md) walks that tree, stores values, and prints.
- [Control Flow](control-flow.md) runs conditions and loops.
- [Functions and Scope](functions.md) gives each call its own locals.
- [Collections](collections.md) stores lists and dictionaries by reference.
- [Built-in Functions](builtins.md) supplies the fixed function set.
- [Modules and the REPL](modules.md) loads other files and keeps a session.

`lupe tokens` and `lupe ast` show the first two stages without running the
script. `lupe check` stops after the parser.

</div>

<nav class="lupaxa-tutorial-pager" aria-label="Internals" markdown>

[Next :material-chevron-right:](lexer.md){ .lupaxa-tutorial-pager__label .lupaxa-tutorial-pager__next }

[Lexer](lexer.md){ .lupaxa-tutorial-pager__title .lupaxa-tutorial-pager__next }

</nav>
