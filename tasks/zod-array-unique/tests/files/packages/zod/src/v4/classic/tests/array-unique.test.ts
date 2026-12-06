import { expect, test } from "vitest";
import * as z from "zod/v4";

test("unique arrays, empty arrays and single-element arrays pass", () => {
  const schema = z.array(z.string()).unique();
  expect(schema.parse(["a", "b", "c"])).toEqual(["a", "b", "c"]);
  expect(schema.parse([])).toEqual([]);
  expect(schema.parse(["only"])).toEqual(["only"]);
  expect(z.array(z.number()).min(2).unique().parse([1, 2])).toEqual([1, 2]);
});

test("a duplicate reports a custom issue at the later index with duplicateOf", () => {
  const result = z.array(z.string()).unique().safeParse(["a", "b", "a"]);
  expect(result.success).toBe(false);
  expect(result.error!.issues).toMatchObject([
    {
      code: "custom",
      path: [2],
      params: { duplicateOf: 0 },
      message: "Array items must be unique",
    },
  ]);
});

test("every repeat is reported and points at the first occurrence", () => {
  const triple = z.array(z.number()).unique().safeParse([7, 1, 7, 2, 3, 7]);
  expect(triple.error!.issues).toMatchObject([
    { code: "custom", path: [2], params: { duplicateOf: 0 } },
    { code: "custom", path: [5], params: { duplicateOf: 0 } },
  ]);

  const mixed = z.array(z.string()).unique().safeParse(["x", "y", "x", "z", "y", "x"]);
  expect(mixed.error!.issues).toMatchObject([
    { path: [2], params: { duplicateOf: 0 } },
    { path: [4], params: { duplicateOf: 1 } },
    { path: [5], params: { duplicateOf: 0 } },
  ]);
});

test("comparison uses SameValueZero semantics", () => {
  expect(z.array(z.any()).unique().safeParse([NaN, NaN]).success).toBe(false);
  expect(z.array(z.number()).unique().safeParse([0, -0]).success).toBe(false);
  expect(z.array(z.any()).unique().safeParse([{ a: 1 }, { a: 1 }]).success).toBe(true);
  const shared = { a: 1 };
  const result = z.array(z.any()).unique().safeParse([shared, { b: 2 }, shared]);
  expect(result.success).toBe(false);
  expect(result.error!.issues).toMatchObject([{ path: [2], params: { duplicateOf: 0 } }]);
});

test("a single undefined element is not a duplicate and only real indices are reported", () => {
  const schema = z.array(z.any()).unique();
  expect(schema.safeParse([undefined, 1]).success).toBe(true);
  expect(schema.safeParse([1, undefined]).success).toBe(true);
  expect(z.array(z.string().optional()).unique().parse(["a", undefined])).toEqual(["a", undefined]);

  const dup = schema.safeParse([undefined, undefined]);
  expect(dup.success).toBe(false);
  expect(dup.error!.issues).toHaveLength(1);
  expect(dup.error!.issues).toMatchObject([{ code: "custom", path: [1], params: { duplicateOf: 0 } }]);
});

test("string and error params override the default message", () => {
  const byString = z.array(z.string()).unique("no dupes").safeParse(["a", "a"]);
  expect(byString.error!.issues[0].message).toBe("no dupes");

  const byErrorString = z.array(z.string()).unique({ error: "still no dupes" }).safeParse(["a", "a"]);
  expect(byErrorString.error!.issues[0].message).toBe("still no dupes");

  const byErrorFn = z
    .array(z.string())
    .unique({ error: () => "from function" })
    .safeParse(["a", "a"]);
  expect(byErrorFn.error!.issues[0].message).toBe("from function");
});

test("the check runs on the parsed output of the elements", () => {
  const schema = z.array(z.string().toLowerCase()).unique();
  const result = schema.safeParse(["A", "b", "a"]);
  expect(result.success).toBe(false);
  expect(result.error!.issues).toMatchObject([{ code: "custom", path: [2], params: { duplicateOf: 0 } }]);
});

test("the check is skipped when element parsing produced aborting issues", () => {
  const result = z.array(z.number()).unique().safeParse(["x", "x"]);
  expect(result.success).toBe(false);
  expect(result.error!.issues).toHaveLength(2);
  expect(result.error!.issues.every((iss) => iss.code === "invalid_type")).toBe(true);
});

test("by default duplicate issues do not abort later refinements", () => {
  const result = z
    .array(z.string())
    .unique()
    .refine(() => false, "later")
    .safeParse(["a", "a"]);
  expect(result.success).toBe(false);
  expect(result.error!.issues.map((iss) => iss.message)).toEqual(["Array items must be unique", "later"]);
});

test("abort: true stops later refinements but still reports every duplicate", () => {
  const result = z
    .array(z.string())
    .unique({ abort: true })
    .refine(() => false, "later")
    .safeParse(["a", "a", "a"]);
  expect(result.success).toBe(false);
  expect(result.error!.issues).toMatchObject([
    { code: "custom", path: [1], params: { duplicateOf: 0 }, message: "Array items must be unique" },
    { code: "custom", path: [2], params: { duplicateOf: 0 }, message: "Array items must be unique" },
  ]);
  expect(result.error!.issues).toHaveLength(2);
});

test("toJSONSchema emits uniqueItems for arrays carrying the check", () => {
  const json = z.array(z.string()).unique().toJSONSchema();
  expect(json).toMatchObject({ type: "array", items: { type: "string" }, uniqueItems: true });
  const plain = z.array(z.string()).toJSONSchema();
  expect("uniqueItems" in plain).toBe(false);
});
