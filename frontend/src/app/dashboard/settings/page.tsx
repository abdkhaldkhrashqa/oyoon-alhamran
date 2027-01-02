"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { supabase } from "@/lib/supabase";
import { getMyProfile, updateMyDisplayName } from "@/lib/api";

type Section = "profile" | "preferences" | "security";

export default function SettingsPage() {
  const [activeSection, setActiveSection] = useState<Section>("profile");
  const [language, setLanguage] = useState("ar");
  const [timezone, setTimezone] = useState("Asia/Amman");
  const [notifications, setNotifications] = useState(true);
  const [displayName, setDisplayName] = useState("");
  const [savingName, setSavingName] = useState(false);
  const [nameMessage, setNameMessage] = useState("");

  useEffect(() => {
    let active = true;
    async function loadProfile() {
      const { data } = await supabase.auth.getSession();
      if (!data.session) return;
      try {
        const profile = await getMyProfile(data.session.access_token);
        if (active) setDisplayName(profile?.profile?.display_name ?? "");
      } catch {
        if (active) setNameMessage("تعذر تحميل الاسم.");
      }
    }
    void loadProfile();
    return () => { active = false; };
  }, []);

  async function saveDisplayName() {
    const name = displayName.trim();
    if (!name) {
      setNameMessage("يرجى إدخال الاسم.");
      return;
    }
    setSavingName(true);
    setNameMessage("");
    try {
      const { data } = await supabase.auth.getSession();
      if (!data.session) throw new Error("انتهت جلسة الدخول.");
      await updateMyDisplayName(data.session.access_token, name);
      setDisplayName(name);
      setNameMessage("تم حفظ الاسم بنجاح.");
    } catch {
      setNameMessage("تعذر حفظ الاسم. حاول مرة أخرى.");
    } finally {
      setSavingName(false);
    }
  }

  const sections: { id: Section; label: string; icon: string }[] = [
    { id: "profile", label: "المعلومات الشخصية", icon: "◉" },
    { id: "preferences", label: "التفضيلات", icon: "⚙" },
    { id: "security", label: "الأمان والحساب", icon: "◇" },
  ];

  return (
    <main dir="rtl" className="min-h-screen bg-[#080e19] text-[#f3f1e9]">
      <header className="border-b border-white/10 bg-[#101a29]/90">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-5 py-5">
          <Link href="/dashboard" className="text-2xl font-bold tracking-widest text-[#53dfd0]">
            OYOON
          </Link>
          <Link
            href="/dashboard"
            className="rounded-xl border border-white/10 px-4 py-2 text-sm text-white/65 transition hover:border-[#53dfd0]/40 hover:text-[#53dfd0]"
          >
            العودة للوحة الطالب
          </Link>
        </div>
      </header>

      <div className="mx-auto max-w-7xl space-y-8 px-5 py-10">
        <section>
          <p className="text-xs tracking-[0.2em] text-[#53dfd0]">ACCOUNT SETTINGS</p>
          <h1 className="mt-3 text-3xl font-bold">إعدادات الحساب</h1>
          <p className="mt-3 text-sm leading-7 text-white/50">
            تحكم في معلوماتك الشخصية وتفضيلات تجربتك التعليمية.
          </p>
        </section>

        <section className="grid gap-6 lg:grid-cols-[260px_minmax(0,1fr)]">
          <aside className="h-fit rounded-2xl border border-white/10 bg-[#101a29] p-3">
            <p className="px-3 py-3 text-xs text-white/35">إعدادات الحساب</p>
            <nav className="space-y-2">
              {sections.map((section) => (
                <button
                  key={section.id}
                  type="button"
                  onClick={() => setActiveSection(section.id)}
                  className={`flex w-full items-center gap-3 rounded-xl px-4 py-3 text-right text-sm transition ${
                    activeSection === section.id
                      ? "bg-[#53dfd0]/10 text-[#53dfd0]"
                      : "text-white/60 hover:bg-white/5 hover:text-white"
                  }`}
                >
                  <span>{section.icon}</span>
                  {section.label}
                </button>
              ))}
            </nav>

            <div className="my-4 border-t border-white/10" />

            <Link
              href="/dashboard/academic"
              className="block rounded-xl px-4 py-3 text-sm text-white/60 transition hover:bg-white/5 hover:text-[#53dfd0]"
            >
              ◫ الملف الأكاديمي
            </Link>
            <Link
              href="/dashboard/progress"
              className="mt-1 block rounded-xl px-4 py-3 text-sm text-white/60 transition hover:bg-white/5 hover:text-[#53dfd0]"
            >
              🏆 التقدم والإنجازات
            </Link>
          </aside>

          <div className="min-w-0 space-y-5">
            {activeSection === "profile" && (
              <section className="rounded-2xl border border-white/10 bg-[#101a29] p-6 md:p-8">
                <h2 className="text-xl font-bold">المعلومات الشخصية</h2>
                <p className="mt-2 text-sm text-white/45">
                  راجع معلومات حسابك وملفك الشخصي.
                </p>

                <div className="mt-6 rounded-xl border border-white/10 p-5">
                  <label htmlFor="displayName" className="mb-3 block text-sm font-semibold">
                    الاسم الذي يظهر في حسابك
                  </label>
                  <input
                    id="displayName"
                    value={displayName}
                    onChange={(event) => setDisplayName(event.target.value)}
                    maxLength={100}
                    placeholder="أدخل اسمك"
                    className="w-full rounded-xl border border-white/10 bg-[#080e19] px-4 py-3 text-sm outline-none focus:border-[#53dfd0]/50"
                  />
                  <button
                    type="button"
                    onClick={saveDisplayName}
                    disabled={savingName}
                    className="mt-4 rounded-xl bg-[#53dfd0] px-6 py-3 text-sm font-bold text-[#080e19] transition hover:brightness-110 disabled:opacity-50"
                  >
                    {savingName ? "جارٍ الحفظ..." : "حفظ الاسم"}
                  </button>
                  {nameMessage && (
                    <p role="status" className="mt-3 text-sm text-[#53dfd0]">
                      {nameMessage}
                    </p>
                  )}
                </div>
                <div className="mt-8 rounded-xl border border-dashed border-white/15 p-6 text-center">
                  <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-full border border-[#53dfd0]/20 bg-[#53dfd0]/10 text-2xl text-[#53dfd0]">
                    ◉
                  </div>
                  <p className="mt-3 font-semibold">بيانات الملف الشخصي</p>
                  <p className="mt-2 text-sm text-white/40">
                    ستظهر معلوماتك الشخصية بعد تحميلها من حسابك.
                  </p>
                </div>

                <Link
                  href="/dashboard/academic"
                  className="mt-5 flex items-center justify-between rounded-xl border border-white/10 p-4 transition hover:border-[#53dfd0]/30"
                >
                  <div>
                    <p className="text-sm font-semibold">الملف الأكاديمي</p>
                    <p className="mt-1 text-xs text-white/40">
                      إدارة الصف والمادة والمسار الدراسي.
                    </p>
                  </div>
                  <span className="text-[#53dfd0]">←</span>
                </Link>
              </section>
            )}

            {activeSection === "preferences" && (
              <section className="rounded-2xl border border-white/10 bg-[#101a29] p-6 md:p-8">
                <h2 className="text-xl font-bold">التفضيلات</h2>
                <p className="mt-2 text-sm text-white/45">
                  خصص طريقة عرض المنصة وتجربتك التعليمية.
                </p>

                <div className="mt-8 space-y-6">
                  <div>
                    <label htmlFor="language" className="mb-3 block text-sm font-semibold">
                      لغة واجهة المنصة
                    </label>
                    <select
                      id="language"
                      value={language}
                      onChange={(event) => setLanguage(event.target.value)}
                      className="w-full rounded-xl border border-white/10 bg-[#080e19] px-4 py-3 text-sm outline-none focus:border-[#53dfd0]/50"
                    >
                      <option value="ar">العربية</option>
                      <option value="en">English</option>
                    </select>
                    <p className="mt-2 text-xs text-white/35">
                      هذا اختيار محلي للواجهة التجريبية، ولا يغير لغة المنصة حالياً.
                    </p>
                  </div>

                  <div>
                    <label htmlFor="timezone" className="mb-3 block text-sm font-semibold">
                      المنطقة الزمنية
                    </label>
                    <select
                      id="timezone"
                      value={timezone}
                      onChange={(event) => setTimezone(event.target.value)}
                      className="w-full rounded-xl border border-white/10 bg-[#080e19] px-4 py-3 text-sm outline-none focus:border-[#53dfd0]/50"
                    >
                      <option value="Asia/Amman">عمّان</option>
                      <option value="Asia/Riyadh">الرياض</option>
                      <option value="Asia/Dubai">دبي</option>
                      <option value="Europe/London">لندن</option>
                      <option value="UTC">UTC</option>
                    </select>
                  </div>

                  <div className="flex items-center justify-between gap-4 rounded-xl border border-white/10 p-4">
                    <div>
                      <p className="text-sm font-semibold">الإشعارات</p>
                      <p className="mt-1 text-xs text-white/40">
                        تفضيل استقبال الإشعارات التعليمية.
                      </p>
                    </div>
                    <button
                      type="button"
                      role="switch"
                      aria-checked={notifications}
                      onClick={() => setNotifications(!notifications)}
                      className={`relative h-7 w-12 shrink-0 rounded-full transition ${
                        notifications ? "bg-[#53dfd0]" : "bg-white/15"
                      }`}
                    >
                      <span
                        className={`absolute top-1 h-5 w-5 rounded-full bg-[#080e19] transition-all ${
                          notifications ? "right-1" : "right-6"
                        }`}
                      />
                    </button>
                  </div>
                </div>
              </section>
            )}

            {activeSection === "security" && (
              <section className="rounded-2xl border border-white/10 bg-[#101a29] p-6 md:p-8">
                <h2 className="text-xl font-bold">الأمان والحساب</h2>
                <p className="mt-2 text-sm text-white/45">
                  معلومات وإجراءات مرتبطة بحماية حسابك.
                </p>

                <div className="mt-8 space-y-4">
                  <div className="rounded-xl border border-white/10 p-5">
                    <p className="font-semibold">كلمة المرور</p>
                    <p className="mt-2 text-sm leading-6 text-white/45">
                      إدارة كلمة المرور تتم عبر نظام المصادقة المرتبط بحسابك.
                    </p>
                    <Link
                      href="/login"
                      className="mt-4 inline-block text-sm text-[#53dfd0] hover:underline"
                    >
                      الانتقال إلى تسجيل الدخول
                    </Link>
                  </div>

                  <div className="rounded-xl border border-white/10 p-5">
                    <p className="font-semibold">حالة الحساب</p>
                    <p className="mt-2 text-sm text-white/45">
                      ستظهر حالة حسابك الفعلية بعد ربط بيانات الحساب.
                    </p>
                    <span className="mt-3 inline-flex rounded-full bg-[#d6b77a]/10 px-3 py-1 text-xs text-[#d6b77a]">
                      لم يتم تحميل الحالة
                    </span>
                  </div>

                  <div className="rounded-xl border border-red-400/15 bg-red-400/[0.035] p-5">
                    <p className="font-semibold text-red-300">حذف الحساب</p>
                    <p className="mt-2 text-sm leading-6 text-white/45">
                      ستتوفر إجراءات إدارة الحساب وطلب الحذف بعد ربطها بخدمات الحساب والتحقق من هوية المستخدم.
                    </p>
                    <span className="mt-3 inline-block text-xs text-white/30">
                      غير متاح في هذه المرحلة
                    </span>
                  </div>
                </div>
              </section>
            )}

            <div className="rounded-xl border border-[#d6b77a]/15 bg-[#d6b77a]/[0.045] p-4">
              <p className="text-sm font-semibold text-[#d6b77a]">ملاحظة</p>
              <p className="mt-2 text-xs leading-6 text-white/45">
                هذه واجهة إعدادات أولية. التغييرات الحالية محلية داخل الصفحة ولا تُحفظ في الحساب بعد.
              </p>
            </div>
          </div>
        </section>
      </div>
    </main>
  );
}




