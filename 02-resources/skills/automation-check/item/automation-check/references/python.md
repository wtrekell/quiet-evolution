# Python

Applies when a hook or skill script is a `.py` file run with `python3`.

## Structure

- Start with `#!/usr/bin/env python3` and keep the executable bit set when the file runs directly.
- Run the script as `python3 -I <file>`; isolated mode drops the script directory and the user site-packages directory from `sys.path` and ignores `PYTHON*` environment variables, so a stray `json.py` or a user package cannot shadow the standard library.
- Use only the standard library unless the project has a dependency manager (`pyproject.toml`, `requirements.txt`, a lock file); then declare each dependency there.
- Put logic in functions, define `main() -> int`, and end with `if __name__ == "__main__": sys.exit(main())`.
- Add type hints to every function signature.
- Use `pathlib.Path` for paths, not string concatenation.
- Do not run code at import time; tests must be able to import the module.

## Input and output

- Read the event with `json.load(sys.stdin)`.
- Catch `json.JSONDecodeError` and treat malformed input as a non-blocking error.
- Read fields with `.get()` and check types; do not assume `tool_input` keys exist.
- Write only the JSON the event expects to stdout, using `json.dump` or `print(json.dumps(obj))`.
- Write diagnostics and block reasons to `sys.stderr`; never `print` debug text to stdout.

## Errors and exit codes

- Exit 0 for success, 2 to block with the reason on stderr, any other nonzero for a non-blocking error.
- Pass an integer to `sys.exit`; a string is printed to stderr and exits 1, which is not a block.
- Catch expected errors and map each to a deliberate code; an uncaught exception exits 1, a non-blocking error.
- Do not use a bare `except:` or `except Exception: pass`; log to stderr and return the intended code.

## Safety

- Call `subprocess.run` with a list of arguments, `check=True` or an explicit `returncode` test, `capture_output=True` when you need the output, and a `timeout`.
- Do not use `shell=True` with any value derived from the event, a filename or the environment.
- When a shell string is unavoidable, build it with `shlex.quote` on every interpolated value; use `shlex.split` to turn a command string into a list.
- Resolve paths from the event with `Path.resolve()` and confirm they stay inside the intended root.
- Write files atomically (temp file in the same directory, then `os.replace`) so parallel runs never see a partial file.
- Make repeated runs on the same event produce the same result and side effects.

## Portability

- Use only APIs available in the oldest Python the project supports; name that version in `pyproject.toml` or the README when it exists.
- Avoid platform-specific modules unless guarded.

## Testing

- Put tests next to the script as `test_<name>.py` using `unittest`; discovery finds `test*.py` by default.
- Run the script as a subprocess in tests with sample stdin and assert on exit code, stdout and stderr separately.
- Cover malformed JSON, a missing field, the block path (exit 2 with stderr) and the success path.

## Checks to run

- `python3 -I -m py_compile <file>` for syntax.
- `python3 -I -m unittest discover -s <dir> -p "test_*.py"` for tests.
- `echo '<sample event JSON>' | python3 -I <file>; echo "exit=$?"` for each branch.
- `ruff check <file>` and `ruff format --check <file>` when the project configures ruff.
- `mypy <file>` when the project configures mypy.

## Sources

- <https://github.com/python/cpython/blob/v3.13.9/Doc/library/subprocess.rst>
- <https://github.com/python/cpython/blob/v3.13.9/Doc/library/shlex.rst>
- <https://github.com/python/cpython/blob/v3.13.9/Doc/library/json.rst>
- <https://github.com/python/cpython/blob/v3.13.9/Doc/library/unittest.rst>
- <https://github.com/python/cpython/blob/v3.13.9/Doc/library/__main__.rst>
- <https://docs.python.org/3/whatsnew/3.4.html> (the `-I` option)
