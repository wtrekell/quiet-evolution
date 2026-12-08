# Node.js

Applies when a hook or skill script is a JavaScript file run by `node` (`.js`, `.mjs`, `.cjs`).

## Structure

- Use ESM (`import`) for new scripts unless the project is already CommonJS.
- Name the file `.mjs` or `.cjs` when the nearest `package.json` has no `"type"` field or the wrong one; the extension wins over `"type"`.
- Treat a `.js` file as CommonJS when the nearest `package.json` lacks `"type"` or sets `"commonjs"`; treat it as ESM only when `"type": "module"`.
- Write relative ESM imports with the full file extension (`./lib.js`); ESM does no extension search and does not resolve directory indexes.
- Use `import.meta.dirname` and `import.meta.filename` in ESM; `__dirname` and `__filename` do not exist there.
- Import JSON in ESM with `with { type: 'json' }`.
- Keep a `main()` function, call it once at the end, and export pure helpers so tests can import them without running the script.
- Declare the minimum Node version in `engines` when the project has a `package.json`, and use only APIs available in that version.
- Prefer `node:` built-ins over dependencies; a hook script must not need `npm install` to run.

## Input and output

- Read all of stdin before parsing: `for await (const chunk of process.stdin) chunks.push(chunk)`, then `Buffer.concat(chunks).toString('utf8')`.
- Wrap `JSON.parse` in try/catch and treat malformed input as a non-blocking error.
- Check every field you read from the event for presence and type; do not assume `tool_input` keys exist.
- Write only the JSON the event expects to stdout, with one `process.stdout.write(JSON.stringify(obj))`.
- Write diagnostics and block reasons to stderr; never use `console.log` for anything that is not the final JSON.

## Errors and exit codes

- Set `process.exitCode = n` and return normally; call `process.exit(n)` only after output has been written, because it can cut off pending stdout and stderr writes.
- Exit 0 for success, 2 for a block with the reason on stderr, any other nonzero for a non-blocking error.
- Catch at the top level (`main().catch(...)`) and map the failure to a deliberate exit code; an uncaught exception exits nonzero, which is a non-blocking error and not a block.
- Do not rely on the default unhandled-rejection behavior (`throw`, which raises an uncaught exception); await every promise and handle its rejection.
- Do not leave timers, sockets or open handles that keep the process alive after the work ends.

## Safety

- Run commands with `execFile` or `spawn` and an argument array; never build a command string from event data.
- Never pass `shell: true` together with an `args` array; the arguments are joined, not escaped, and Node deprecates it (DEP0190).
- Avoid `exec`, `eval`, `new Function` and `vm` on event data.
- Resolve paths from event data with `path.resolve` and check they stay inside the intended root before reading or writing.
- Write files atomically (write a temp file in the same directory, then `rename`) so parallel runs never see a partial file.
- Make repeated runs on the same event produce the same result and the same side effects.

## Portability

- Start with `#!/usr/bin/env node` when the file is executed directly, and keep the executable bit set.
- Do not assume `node` is on a minimal PATH; use the command string the settings give, or an absolute path.
- Use `os.tmpdir()` and `path.join`, not hard-coded `/tmp` or `/`.

## Testing

- Put tests next to the script as `<name>.test.mjs` (or `.test.js`) using `node:test` and `node:assert/strict`.
- Run the script as a child process in tests with sample stdin and assert on exit code, stdout and stderr separately.
- Cover malformed JSON, a missing field, the block path (exit 2 with stderr) and the success path.

## Checks to run

- `node --check <file>` for syntax (JavaScript files only; it does not accept TypeScript syntax).
- `node --test` from the directory that holds the tests.
- `echo '<sample event JSON>' | node <file>; echo "exit=$?"` for each branch.
- `npx eslint <file>` when the project has an ESLint config.
- `npx prettier --check <file>` only when the project has a Prettier config or script.

## Sources

- <https://nodejs.org/docs/latest-v24.x/api/packages.html>
- <https://nodejs.org/docs/latest-v24.x/api/esm.html>
- <https://nodejs.org/docs/latest-v24.x/api/process.html>
- <https://nodejs.org/docs/latest-v24.x/api/cli.html>
- <https://nodejs.org/docs/latest-v24.x/api/test.html>
- <https://nodejs.org/docs/latest-v24.x/api/child_process.html>
- <https://nodejs.org/docs/latest-v24.x/api/deprecations.html>
