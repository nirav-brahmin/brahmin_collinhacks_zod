import { expect, test } from "vitest";
import * as z from "zod/v4";

test("clamp moves out-of-range values to the nearest bound", () => {
  const schema = z.number().clamp(0, 10);
  const below: number = schema.parse(-5);
  expect(below).toBe(0);
  expect(schema.parse(15)).toBe(10);
  expect(schema.parse(7)).toBe(7);
  expect(schema.parse(0)).toBe(0);
  expect(schema.parse(10)).toBe(10);
  expect(schema.safeParse(1000).success).toBe(true);
});

test("clamp throws at definition time when min > max", () => {
  expect(() => z.number().clamp(5, 1)).toThrow();
  expect(() => z.number().clamp(3, 3)).not.toThrow();
  expect(z.number().clamp(3, 3).parse(100)).toBe(3);
  expect(z.number().clamp(3, 3).parse(-100)).toBe(3);
});

test("clamp preserves negative zero", () => {
  expect(Object.is(z.number().clamp(0, 10).parse(-0), -0)).toBe(true);
  expect(Object.is(z.number().clamp(-1, 1).parse(-0), -0)).toBe(true);
});

test("checks after clamp see the clamped value", () => {
  expect(z.number().clamp(0, 10).max(10).parse(15)).toBe(10);
  expect(z.number().clamp(0, 10).min(5).safeParse(-5).success).toBe(false);
  expect(z.number().clamp(0, 10).positive().safeParse(-3).success).toBe(false);
});

test("checks before clamp see the raw value", () => {
  expect(z.number().max(10).clamp(0, 10).safeParse(15).success).toBe(false);
  expect(z.number().min(-100).clamp(0, 10).parse(-50)).toBe(0);
});

test("non-number input still fails with invalid_type", () => {
  const result = z.number().clamp(0, 10).safeParse("5");
  expect(result.success).toBe(false);
  expect(result.error?.issues[0]?.code).toBe("invalid_type");
  expect(z.number().clamp(0, 10).safeParse(Number.NaN).success).toBe(false);
});

test("clamp works on coerced numbers and integer schemas", () => {
  expect(z.coerce.number().clamp(0, 10).parse("42")).toBe(10);
  expect(z.int().clamp(0, 10).parse(20)).toBe(10);
  expect(z.int().clamp(0, 10).safeParse(1.5).success).toBe(false);
});

test("clamp applies when encoding and decoding", () => {
  const schema = z.number().clamp(0, 10);
  expect(schema.encode(15)).toBe(10);
  expect(schema.decode(-3)).toBe(0);
  expect(schema.encode(4)).toBe(4);
});
