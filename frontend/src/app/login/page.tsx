"use client";

import { FormEvent, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { supabase } from "@/lib/supabase";
import { getMyProfile } from "@/lib/api";

export default function LoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  async function handleLogin(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setLoading(true);
    setError("");
    setMessage("");

    try {
      const { data, error: authError } =
        await supabase.auth.signInWithPassword({
          email,
          password,
        });

      if (authError) throw authError;
      if (!data.session) throw new Error("لم يتم إنشاء جلسة تسجيل الدخول.");

      const profile = await getMyProfile(data.session.access_token);

      setMessage(
        `مرحبًا بك! تم تسجيل الدخول بنجاح. ${
          profile.roles?.includes("student")
            ? "دورك: طالب"
            : profile.roles?.includes("teacher")
              ? "دورك: معلم"
              : "تم تحميل بيانات حسابك"
        }`
      );

      router.replace(profile.roles?.includes("student") ? "/dashboard" : profile.roles?.includes("teacher") ? "/teacher/dashboard" : "/");
      router.refresh();
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "تعذر تسجيل الدخول. حاول مرة أخرى."
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="flex min-h-screen items-center justify-center bg-[#071426] px-5 py-12 text-[#f5f1e8]" dir="rtl">
      <section className="w-full max-w-md rounded-3xl border border-white/10 bg-white/[0.04] p-8 shadow-2xl backdrop-blur-xl">
        <Link href="/" className="text-sm text-[#45d6c5] hover:text-white">
          ← العودة إلى OYOON
        </Link>

        <div className="mb-8 mt-8 text-center">
          <div className="mb-3 text-4xl font-bold tracking-[0.18em] text-[#45d6c5]">
            OYOON
          </div>
          <h1 className="text-2xl font-semibold">مرحبًا بعودتك</h1>
          <p className="mt-2 text-sm text-white/55">
            سجّل الدخول لمتابعة رحلتك التعليمية
          </p>
        </div>

        <form onSubmit={handleLogin} className="space-y-5">
          <div>
            <label htmlFor="email" className="mb-2 block text-sm text-white/75">
              البريد الإلكتروني
            </label>
            <input
              id="email"
              type="email"
              required
              autoComplete="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="name@example.com"
              className="w-full rounded-xl border border-white/10 bg-[#0b1d32] px-4 py-3 text-left outline-none transition focus:border-[#45d6c5]"
              dir="ltr"
            />
          </div>

          <div>
            <label htmlFor="password" className="mb-2 block text-sm text-white/75">
              كلمة المرور
            </label>
            <input
              id="password"
              type="password"
              required
              autoComplete="current-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
              className="w-full rounded-xl border border-white/10 bg-[#0b1d32] px-4 py-3 text-left outline-none transition focus:border-[#45d6c5]"
              dir="ltr"
            />
          </div>

          {error && (
            <p role="alert" className="rounded-xl bg-red-500/10 p-3 text-sm text-red-300">
              {error}
            </p>
          )}

          {message && (
            <p role="status" className="rounded-xl bg-emerald-500/10 p-3 text-sm text-emerald-300">
              {message}
            </p>
          )}

          <button
            type="submit"
            disabled={loading}
            className="w-full rounded-xl bg-[#35c9b8] px-4 py-3 font-semibold text-[#071426] transition hover:bg-[#65e3d3] disabled:cursor-not-allowed disabled:opacity-60"
          >
            {loading ? "جارٍ تسجيل الدخول..." : "تسجيل الدخول"}
          </button>
        </form>

        <p className="mt-7 text-center text-sm text-white/55">
          ليس لديك حساب؟{" "}
          <Link href="/signup" className="font-semibold text-[#45d6c5] hover:text-white">
            أنشئ حسابًا جديدًا
          </Link>
        </p>
      </section>
    </main>
  );
}


