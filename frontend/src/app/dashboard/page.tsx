"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { supabase } from "@/lib/supabase";
import { getMyProfile, getMyPoints } from "@/lib/api";

type DashboardProfile = {
  email: string | null;
  account_status: string;
  profile: {
    username: string | null;
    display_name: string | null;
    preferred_language: string;
    timezone: string;
    created_at: string | null;
  };
  roles: string[];
  permissions: string[];
};

type PointsData = {
  label: "points";
  balance: number;
  entries: {
    id: string;
    delta: number;
    reason_code: string;
    note: string | null;
    created_at: string;
  }[];
};

export default function DashboardPage() {
  const router = useRouter();
  const [user, setUser] = useState<DashboardProfile | null>(null);
const [points, setPoints] = useState<PointsData | null>(null);
const [pointsError, setPointsError] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    async function loadDashboard() {
      try {
        const { data, error: sessionError } =
          await supabase.auth.getSession();

        if (sessionError) throw sessionError;

        const session = data.session;

        if (!session) {
          router.replace("/login");
          return;
        }

        const profile = await getMyProfile(session.access_token);
             setUser(profile);

             try {
               const pointsData = await getMyPoints(session.access_token);
               setPoints(pointsData);
             } catch (pointsErr) {
               setPointsError(
                 pointsErr instanceof Error
                   ? pointsErr.message
                   : "تعذر تحميل رصيد النقاط."
                 );
             }
        setUser(profile);
      } catch (err) {
        setError(
          err instanceof Error
            ? err.message
            : "تعذر تحميل بيانات الحساب."
        );
      } finally {
        setLoading(false);
      }
    }

    loadDashboard();
  }, [router]);

  async function handleLogout() {
    await supabase.auth.signOut();
    router.replace("/login");
    router.refresh();
  }

  if (loading) {
    return (
      <main
        className="flex min-h-screen items-center justify-center bg-[#071426] text-[#45d6c5]"
        dir="rtl"
      >
        <div className="text-center">
          <div className="mb-4 text-4xl font-bold tracking-widest">OYOON</div>
          <p className="text-sm text-white/60">جارٍ تجهيز مساحتك التعليمية...</p>
        </div>
      </main>
    );
  }

  if (error || !user) {
    return (
      <main
        className="flex min-h-screen items-center justify-center bg-[#071426] px-5 text-white"
        dir="rtl"
      >
        <div className="w-full max-w-md rounded-3xl border border-white/10 bg-white/[0.04] p-8 text-center">
          <h1 className="mb-4 text-xl font-bold">تعذر تحميل لوحة التحكم</h1>
          <p className="mb-6 text-sm text-red-300">{error}</p>
          <button
            onClick={() => router.push("/login")}
            className="rounded-xl bg-[#35c9b8] px-6 py-3 font-semibold text-[#071426]"
          >
            العودة لتسجيل الدخول
          </button>
        </div>
      </main>
    );
  }

  const displayName =
    user.profile.display_name || user.profile.username || "طالب OYOON";

  return (
    <main
      className="min-h-screen bg-[#071426] text-[#f5f1e8]"
      dir="rtl"
    >
      <header className="border-b border-white/10 bg-[#091a2e]/90">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-6 py-5">
          <Link href="/" className="text-2xl font-bold tracking-[0.16em] text-[#45d6c5]">
            OYOON
          </Link>

          <div className="flex items-center gap-4">
            <span className="hidden text-sm text-white/60 sm:inline">
              المساحة التعليمية
            </span>
            <button
              onClick={handleLogout}
              className="rounded-xl border border-white/10 px-4 py-2 text-sm text-white/75 transition hover:border-red-400/50 hover:text-red-300"
            >
              تسجيل الخروج
            </button>
          </div>
        </div>
      </header>

      <div className="mx-auto grid max-w-7xl gap-8 px-6 py-10 lg:grid-cols-[250px_1fr]">
        <aside className="h-fit rounded-3xl border border-white/10 bg-white/[0.035] p-6">
          <div className="mb-7 flex items-center gap-3">
            <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-[#35c9b8]/15 text-xl font-bold text-[#45d6c5]">
              {displayName.charAt(0).toUpperCase()}
            </div>
            <div className="min-w-0">
              <p className="truncate font-semibold">{displayName}</p>
              <p className="text-xs text-white/45">حساب الطالب</p>
            </div>
          </div>

          <nav className="space-y-2">
            <div className="rounded-xl bg-[#35c9b8]/10 px-4 py-3 font-medium text-[#45d6c5]">
              ◈ نظرة عامة
            </div>
            <Link
              href="/dashboard/academic"
              className="block rounded-xl px-4 py-3 text-sm text-white/70 transition hover:bg-[#35c9b8]/10 hover:text-[#45d6c5]"
            >
              ◫ الملف الأكاديمي
            </Link>
            <Link
              href="/dashboard/library"
              className="block rounded-xl px-4 py-3 text-sm text-white/70 transition hover:bg-[#35c9b8]/10 hover:text-[#45d6c5]"
            >
              ▤ المكتبة التعليمية
            </Link>
            <Link
              href="/dashboard/learning"
              className="block rounded-xl px-4 py-3 text-sm text-white/70 transition hover:bg-[#35c9b8]/10 hover:text-[#45d6c5]"
            >
              ◉ مساحة التعلم والأسئلة
            </Link>
            <Link
              href="/dashboard/study"
              className="block rounded-xl px-4 py-3 text-sm text-white/70 transition hover:bg-[#35c9b8]/10 hover:text-[#45d6c5]"
            >
              ▣ مساحة الدراسة
            </Link>
            <Link
              href="/dashboard/progress"
              className="block rounded-xl px-4 py-3 text-sm text-white/70 transition hover:bg-[#35c9b8]/10 hover:text-[#45d6c5]"
            >
              🏆 التقدم والإنجازات
            </Link>
            <Link
              href="/dashboard/settings"
              className="block rounded-xl px-4 py-3 text-sm text-white/70 transition hover:bg-[#35c9b8]/10 hover:text-[#45d6c5]"
            >
              ⚙ إعدادات الحساب
            </Link>
            <Link
              href="/dashboard/consent"
              className="block rounded-xl px-4 py-3 text-sm text-white/70 transition hover:bg-[#35c9b8]/10 hover:text-[#45d6c5]"
            >
              ◈ الموافقات وولي الأمر
            </Link>

          </nav>

          <div className="mt-8 rounded-2xl border border-white/10 bg-[#0b1d32] p-4">
            <p className="text-xs text-white/45">حالة الحساب</p>
            <p className="mt-2 font-semibold text-[#45d6c5]">
              {user.account_status}
            </p>
          </div>
        </aside>

        <section className="space-y-8">
          <div className="relative overflow-hidden rounded-3xl border border-white/10 bg-gradient-to-l from-[#103b4b] via-[#102c42] to-[#0b1d32] p-8 md:p-10">
            <div className="relative z-10 max-w-2xl">
              <p className="mb-3 text-sm font-medium text-[#45d6c5]">
                OYOON — BEYOND LEARNING
              </p>
              <h1 className="text-3xl font-bold leading-relaxed md:text-4xl">
                أهلًا بك، {displayName}
              </h1>
              <p className="mt-3 leading-8 text-white/65">
                رحلتك التعليمية تبدأ من هنا. اكتشف مساراتك، تابع تقدمك،
                وواصل بناء مستقبلك المعرفي.
              </p>
            </div>
            <div className="pointer-events-none absolute -left-12 -top-20 h-64 w-64 rounded-full bg-[#35c9b8]/10 blur-3xl" />
          </div>

          <Link
            href="/dashboard/academic"
            className="group flex flex-col justify-between gap-5 rounded-3xl border border-[#35c9b8]/25 bg-gradient-to-l from-[#103b4b] to-[#0b1d32] p-7 transition duration-300 hover:-translate-y-1 hover:border-[#45d6c5]/60 hover:shadow-[0_12px_40px_rgba(53,201,184,0.10)] sm:flex-row sm:items-center"
          >
            <div>
              <div className="mb-3 flex items-center gap-3">
                <span className="flex h-12 w-12 items-center justify-center rounded-2xl bg-[#35c9b8]/15 text-2xl text-[#45d6c5]">◫</span>
                <span className="text-lg font-bold text-white">ملفك الأكاديمي</span>
              </div>
              <p className="text-sm leading-7 text-white/60">
                أضف صفك ومسارك وموادك الدراسية حتى نجهّز لك تجربة تعليمية تناسب احتياجاتك.
              </p>
            </div>
            <span className="inline-flex items-center justify-center gap-2 self-start rounded-xl bg-[#35c9b8] px-6 py-3 text-sm font-bold text-[#071426] transition group-hover:bg-[#45d6c5] sm:self-center">
              عرض الملف الأكاديمي <span>←</span>
            </span>
          </Link>
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
            <div className="rounded-2xl border border-white/10 bg-white/[0.035] p-6">
              <p className="text-sm text-white/45">الدور الحالي</p>
              <p className="mt-3 text-2xl font-bold text-[#45d6c5]">
                {user.roles.includes("student") ? "طالب" : user.roles.join("، ") || "غير محدد"}
              </p>
            </div>

            <div className="rounded-2xl border border-white/10 bg-white/[0.035] p-6">
              <p className="text-sm text-white/45">حالة الحساب</p>
              <p className="mt-3 text-2xl font-bold">
                {user.account_status}
              </p>
            </div>

            <div className="rounded-2xl border border-white/10 bg-white/[0.035] p-6 sm:col-span-2 xl:col-span-1">
              <p className="text-sm text-white/45">الصلاحيات المتاحة</p>
              <p className="mt-3 text-2xl font-bold">
                {user.permissions.length}
              </p>
            </div>
          </div>
                 <div className="grid gap-6 lg:grid-cols-2">
                 <div className="rounded-3xl border border-[#35c9b8]/20 bg-gradient-to-l from-[#103b4b] to-[#0b1d32] p-7">
  <div className="flex flex-wrap items-center justify-between gap-4">
    <div>
      <p className="text-sm text-white/55">
        رصيدك من نقاط OYOON
      </p>

      <div className="mt-3 flex items-baseline gap-2">
        <span className="text-5xl font-bold text-[#45d6c5]">
          {points ? points.balance.toLocaleString("en-US") : "—"}
        </span>
        <span className="text-sm text-white/55">نقطة</span>
      </div>
    </div>

    <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-[#35c9b8]/15 text-3xl text-[#45d6c5]">
      ✧
    </div>
  </div>

  {pointsError && (
    <p className="mt-4 text-sm text-red-300">
      تعذر تحميل النقاط: {pointsError}
    </p>
  )}

  <div className="mt-7 border-t border-white/10 pt-5">
    <h3 className="mb-4 font-semibold">آخر حركات النقاط</h3>

    {!points && !pointsError && (
      <p className="text-sm text-white/45">
        جارٍ تحميل سجل النقاط...
      </p>
    )}

    {points && points.entries.length === 0 && (
      <p className="text-sm text-white/45">
        لا توجد حركات نقاط مسجلة حتى الآن.
      </p>
    )}

    {points && points.entries.length > 0 && (
      <div className="space-y-3">
        {points.entries.slice(0, 5).map((entry) => (
          <div
            key={entry.id}
            className="flex flex-wrap items-center justify-between gap-3 rounded-xl bg-white/[0.04] px-4 py-3"
          >
            <div>
              <p className="text-sm font-medium">
                {entry.note || entry.reason_code}
              </p>

              <p className="mt-1 text-xs text-white/40" dir="ltr">
                {new Date(entry.created_at).toLocaleDateString("ar")}
              </p>
            </div>

            <span
              className={`font-bold ${
                entry.delta > 0
                  ? "text-[#45d6c5]"
                  : "text-red-300"
              }`}
              dir="ltr"
            >
              {entry.delta > 0 ? "+" : ""}
              {entry.delta}
            </span>
          </div>
        ))}
      </div>
    )}
  </div>
</div>

            <div className="rounded-3xl border border-white/10 bg-white/[0.035] p-7">
              <h2 className="mb-6 text-lg font-bold">معلومات الحساب</h2>
              <div className="space-y-5">
                <div>
                  <p className="mb-1 text-xs text-white/40">الاسم</p>
                  <p>{displayName}</p>
                </div>
                <div>
                  <p className="mb-1 text-xs text-white/40">البريد الإلكتروني</p>
                  <p dir="ltr" className="text-right">{user.email || "غير متوفر"}</p>
                </div>
                <div>
                  <p className="mb-1 text-xs text-white/40">اسم المستخدم</p>
                  <p>{user.profile.username || "لم يتم تحديده"}</p>
                </div>
                <div>
                  <p className="mb-1 text-xs text-white/40">اللغة المفضلة</p>
                  <p>{user.profile.preferred_language || "العربية"}</p>
                </div>
              </div>
            </div>

            <div className="rounded-3xl border border-white/10 bg-white/[0.035] p-7">
              <h2 className="mb-6 text-lg font-bold">مساحتك التعليمية</h2>
              <div className="rounded-2xl border border-dashed border-white/15 bg-[#0b1d32]/60 p-6 text-center">
                <div className="mb-3 text-3xl text-[#45d6c5]">✧</div>
                <h3 className="font-semibold">رحلتك التعليمية بانتظارك</h3>
                <p className="mt-2 text-sm leading-7 text-white/45">
                  ستظهر هنا دوراتك ومساراتك التعليمية وأنشطتك عند توفرها.
                </p>
              </div>

              <div className="mt-6">
                <p className="mb-3 text-xs text-white/40">صلاحيات الحساب</p>
                <div className="flex flex-wrap gap-2">
                  {user.permissions.length > 0 ? (
                    user.permissions.map((permission) => (
                      <span
                        key={permission}
                        className="rounded-lg border border-[#35c9b8]/20 bg-[#35c9b8]/10 px-3 py-2 text-xs text-[#72e5d8]"
                      >
                        {permission}
                      </span>
                    ))
                  ) : (
                    <span className="text-sm text-white/40">لا توجد صلاحيات مسجلة</span>
                  )}
                </div>
              </div>
            </div>
          </div>
        </section>
      </div>
    </main>
  );
}







