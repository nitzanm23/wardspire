/**
 * WardSpire: build-time types.
 *
 * Vite's own types, so import.meta.env type-checks, and the app's version.
 */

/// <reference types="vite/client" />

/** The version in package.json, which pyproject.toml and __init__.py repeat. */
declare const __APP_VERSION__: string;
