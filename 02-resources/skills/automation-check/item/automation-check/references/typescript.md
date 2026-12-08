# TypeScript

Applies when a hook or skill script is a `.ts`, `.mts` or `.cts` file, or a `.tsx` file that does not use React.

## Structure

- Decide how the script runs: Node type stripping (runs `.ts` directly, no type check) or a compile step (`tsc` or a bundler). Write to the stricter one.
- Under Node type stripping, use only erasable syntax. Node strips types and replaces them with whitespace; it does not transform code.
- Do not use `enum`, `namespace` with runtime code, class parameter properties (`constructor(private x: number)`), `import x = require()` aliases or `export =`; Node fails with `ERR_UNSUPPORTED_TYPESCRIPT_SYNTAX` unless `--experimental-transform-types` is passed.
- Replace an `enum` with a union of string literals or an `as const` object.
- Set `erasableSyntaxOnly` in `tsconfig.json` so `tsc` rejects syntax Node cannot run.
- Write relative imports with the real file extension (`./lib.ts`) when Node runs the file directly; Node does no extension search.
- Set `allowImportingTsExtensions` together with `noEmit` for `.ts` extension imports; TypeScript allows the flag only when it emits no JavaScript.
- Set `verbatimModuleSyntax` and write type-only imports as `import type { X }` so stripping leaves no dead import.
- Follow the Node reference for ESM versus CommonJS, `package.json` `"type"` and stdin reading.

## Input and output

- Parse the event as `unknown` and narrow it with checks or a schema; do not cast with `as`.
- Declare a type for the event fields the script uses, mark optional fields optional, and handle the missing case.
- Use `satisfies` to check a constant (a lookup table, a config object) against a type without widening it.
- Write only the expected JSON to stdout; write diagnostics to stderr.

## Errors and exit codes

- Exit 0 for success, 2 to block with the reason on stderr, any other nonzero for a non-blocking error.
- Set `process.exitCode` instead of calling `process.exit()` where output may still be pending.
- Type caught errors as `unknown` and narrow with `instanceof Error` before reading `.message`.

## Safety

- Do not use `any`; use `unknown` and narrow it. Allow `any` only at a documented boundary, with a comment.
- Do not suppress errors with `@ts-ignore`; use `@ts-expect-error` with a reason when a suppression is unavoidable.
- Do not use non-null assertions (`!`) on data from the event or the filesystem.
- Run commands with `execFile` or `spawn` and an argument array; never build a command string from event data.

## Compiler settings

- Set `"strict": true`.
- Set `"noUncheckedIndexedAccess": true` so array and index-signature reads include `undefined`, and handle that case.
- Set `"noEmit": true` for scripts run directly by Node.
- Set `"module": "nodenext"` for Node so `tsc` checks imports the way Node resolves them.

## Testing

- Put tests next to the script as `<name>.test.ts` using `node:test`; Node runs `.ts` test files by default unless `--no-strip-types` is set.
- Test the exit code, stdout and stderr by running the script as a child process with sample stdin.

## Checks to run

- `npx tsc --noEmit` when a `tsconfig.json` exists; add `-p <path>` to pick the project.
- `node <file>` with sample stdin, to prove Node can strip the types; `node --check` does not accept TypeScript syntax.
- `node --test` for the tests.
- `npx eslint <file>` when the project has an ESLint config.

## Sources

- <https://nodejs.org/docs/latest-v24.x/api/typescript.html>
- <https://nodejs.org/docs/latest-v24.x/api/esm.html>
- <https://www.typescriptlang.org/docs/handbook/release-notes/typescript-5-8.html>
- <https://www.typescriptlang.org/docs/handbook/release-notes/typescript-5-9.html>
- <https://www.typescriptlang.org/docs/handbook/release-notes/typescript-5-0.html>
- <https://www.typescriptlang.org/docs/handbook/release-notes/typescript-4-9.html>
- <https://www.typescriptlang.org/docs/handbook/modules/theory.html>
- <https://www.typescriptlang.org/docs/handbook/modules/guides/choosing-compiler-options.html>
