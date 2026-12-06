# Add `collapseWhitespace()` to Zod string schemas

## Background
Zod string schemas already support normalizing transforms such as `.trim()`, `.toLowerCase()` and `.slugify()`. Users who accept free-text input (names, titles, search queries) frequently need to normalize messy spacing as well, for example turning `"  John    Smith "` into `"John Smith"`. Today they must write a custom `.transform()` / `.overwrite()` for this.

## Requirement
Add a new built-in string transform, **`collapseWhitespace()`**, available in two forms:

1. As a method on string schemas: `z.string().collapseWhitespace()`
2. As a standalone check usable with `.check()`: `z.string().check(z.collapseWhitespace())`

## Behaviour
- Every run of one or more whitespace characters inside the string is replaced by a **single ASCII space** (`" "`).
- Leading and trailing whitespace is **removed entirely**.
- "Whitespace" means everything matched by JavaScript's `\s` (spaces, tabs, `\n`, `\r`, non-breaking space ` `, etc.).
- An empty or whitespace-only string becomes `""`.
- Like `.trim()`, it **rewrites the value in place**: the schema's output type stays `string`, and checks added **after** it (e.g. `.min()`, `.max()`) validate the collapsed value. It composes with other string transforms in the order they are chained.
- Non-string input is still rejected by the string schema as usual.

## Examples
```ts
z.string().collapseWhitespace().parse("hello    world");      // "hello world"
z.string().collapseWhitespace().parse("  a\t\tb\n\nc  ");      // "a b c"
z.string().collapseWhitespace().parse("     ");               // ""
z.string().collapseWhitespace().max(5).parse("  a   b  ");    // "a b"
z.string().collapseWhitespace().max(5).safeParse("ab    cd   ef").success; // false
z.string().collapseWhitespace().toUpperCase().parse(" hi   there "); // "HI THERE"
z.string().check(z.collapseWhitespace()).parse(" one   two ");      // "one two"
```

## Constraints
- Do not change the behaviour of any existing API. All existing tests must keep passing.
- The method must be typed so that `z.string().collapseWhitespace()` type-checks under the repository's TypeScript configuration.
