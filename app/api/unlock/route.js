import { NextResponse } from "next/server";
import {
  checkRateLimit,
  clearFailedAttempts,
  createSessionToken,
  getClientKey,
  registerFailedAttempt,
  sessionCookieOptions,
  verifyPassword,
} from "@/lib/auth";
import { authConfig } from "@/lib/config";

export async function POST(request) {
  let body;
  try {
    body = await request.json();
  } catch {
    return NextResponse.json(
      { ok: false, message: "Permintaan tidak valid." },
      { status: 400 }
    );
  }

  const key = getClientKey(request);
  const limit = checkRateLimit(key);
  if (!limit.allowed) {
    return NextResponse.json(
      {
        ok: false,
        message: `Terlalu banyak percobaan. Coba lagi dalam ${Math.ceil(
          limit.retryAfterSeconds / 60
        )} menit yaa.`,
        retryAfterSeconds: limit.retryAfterSeconds,
      },
      { status: 429 }
    );
  }

  const password = typeof body?.password === "string" ? body.password : "";

  if (!verifyPassword(password)) {
    registerFailedAttempt(key);
    return NextResponse.json(
      {
        ok: false,
        message: "Hehe, password-nya belum tepat. Coba lagi yaa.",
      },
      { status: 401 }
    );
  }

  clearFailedAttempts(key);
  const token = createSessionToken();
  const response = NextResponse.json({ ok: true });
  response.cookies.set(authConfig.cookieName, token, sessionCookieOptions());
  return response;
}