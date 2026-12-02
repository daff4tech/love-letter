import crypto from "node:crypto";
import { authConfig } from "./config";

const SCRYPT_KEY_LENGTH = 64;
const HASH_PREFIX = "scrypt";

function getSessionSecret() {
  const secret = process.env.SESSION_SECRET;
  if (secret && secret.length >= 16) return secret;
  if (process.env.NODE_ENV === "production") {
    console.warn(
      "[auth] SESSION_SECRET belum diatur. Gunakan environment variable yang kuat di production."
    );
  }
  return "dev-only-secret-ganti-di-vercel";
}

// Format: scrypt:<salt base64url>:<hash base64url>
// Tidak memakai karakter "$" agar aman dari interpolasi dotenv / shell.
export function hashPassword(password) {
  const salt = crypto.randomBytes(16);
  const derived = crypto.scryptSync(password, salt, SCRYPT_KEY_LENGTH);
  return `${HASH_PREFIX}:${salt.toString("base64url")}:${derived.toString("base64url")}`;
}

function safeEqual(a, b) {
  const bufferA = Buffer.from(a);
  const bufferB = Buffer.from(b);
  if (bufferA.length !== bufferB.length) return false;
  return crypto.timingSafeEqual(bufferA, bufferB);
}

export function verifyPassword(password) {
  if (typeof password !== "string" || password.length === 0) return false;

  const storedHash = process.env.ACCESS_PASSWORD_HASH;
  if (storedHash && storedHash.startsWith(`${HASH_PREFIX}:`)) {
    const [, saltB64, hashB64] = storedHash.split(":");
    if (!saltB64 || !hashB64) return false;
    try {
      const salt = Buffer.from(saltB64, "base64url");
      const expected = Buffer.from(hashB64, "base64url");
      if (expected.length === 0) return false;
      const derived = crypto.scryptSync(password, salt, expected.length);
      return crypto.timingSafeEqual(derived, expected);
    } catch {
      return false;
    }
  }

  // Fallback: password disimpan sebagai environment variable biasa (tetap server-side).
  const plain = process.env.ACCESS_PASSWORD;
  if (typeof plain === "string" && plain.length > 0) {
    return safeEqual(password, plain);
  }

  return false;
}

function base64url(input) {
  return Buffer.from(input).toString("base64url");
}

export function createSessionToken() {
  const payload = {
    exp: Date.now() + authConfig.sessionDurationSeconds * 1000,
    nonce: crypto.randomBytes(8).toString("hex"),
  };
  const body = base64url(JSON.stringify(payload));
  const signature = crypto
    .createHmac("sha256", getSessionSecret())
    .update(body)
    .digest("base64url");
  return `${body}.${signature}`;
}

export function verifySessionToken(token) {
  if (typeof token !== "string" || !token.includes(".")) return false;
  const [body, signature] = token.split(".");
  if (!body || !signature) return false;

  const expected = crypto
    .createHmac("sha256", getSessionSecret())
    .update(body)
    .digest("base64url");
  if (!safeEqual(signature, expected)) return false;

  try {
    const payload = JSON.parse(Buffer.from(body, "base64url").toString("utf8"));
    return typeof payload.exp === "number" && payload.exp > Date.now();
  } catch {
    return false;
  }
}

// Rate limit sederhana berbasis memori (best-effort untuk serverless).
const globalForRateLimit = globalThis;
if (!globalForRateLimit.__adeeRateLimit) {
  globalForRateLimit.__adeeRateLimit = new Map();
}
const attempts = globalForRateLimit.__adeeRateLimit;

export function getClientKey(request) {
  const forwarded = request.headers.get("x-forwarded-for");
  if (forwarded) return forwarded.split(",")[0].trim();
  return request.headers.get("x-real-ip") || "local";
}

export function checkRateLimit(key) {
  const now = Date.now();
  const record = attempts.get(key);
  if (!record) return { allowed: true, retryAfterSeconds: 0 };

  if (record.blockedUntil && record.blockedUntil > now) {
    return {
      allowed: false,
      retryAfterSeconds: Math.ceil((record.blockedUntil - now) / 1000),
    };
  }

  if (record.resetAt <= now) {
    attempts.delete(key);
    return { allowed: true, retryAfterSeconds: 0 };
  }

  return { allowed: true, retryAfterSeconds: 0 };
}

export function registerFailedAttempt(key) {
  const now = Date.now();
  const record = attempts.get(key);

  if (!record || record.resetAt <= now) {
    attempts.set(key, {
      count: 1,
      resetAt: now + authConfig.attemptWindowMs,
      blockedUntil: 0,
    });
    return;
  }

  record.count += 1;
  if (record.count >= authConfig.maxFailedAttempts) {
    record.blockedUntil = now + authConfig.blockDurationMs;
    record.count = 0;
    record.resetAt = now + authConfig.attemptWindowMs;
  }
  attempts.set(key, record);
}

export function clearFailedAttempts(key) {
  attempts.delete(key);
}

export function sessionCookieOptions() {
  return {
    httpOnly: true,
    secure: process.env.NODE_ENV === "production",
    sameSite: "lax",
    path: "/",
    maxAge: authConfig.sessionDurationSeconds,
  };
}