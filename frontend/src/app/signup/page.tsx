"use client";

import { FormEvent, useState } from "react";
import Link from "next/link";
import { supabase } from "@/lib/supabase";
import { resendConfirmationEmail } from "@/lib/auth";

export default function SignupPage() {
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [resending, setResending] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [confirmationPending, setConfirmationPending] = useState(false);

  async function handleSignup(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setLoading(true);
    setError("");
    setSuccess("");

    try {
      const { data, error: signupError } = await supabase.auth.signUp({
        email,
        password,
        options: {
          data: { display_name: name },
          emailRedirectTo: `${window.location.origin}/auth/callback`,
        },
      });

      if (signupError) throw signupError;

      if (data.session) {
        setSuccess("تم إنشاء حسابك وتسجيل دخولك بنجاح.");
      } else {
        setConfirmationPending(true);
        setSuccess("تم إرسال رسالة تأكيد إلى بريدك الإلكتروني.");
      }
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "تعذر إنشاء الحساب."
      );
    } finally {
      setLoading(false);
    }
  }

  async function handleResend() {
    setResending(true);
    setError("");
    setSuccess("");

    try {
      await resendConfirmationEmail(email);
      setSuccess("تم إرسال رسالة تأكيد جديدة. تحقق من بريدك الإلكتروني.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "تعذر إعادة إرسال الرسالة.");
    } finally {
      setResending(false);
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
          <h1 className="text-2xl font-semibold">أنشئ حسابك</h1>
          <p className="mt-2 text-sm text-white/55">
            ابدأ رحلتك التعليمية معنا
          </p>
        </div>

        <form onSubmit={handleSignup} className="space-y-5">
          <div>
            <label htmlFor="name" className="mb-2 block text-sm text-white/75">
              الاسم
            </label>
            <input
              id="name"
              type="text"
              required
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="اسمك الكامل"
              className="w-full rounded-xl border border-white/10 bg-[#0b1d32] px-4 py-3 outline-none transition focus:border-[#45d6c5]"
            />
          </div>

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
              minLength={8}
              autoComplete="new-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="8 أحرف على الأقل"
              className="w-full rounded-xl border border-white/10 bg-[#0b1d32] px-4 py-3 text-left outline-none transition focus:border-[#45d6c5]"
              dir="ltr"
            />
          </div>

          {error && (
            <p role="alert" className="rounded-xl bg-red-500/10 p-3 text-sm text-red-300">
              {error}
            </p>
          )}

          {success && (
            <p role="status" className="rounded-xl bg-emerald-500/10 p-3 text-sm text-emerald-300">
              {success}
            </p>
          )}

          <button
            type="submit"
            disabled={loading}
            className="w-full rounded-xl bg-[#35c9b8] px-4 py-3 font-semibold text-[#071426] transition hover:bg-[#65e3d3] disabled:cursor-not-allowed disabled:opacity-60"
          >
            {loading ? "جارٍ إنشاء الحساب..." : "إنشاء حساب"}
          </button>
        </form>

        {confirmationPending && (
          <button
            type="button"
            onClick={handleResend}
            disabled={resending}
            className="mt-4 w-full rounded-xl border border-[#45d6c5]/40 px-4 py-3 text-sm text-[#45d6c5] transition hover:bg-[#45d6c5]/10 disabled:opacity-60"
          >
            {resending ? "جارٍ إعادة الإرسال..." : "إعادة إرسال رسالة التأكيد"}
          </button>
        )}

        <p className="mt-7 text-center text-sm text-white/55">
          لديك حساب بالفعل؟{" "}
          <Link href="/login" className="font-semibold text-[#45d6c5] hover:text-white">
            تسجيل الدخول
          </Link>
        </p>
      </section>
    </main>
  );
}

