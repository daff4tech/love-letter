#!/usr/bin/env node
// Membuat hash password untuk environment variable ACCESS_PASSWORD_HASH.
// Contoh: node scripts/hash-password.mjs 0509
import crypto from "node:crypto";

const password = process.argv[2];
if (!password) {
  console.error("Gunakan: node scripts/hash-password.mjs <password>");
  process.exit(1);
}

const salt = crypto.randomBytes(16);
const derived = crypto.scryptSync(password, salt, 64);
console.log(
  `scrypt:${salt.toString("base64url")}:${derived.toString("base64url")}`
);