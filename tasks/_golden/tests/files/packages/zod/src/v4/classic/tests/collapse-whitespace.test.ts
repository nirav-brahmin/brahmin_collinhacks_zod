import { expect, test } from "vitest";
import * as z from "zod/v4";

test("collapses internal whitespace runs to a single space", () => {
  const schema = z.string().collapseWhitespace();
  expect(schema.parse("hello    world")).toBe("hello world");
  expect(schema.parse("a  b   c")).toBe("a b c");
});

test("treats tabs, newlines and other whitespace as whitespace", () => {
  const schema = z.string().collapseWhitespace();
  expect(schema.parse("a\t\tb\n\nc\r\nd")).toBe("a b c d");
  expect(schema.parse("x  y")).toBe("x y");
});

test("removes leading and trailing whitespace", () => {
  const schema = z.string().collapseWhitespace();
  expect(schema.parse("   padded   value  ")).toBe("padded value");
  expect(schema.parse("\n\t lone \t\n")).toBe("lone");
});

test("handles empty and whitespace-only strings", () => {
  const schema = z.string().collapseWhitespace();
  expect(schema.parse("")).toBe("");
  expect(schema.parse("     ")).toBe("");
  expect(schema.parse("no-change")).toBe("no-change");
});

test("later checks validate the collapsed value", () => {
  const schema = z.string().collapseWhitespace().max(5);
  expect(schema.parse("  a   b  ")).toBe("a b");
  expect(schema.safeParse("ab    cd   ef").success).toBe(false);
  expect(z.string().collapseWhitespace().min(1).safeParse("    ").success).toBe(false);
});

test("is chainable with other transforms", () => {
  expect(z.string().collapseWhitespace().toUpperCase().parse("  hi   there ")).toBe("HI THERE");
  expect(z.string().toLowerCase().collapseWhitespace().parse("A   B")).toBe("a b");
});

test("standalone z.collapseWhitespace() check works with .check()", () => {
  const schema = z.string().check(z.collapseWhitespace());
  expect(schema.parse(" one   two ")).toBe("one two");
  expect(z.string().collapseWhitespace().safeParse(42).success).toBe(false);
});
