// Stop hook: valid TypeScript that node cannot run, because enum is not erasable syntax
enum Kind { A }
console.log(Kind.A);
