"use client";

import Link from "next/link";
import { useState } from "react";

const stats = [
  { label: "الأسئلة المستلمة", value: "24", detail: "+8 هذا الأسبوع", icon: "✉" },
  { label: "الإجابات المقدمة", value: "18", detail: "75% معدل الإجابة", icon: "✓" },
  { label: "متوسط التقييم", value: "4.8", detail: "من 5.0", icon: "★" },
  { label: "النقاط المكتسبة", value: "860", detail: "المستوى الرابع", icon: "✦" },
];

const questions = [
  { subject: "الرياضيات", title: "كيف أحل معادلة تربيعية باستخدام القانون العام؟", student: "طالب — الصف العاشر", time: "منذ 12 دقيقة", priority: "جديد" },
  { subject: "الفيزياء", title: "ما الفرق بين السرعة المتجهة والسرعة القياسية؟", student: "طالب — الصف التاسع", time: "منذ 35 دقيقة", priority: "بانتظار الإجابة" },
  { subject: "الرياضيات", title: "أحتاج شرحاً لمفهوم النهايات في التفاضل", student: "طالب — الصف الثاني عشر", time: "منذ ساعة", priority: "بانتظار الإجابة" },
];

const activities = [
  { title: "إجابة سؤال في الرياضيات", time: "اليوم، 10:30 ص", points: "+20" },
  { title: "إكمال جلسة تعليمية", time: "أمس، 04:15 م", points: "+35" },
  { title: "الحصول على تقييم ممتاز", time: "أمس، 11:20 ص", points: "+15" },
];

const navItems = [
  { label: "الرئيسية", href: "/teacher/dashboard", icon: "⌂" },
  { label: "أسئلة الطلاب", href: "/teacher/questions", icon: "✉" },
  { label: "دروسي", href: "/teacher/lessons", icon: "▤" },
  { label: "الجلسات", href: "/teacher/sessions", icon: "◷" },
  { label: "الطلاب", href: "/teacher/students", icon: "♧" },
  { label: "الأداء والتقييم", href: "/teacher/performance", icon: "↗" },
  { label: "الملف الشخصي", href: "/teacher/profile", icon: "◎" },
];

export default function TeacherDashboardPage() {
  const [menuOpen, setMenuOpen] = useState(false);

  return (
    <main dir="rtl" className="min-h-screen bg-[#080e19] text-[#f3f1e9]">
      <style jsx global>{`
        .teacher-card {
          border: 1px solid rgba(176,204,218,.12);
          background: linear-gradient(145deg,rgba(20,34,53,.94),rgba(12,23,38,.94));
          transition: transform .2s ease,border-color .2s ease,background .2s ease;
        }
        .teacher-card:hover {
          transform: translateY(-3px);
          border-color: rgba(83,223,208,.35);
        }
        .teacher-nav-link {
          display:flex;align-items:center;gap:12px;padding:12px 14px;
          border-radius:12px;color:#9ba8b8;transition:background .2s,color .2s;
        }
        .teacher-nav-link:hover,.teacher-nav-active {
          color:#53dfd0;background:rgba(83,223,208,.09);
        }
        .teacher-progress {
          height:7px;border-radius:20px;background:rgba(255,255,255,.08);overflow:hidden;
        }
        .teacher-progress > span {
          display:block;height:100%;border-radius:20px;background:linear-gradient(90deg,#53dfd0,#d6b77a);
        }
        @media(prefers-reduced-motion:reduce) {
          .teacher-card,.teacher-nav-link {transition:none}
          .teacher-card:hover {transform:none}
        }
      `}</style>

      <div className="flex min-h-screen">
        {menuOpen && (
          <button
            aria-label="إغلاق القائمة"
            onClick={() => setMenuOpen(false)}
            className="fixed inset-0 z-30 bg-black/60 lg:hidden"
          />
        )}

        <aside className={`fixed inset-y-0 right-0 z-40 flex w-72 flex-col border-l border-white/10 bg-[#0b1524] p-5 transition-transform duration-200 lg:static lg:translate-x-0 ${menuOpen ? "translate-x-0" : "translate-x-full"}`}>
          <Link href="/" className="mb-9 flex items-center gap-3 px-2">
            <span className="flex h-11 w-11 items-center justify-center rounded-2xl bg-[#53dfd0] text-xl font-black text-[#071426]">O</span>
            <span>
              <span className="block text-xl font-bold tracking-widest text-[#53dfd0]">OYOON</span>
              <span className="text-xs text-white/45">مساحة المعلم</span>
            </span>
          </Link>

          <div className="mb-3 px-3 text-xs font-semibold text-white/35">القائمة الرئيسية</div>
          <nav className="space-y-1">
            {navItems.map((item, index) => (
              <Link
                key={item.href}
                href={item.href}
                onClick={() => setMenuOpen(false)}
                className={`teacher-nav-link ${index === 0 ? "teacher-nav-active" : ""}`}
              >
                <span className="w-6 text-center text-lg">{item.icon}</span>
                <span className="text-sm">{item.label}</span>
                {index === 1 && <span className="mr-auto rounded-full bg-[#d6b77a]/15 px-2 py-0.5 text-xs text-[#d6b77a]">3</span>}
              </Link>
            ))}
          </nav>

          <div className="mt-auto rounded-2xl border border-[#53dfd0]/15 bg-[#53dfd0]/5 p-4">
            <div className="mb-2 text-sm font-semibold text-[#53dfd0]">مساحة الإلهام</div>
            <p className="text-xs leading-6 text-white/50">كل إجابة تقدمها قد تصنع فرقاً في رحلة طالب.</p>
          </div>
          <Link href="/" className="mt-4 px-3 py-2 text-sm text-white/40 transition hover:text-white">العودة إلى الموقع ↗</Link>
        </aside>

        <section className="min-w-0 flex-1">
          <header className="sticky top-0 z-20 flex h-[76px] items-center justify-between border-b border-white/10 bg-[#080e19]/90 px-5 backdrop-blur-xl md:px-9">
            <div className="flex items-center gap-3">
              <button onClick={() => setMenuOpen(true)} aria-label="فتح القائمة" className="rounded-xl border border-white/10 px-3 py-2 text-lg lg:hidden">☰</button>
              <div>
                <p className="text-xs text-white/40">مساحة المعلم / الرئيسية</p>
                <h1 className="mt-1 text-lg font-semibold">لوحة التحكم</h1>
              </div>
            </div>
            <div className="flex items-center gap-3">
              <span className="hidden text-sm text-white/45 sm:block">مرحباً بعودتك</span>
              <div className="flex h-10 w-10 items-center justify-center rounded-full border border-[#53dfd0]/30 bg-[#53dfd0]/10 font-bold text-[#53dfd0]">م</div>
            </div>
          </header>

          <div className="mx-auto max-w-7xl space-y-7 p-5 md:p-9">
            <section className="relative overflow-hidden rounded-3xl border border-[#53dfd0]/20 bg-gradient-to-l from-[#123c42] via-[#102b39] to-[#142235] p-7 md:p-9">
              <div className="pointer-events-none absolute -left-12 -top-20 h-64 w-64 rounded-full bg-[#53dfd0]/10 blur-3xl" />
              <div className="relative max-w-2xl">
                <span className="rounded-full border border-[#53dfd0]/25 bg-[#53dfd0]/10 px-3 py-1.5 text-xs text-[#53dfd0]">رحلتك التعليمية مستمرة</span>
                <h2 className="mt-5 text-2xl font-bold leading-relaxed md:text-3xl">أهلاً بك في مساحة التأثير والإلهام.</h2>
                <p className="mt-3 max-w-xl text-sm leading-7 text-white/60">تابع أسئلة طلابك، وشارك معرفتك، وساعدهم على تحقيق تقدم حقيقي في رحلتهم التعليمية.</p>
                <Link href="/teacher/questions" className="mt-6 inline-flex items-center gap-2 rounded-xl bg-[#53dfd0] px-5 py-3 text-sm font-bold text-[#071426] transition hover:bg-[#78eee1]">استعرض أسئلة الطلاب <span>←</span></Link>
              </div>
            </section>

            <section>
              <div className="mb-4 flex items-center justify-between">
                <div>
                  <h2 className="text-lg font-bold">ملخص الأداء</h2>
                  <p className="mt-1 text-xs text-white/40">نظرة عامة على نشاطك التعليمي</p>
                </div>
                <span className="text-xs text-white/35">بيانات تجريبية</span>
              </div>
              <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
                {stats.map((stat) => (
                  <article key={stat.label} className="teacher-card rounded-2xl p-5">
                    <div className="flex items-center justify-between">
                      <span className="text-sm text-white/55">{stat.label}</span>
                      <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#53dfd0]/10 text-lg text-[#53dfd0]">{stat.icon}</span>
                    </div>
                    <div className="mt-5 text-3xl font-bold">{stat.value}</div>
                    <p className="mt-2 text-xs text-[#53dfd0]/75">{stat.detail}</p>
                  </article>
                ))}
              </div>
            </section>

            <div className="grid gap-6 xl:grid-cols-[1.5fr_1fr]">
              <section className="teacher-card rounded-2xl p-5 md:p-6">
                <div className="mb-5 flex items-center justify-between">
                  <div>
                    <h2 className="font-bold">أسئلة تنتظر مساهمتك</h2>
                    <p className="mt-1 text-xs text-white/40">أحدث الأسئلة الواردة من الطلاب</p>
                  </div>
                  <Link href="/teacher/questions" className="text-xs text-[#53dfd0] hover:text-white">عرض الكل ←</Link>
                </div>
                <div className="space-y-3">
                  {questions.map((question) => (
                    <article key={question.title} className="rounded-xl border border-white/[0.07] bg-black/10 p-4">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <span className="rounded-lg bg-[#53dfd0]/10 px-2.5 py-1 text-xs text-[#53dfd0]">{question.subject}</span>
                        <span className="text-[11px] text-[#d6b77a]">{question.priority}</span>
                      </div>
                      <h3 className="mt-3 text-sm font-semibold leading-6">{question.title}</h3>
                      <div className="mt-3 flex flex-wrap items-center justify-between gap-2 text-xs text-white/40">
                        <span>{question.student}</span>
                        <span>{question.time}</span>
                      </div>
                    </article>
                  ))}
                </div>
              </section>

              <div className="space-y-6">
                <section className="teacher-card rounded-2xl p-5">
                  <h2 className="font-bold">مستوى النشاط</h2>
                  <p className="mt-1 text-xs text-white/40">تقدمك نحو المستوى التالي</p>
                  <div className="mt-6 flex items-end justify-between">
                    <div><span className="text-3xl font-bold">860</span><span className="mr-2 text-xs text-white/40">نقطة</span></div>
                    <span className="text-xs text-[#53dfd0]">المستوى 4</span>
                  </div>
                  <div className="teacher-progress mt-4"><span style={{ width: "72%" }} /></div>
                  <p className="mt-3 text-xs text-white/40">تبقى 340 نقطة للوصول إلى المستوى التالي.</p>
                </section>

                <section className="teacher-card rounded-2xl p-5">
                  <div className="mb-5 flex items-center justify-between">
                    <h2 className="font-bold">آخر النشاطات</h2>
                    <span className="text-xs text-white/35">حديثاً</span>
                  </div>
                  <div className="space-y-5">
                    {activities.map((activity) => (
                      <div key={activity.title} className="flex items-start justify-between gap-3">
                        <div><p className="text-sm">{activity.title}</p><p className="mt-1 text-xs text-white/40">{activity.time}</p></div>
                        <span className="text-sm font-semibold text-[#53dfd0]">{activity.points}</span>
                      </div>
                    ))}
                  </div>
                </section>
              </div>
            </div>

            <footer className="border-t border-white/10 pt-5 text-center text-xs text-white/30">
              OYOON · Beyond Learning · بيانات العرض تجريبية
            </footer>
          </div>
        </section>
      </div>
    </main>
  );
}
