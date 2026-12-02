import { NextResponse } from "next/server";
import { verifySessionToken } from "@/lib/auth";
import { authConfig } from "@/lib/config";

export async function GET(request) {
  const token = request.cookies.get(authConfig.cookieName)?.value;
  const unlocked = verifySessionToken(token);
  return NextResponse.json({ unlocked });
}

export async function DELETE() {
  const response = NextResponse.json({ ok: true });
  response.cookies.set(authConfig.cookieName, "", {
    httpOnly: true,
    secure: process.env.NODE_ENV === "production",
    sameSite: "lax",
    path: "/",
    maxAge: 0,
  });
  return response;
}