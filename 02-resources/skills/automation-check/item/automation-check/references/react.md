# React

Applies only when a file contains JSX or imports from `react`. A `.tsx` or `.jsx` file with neither is plain TypeScript or JavaScript; use the matching file instead.

## When React appears in automation

- Expect React in a docs site, a plugin or mod UI, or a terminal UI script built on a renderer such as Ink.
- Do not expect React in a hook script; a hook that reads stdin and exits is Node, TypeScript, Python or shell.
- Treat a status line that prints one line from stdin as a plain script unless it imports a React renderer.

## Structure

- Use function components and Hooks; do not add class components.
- Call Hooks (functions named `use...`) only at the top level of a component or a custom Hook.
- Do not call Hooks inside conditions, loops, nested functions, event handlers, `try`/`catch`/`finally`, callbacks passed to `useMemo`, `useReducer` or `useEffect`, or after a conditional `return`.
- Name custom Hooks `use<Name>` so the lint rule can check them.
- Keep components pure: do not mutate props, state or module-level values during render.

## Lists and keys

- Give every element rendered from an array a `key` taken from stable data, such as an ID.
- Do not use the array index as a key when items can be inserted, removed or reordered.
- Do not generate keys during render (`Math.random()`); they never match between renders and remount every item.
- Pass an ID as a separate prop when the child needs it; `key` is not delivered as a prop.

## Effects

- Use an Effect only to synchronize with something outside React (a timer, subscription, process or stream).
- Return a cleanup function from every Effect that starts something, and make it undo the setup; React runs cleanup before the next setup and on unmount.
- List every reactive value the Effect reads in its dependency array; do not omit values to silence a warning.
- Clear every timer and remove every listener in cleanup.

## Input and output

- When the UI renders to a terminal, keep stdout for the rendered output and write diagnostics to stderr.
- Do not read stdin in a component when an event on stdin is the program's input; read and parse it before rendering.

## Errors and exit codes

- Set the exit code from the entry point after the app unmounts (for example, `process.exitCode = 1` after the exit promise rejects).
- Follow the exit code rules in the Node or TypeScript reference for the entry file.

## Safety

- Do not render untrusted strings with `dangerouslySetInnerHTML`.
- Do not build shell commands from props or state.

## Testing

- Test pure logic apart from components; test components with the renderer's own test utilities when the project has them.
- Run the project's test script when `package.json` defines one.

## Checks to run

- `npx eslint <file>` when the project has an ESLint config; check that it includes `eslint-plugin-react-hooks`.
- `npx tsc --noEmit` for `.tsx` files when the project has a `tsconfig.json`.
- Apply the Node or TypeScript checks to the entry file.

## Sources

- <https://react.dev/reference/rules/rules-of-hooks>
- <https://react.dev/reference/react/useEffect>
- <https://react.dev/learn/rendering-lists>
- <https://github.com/vadimdemedes/ink> (Ink: React renderer for terminals)
