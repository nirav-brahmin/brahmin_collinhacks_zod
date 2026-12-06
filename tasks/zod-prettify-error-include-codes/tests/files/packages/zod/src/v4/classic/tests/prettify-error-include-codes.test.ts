import { expect, test } from "vitest";
import * as z from "zod/v4";

test("includeCodes appends the issue code in brackets", () => {
  const result = z.string().min(3, "Too short").safeParse("ab");
  expect(result.success).toBe(false);
  expect(z.prettifyError(result.error!, { includeCodes: true })).toBe("✖ Too short [too_small]");
});

test("custom refinement issues show the custom code", () => {
  const result = z
    .string()
    .refine((v) => v.startsWith("x"), "Must start with x")
    .safeParse("abc");
  expect(result.success).toBe(false);
  expect(z.prettifyError(result.error!, { includeCodes: true })).toBe("✖ Must start with x [custom]");
});

test("omitted or false includeCodes keeps the original output", () => {
  const result = z.string().min(3, "Too short").safeParse("ab");
  const err = result.error!;
  expect(z.prettifyError(err)).toBe("✖ Too short");
  expect(z.prettifyError(err, { includeCodes: false })).toBe("✖ Too short");
  expect(z.prettifyError(err, { includeCodes: true })).not.toBe(z.prettifyError(err, { includeCodes: false }));
});

test("empty options object behaves like the default", () => {
  const result = z.number({ error: "Need number" }).safeParse("x");
  const err = result.error!;
  expect(z.prettifyError(err, {})).toBe("✖ Need number");
  expect(z.prettifyError(err, { includeCodes: true })).toBe("✖ Need number [invalid_type]");
});

test("path lines and sort order are unchanged with includeCodes", () => {
  const schema = z.object({
    user: z.object({ name: z.string({ error: "Name required" }) }),
    age: z.number({ error: "Age must be a number" }),
  });
  const result = schema.safeParse({ user: { name: 1 }, age: "x" });
  expect(result.success).toBe(false);
  expect(z.prettifyError(result.error!, { includeCodes: true })).toBe(
    "✖ Age must be a number [invalid_type]\n  → at age\n✖ Name required [invalid_type]\n  → at user.name"
  );
  expect(z.prettifyError(result.error!)).toBe(
    "✖ Age must be a number\n  → at age\n✖ Name required\n  → at user.name"
  );
});

test("root-level and nested issues with different codes", () => {
  const schema = z.strictObject({ a: z.string().min(2, "a too short") }, { error: "Unknown keys" });
  const result = schema.safeParse({ a: "x", b: 1 });
  expect(result.success).toBe(false);
  expect(z.prettifyError(result.error!, { includeCodes: true })).toBe(
    "✖ Unknown keys [unrecognized_keys]\n✖ a too short [too_small]\n  → at a"
  );
});

test("issues without a code omit the bracket suffix", () => {
  const result = z.string().min(3, "Too short").safeParse("ab");
  const failure = {
    issues: [...result.error!.issues, { message: "Generic failure", path: ["field"] }],
  };
  expect(z.prettifyError(failure, { includeCodes: true })).toBe(
    "✖ Too short [too_small]\n✖ Generic failure\n  → at field"
  );
  expect(z.prettifyError({ issues: [{ message: "Only generic" }] }, { includeCodes: true })).toBe("✖ Only generic");
});
