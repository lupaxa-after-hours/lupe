<p align="center">
  <a href="https://github.com/lupaxa-after-hours">
    <img src="https://raw.githubusercontent.com/the-lupaxa-project/brand-assets/master/logos/organisations/after-hours/readme-logo.png" alt="After Hours" />
  </a>
</p>

<h1 align="center">Lupe</h1>

Lupe is a small interpreted scripting language for learning how a language
is designed and run. Scripts use the `.lupe` extension. The reference
interpreter is this Python package: a handwritten lexer, a recursive-descent
parser, and a tree-walking interpreter.

A script is ordinary text. Blank lines and indentation are insignificant,
and a block ends with `end`.

## Install

```bash
pip install lupaxa-lupe
```

Requires Python 3.11 or newer. The standard library is enough.

From a checkout of this repository:

```bash
pip install -e ".[dev]"
```

## Run

`lupe`, `lupaxa-lupe`, and `python -m lupaxa.lupe` are the same program.

```bash
lupe run hello.lupe
lupe check hello.lupe
lupe tokens hello.lupe
lupe ast hello.lupe
lupe repl
lupe --version
```

`run` executes a file. `check` parses it and stops. `tokens` and `ast`
print the two stages before execution. `repl` keeps names between lines
and prints the value of a line that is only an expression.

### Shebang

A file may start with `#!/usr/bin/env lupe`. Once `lupe` is on `PATH`, the
shell runs that file the same way it runs a shell script. The kernel invokes
`lupe` with the script path and any arguments that follow it.
`examples/hello.lupe` is this program:

```lupe
#!/usr/bin/env lupe

let name = input("Enter your name: ")
print "Hello, " + name
```

```bash
chmod +x hello.lupe
./hello.lupe
```

`lupe hello.lupe` is the same direct form. Arguments after the file name
are the script's arguments.

### Script Arguments

`args()` returns those arguments. `lupe run` takes them after `--`.

```bash
./hello.lupe first second
lupe hello.lupe first second
lupe run hello.lupe -- first second
```

## Documentation

`mkdocs/` holds Getting Started, Usage, the Reference, Examples, and
Internals. The published site is <https://lupe.thelupaxaproject.org/>.

<a href="https://github.com/the-lupaxa-project">
    <img src="https://raw.githubusercontent.com/the-lupaxa-project/brand-assets/master/logos/components/footer-for-child-orgs.svg" alt="The Lupaxa Project Footer" width="100%" />
</a>
