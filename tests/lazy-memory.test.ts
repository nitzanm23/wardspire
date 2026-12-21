/** WardSpire: tests for the change to Pyodide's shared memory (scripts/lazy-memory.mjs). */

import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import { lazySharedMemory } from "../scripts/lazy-memory.mjs";

const PYODIDE = readFileSync("node_modules/pyodide/pyodide.asm.mjs", "utf8");
const SHARED = "new WebAssembly.Memory({shared:!0";

describe("Pyodide's shared memory", () => {
  it("is made on first use, not as Pyodide loads", () => {
    const { code, changed } = lazySharedMemory(PYODIDE);
    expect(changed).toBe(true);
    const sleep = code.slice(code.indexOf(SHARED) - 80, code.indexOf(SHARED));
    expect(sleep).toMatch(
      /function \w+\(\w+\)\{try\{return \w+\?\?=new Int32Array\($/,
    );
    expect(code.split(SHARED)).toHaveLength(2);
    expect(code.length - PYODIDE.length).toBeLessThan(10);
  });

  it("leaves code it doesn't recognize as it is", () => {
    expect(lazySharedMemory("let a = 1;")).toEqual({
      code: "let a = 1;",
      changed: false,
    });
  });
});
