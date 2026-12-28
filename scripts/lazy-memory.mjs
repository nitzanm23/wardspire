/**
 * WardSpire: makes one part of Pyodide wait until it is used.
 *
 * As it loads, Pyodide makes a shared WebAssembly memory for a short sleep, which runs only
 * when reading from a terminal has to wait. A page that is not cross-origin isolated, as no
 * GitHub Pages site can be, gets a browser warning for every shared memory it makes, so every
 * visit showed one. The change makes the memory the first time the sleep runs instead, which
 * this project never does. A Pyodide whose code no longer matches is copied unchanged.
 */

const EAGER =
  /var (\w+)=new Int32Array\(new WebAssembly\.Memory\(\{shared:!0,initial:1,maximum:1\}\)\.buffer\);function (\w+)\((\w+)\)\{try\{return Atomics\.wait\(\1,0,0,\3\),!0\}catch\{return!1\}\}/;

/**
 * Pyodide's code with the shared memory made on first use, and whether it changed.
 * @param {string} code the text of pyodide.asm.mjs
 * @returns {{ code: string, changed: boolean }}
 */
export function lazySharedMemory(code) {
  if (!EAGER.test(code)) return { code, changed: false };
  return {
    code: code.replace(
      EAGER,
      "var $1;function $2($3){try{return $1??=new Int32Array(new WebAssembly.Memory(" +
        "{shared:!0,initial:1,maximum:1}).buffer),Atomics.wait($1,0,0,$3),!0}catch{return!1}}",
    ),
    changed: true,
  };
}
