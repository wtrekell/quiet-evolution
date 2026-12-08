# Shell

Applies when a hook or skill script is a Bash script (`.sh`, or a file with a bash shebang).

## Structure

- Start with `#!/usr/bin/env bash`, and keep the executable bit set.
- Put `set -euo pipefail` on the second line, then `IFS=$'\n\t'` only when the script needs it.
- Know the limits of `set -e`: it does not fire inside `if` tests, `while` conditions, `&&`/`||` lists (except the last command) or `!` pipelines, and it is ignored inside functions called from those contexts. Test exit codes explicitly where it matters.
- Know that `pipefail` makes a pipeline fail when any stage fails. Do not use it when a stage legitimately exits nonzero, such as `grep -q` or `head` closing a pipe early (SIGPIPE on the upstream command); isolate that pipeline with `|| true` or a documented `set +o pipefail`.
- Put logic in functions, declare function variables with `local`, and call `main "$@"` at the end.
- Use `[[ ]]` for tests; it does no word splitting or globbing inside the brackets.
- Use `$(...)`, not backticks.

## Input and output

- Read the event once: `input=$(cat)`; then extract fields with `jq`, never with `grep`, `sed` or `cut` on JSON.
- Use `jq -r '.field // empty'` for optional fields, and `jq -e` when a missing value must fail (it exits 1 for `false`/`null` and 4 for no output).
- Pass values into `jq` with `--arg` or `--argjson`; never splice shell variables into the filter text.
- Build JSON output with `jq -n --arg k "$v" '{...}'`, not with `echo` and string concatenation.
- Write only the expected JSON to stdout; write diagnostics and block reasons to stderr (`>&2`).

## Errors and exit codes

- Exit 0 for success, 2 to block with the reason on stderr, any other nonzero for a non-blocking error.
- Pass `exit` an integer from 0 to 255; text goes to stderr before the exit.
- Check that required tools exist (`command -v jq >/dev/null`) and exit with a non-blocking error and a stderr message when one is missing.

## Safety

- Quote every variable expansion: `"$var"`, `"${arr[@]}"`, `"$@"`. An unquoted expansion splits on whitespace and expands globs.
- Put `--` before arguments that come from the event (`rm -- "$f"`) so a leading dash is not read as an option.
- Never pass event data to `eval`, `bash -c`, `sh -c` or `xargs sh -c`; call the program with arguments.
- Create temporary files with `mktemp` and remove them with `trap 'rm -rf -- "$tmp"' EXIT`.
- Write files atomically (temp file in the same directory, then `mv`) so parallel runs never see a partial file.
- Make repeated runs on the same event produce the same result and side effects.

## Portability

- Assume macOS ships Bash 3.2 and BSD tools unless the project says otherwise; avoid `mapfile`, `${var,,}`, associative arrays and `|&` in scripts that must run there.
- Avoid `sed -i` without a suffix argument (`sed -i ''` is BSD, `sed -i` is GNU); write to a temp file and `mv` instead.
- Avoid `readlink -f`, `date -d`, `stat -c`, `grep -P` and `xargs -r`; they are GNU-only. Use `cd "$(dirname "$0")" && pwd -P` for a script directory.
- Do not depend on a login-shell PATH; call tools by name only when the settings guarantee them, or check with `command -v`.

## Testing

- Put tests in `tests/<name>-test.sh` beside the script, run them with `bash`, and exit nonzero on the first failure.
- Feed sample JSON on stdin, capture stdout, stderr and the exit code separately, and compare each.
- Cover malformed input, a missing field, the block path (exit 2 with stderr) and the success path.

## Checks to run

- `bash -n <file>` for syntax.
- `shellcheck <file>` when `shellcheck` is installed; fix findings rather than disabling them, and give any `# shellcheck disable=` a reason.
- `shfmt -d <file>` when the project has it.
- `bash tests/<name>-test.sh` for the tests.
- `echo '<sample event JSON>' | bash <file>; echo "exit=$?"` for each branch.

## Sources

- <https://www.gnu.org/software/bash/manual/html_node/The-Set-Builtin.html>
- <https://www.gnu.org/software/bash/manual/html_node/Pipelines.html>
- <https://www.gnu.org/software/bash/manual/html_node/Conditional-Constructs.html>
- <https://www.gnu.org/software/bash/manual/html_node/Bourne-Shell-Builtins.html>
- <https://www.gnu.org/software/bash/manual/html_node/Word-Splitting.html>
- <https://www.gnu.org/software/bash/manual/html_node/Special-Parameters.html>
- <https://www.gnu.org/software/bash/manual/html_node/Shell-Functions.html>
- <https://github.com/koalaman/shellcheck/wiki/SC2242>
- <https://github.com/koalaman/shellcheck/wiki/SC2086>
- <https://github.com/jqlang/jq/blob/master/docs/content/manual/manual.yml>
