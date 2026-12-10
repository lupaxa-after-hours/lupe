<div class="lupaxa-page-card" markdown>

# Built-in Functions

The built-in functions live in one table, separate from user functions.
They are not reserved words, so the lexer treats `len` as an ordinary name.
The interpreter still refuses to `let` or `const` that name, and it refuses
to call it as a value. A program calls `len(items)`. It cannot store `len`
in a variable.

Keeping them out of the keyword list means the grammar does not grow every
time a helper is added. Protecting the names means a script cannot replace
`int` or `print`'s neighbouring helpers and then behave differently.

## Checks

Every built-in checks how many arguments it received and what types they
are. The wrong count is an argument error. The wrong type is a type error.
A value of the right type that still cannot be used, such as `sqrt` of a
negative number or `int` of the text `"no"`, is a value error.

`input` writes its prompt with no extra newline and returns one line from
standard input without the terminating newline. `args` returns a fresh list
of the script arguments, so a script can `append` to the result without
changing the next call. `exit` raises the host `SystemExit` with the given
integer. The command-line entry point turns that into the process status.

`open`, `read`, `read_line`, `write`, and `close` are builtins for the same
reason. A file is a value, not a statement, so the grammar stays fixed and
`print` keeps writing to standard output. The runtime remembers each open
file and closes any that remain when a script or REPL session ends. An
explicit `close` still reports an IO error.

The full list of names and their results is in the
[Reference](../reference.md).

</div>

<nav class="lupaxa-tutorial-pager" aria-label="Internals" markdown>

[:material-chevron-left: Prev](collections.md){ .lupaxa-tutorial-pager__label .lupaxa-tutorial-pager__prev }

[Collections](collections.md){ .lupaxa-tutorial-pager__title .lupaxa-tutorial-pager__prev }

[Next :material-chevron-right:](modules.md){ .lupaxa-tutorial-pager__label .lupaxa-tutorial-pager__next }

[Modules and the REPL](modules.md){ .lupaxa-tutorial-pager__title .lupaxa-tutorial-pager__next }

</nav>
