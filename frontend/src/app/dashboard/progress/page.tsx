"use client";

import Link from "next/link";

type Achievement = {
  id: number;
  icon: string;
  title: string;
  description: string;
  progress: number;
  target: number;
  unlocked: boolean;
};

const achievements: Achievement[] = [
  {
    id: 1,
    icon: "🚀",
    title: "بداية الرحلة",
    description: "أكمل إعداد ملفك الأكاديمي.",
    progress: 1,
    target: 1,
    unlocked: true,
  },
  {
    id: 2,
    icon: "📚",
    title: "محب المعرفة",
    description: "استكشف 10 مصادر تعليمية.",
    progress: 6,
    target: 10,
    unlocked: false,
  },
  {
    id: 3,
    icon: "🎯",
    title: "صائد الأهداف",
    description: "أكمل 5 جلسات دراسية.",
    progress: 2,
    target: 5,
    unlocked: false,
  },
  {
    id: 4,
    icon: "💡",
    title: "فضولي دائماً",
    description: "اطرح 10 أسئلة تعليمية.",
    progress: 4,
    target: 10,
    unlocked: false,
  },
  {
    id: 5,
    icon: "🔥",
    title: "الاستمرارية",
    description: "حافظ على نشاطك 7 أيام.",
    progress: 3,
    target: 7,
    unlocked: false,
  },
  {
    id: 6,
    icon: "🏆",
    title: "إنجاز مميز",
    description: "اجمع 1000 نقطة.",
    progress: 420,
    target: 1000,
    unlocked: false,
  },
];

const weeklyActivity = [
  { day: "السبت", value: 45 },
  { day: "الأحد", value: 75 },
  { day: "الاثنين", value: 35 },
  { day: "الثلاثاء", value: 90 },
  { day: "الأربعاء", value: 60 },
  { day: "الخميس", value: 25 },
  { day: "الجمعة", value: 50 },
];

export default function ProgressPage() {
  const points = 420;
  const level = 3;
  const nextLevelPoints = 600;
  const levelProgress = (points / nextLevelPoints) * 100;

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
        <section className="relative overflow-hidden rounded-3xl border border-white/10 bg-gradient-to-l from-[#153b49] via-[#102b3d] to-[#101a29] p-8 md:p-12">
          <div className="relative z-10 max-w-2xl">
            <p className="text-xs font-semibold tracking-[0.2em] text-[#53dfd0]">
              YOUR LEARNING JOURNEY
            </p>
            <h1 className="mt-4 text-3xl font-bold md:text-4xl">
              كل خطوة تقرّبك من <span className="text-[#53dfd0]">هدفك</span>
            </h1>
            <p className="mt-4 text-sm leading-8 text-white/60 md:text-base">
              تابع إنجازاتك، اكتشف تطورك، واحتفل بكل تقدم تحققه في رحلتك التعليمية.
            </p>
          </div>
          <div className="pointer-events-none absolute -left-16 -top-24 h-72 w-72 rounded-full bg-[#53dfd0]/10 blur-3xl" />
        </section>

        <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          <div className="rounded-2xl border border-white/10 bg-[#101a29] p-6">
            <p className="text-sm text-white/45">رصيد النقاط</p>
            <p className="mt-3 text-3xl font-bold text-[#53dfd0]">{points.toLocaleString("en-US")}</p>
            <p className="mt-2 text-xs text-white/35">نقطة تجريبية</p>
          </div>
          <div className="rounded-2xl border border-white/10 bg-[#101a29] p-6">
            <p className="text-sm text-white/45">المستوى الحالي</p>
            <p className="mt-3 text-3xl font-bold text-[#d6b77a]">{level}</p>
            <p className="mt-2 text-xs text-white/35">مستوى تجريبي</p>
          </div>
          <div className="rounded-2xl border border-white/10 bg-[#101a29] p-6">
            <p className="text-sm text-white/45">إنجازات مفتوحة</p>
            <p className="mt-3 text-3xl font-bold">1 / {achievements.length}</p>
            <p className="mt-2 text-xs text-white/35">إنجازات تجريبية</p>
          </div>
          <div className="rounded-2xl border border-white/10 bg-[#101a29] p-6">
            <p className="text-sm text-white/45">أيام النشاط المتتالية</p>
            <p className="mt-3 text-3xl font-bold text-[#53dfd0]">3</p>
            <p className="mt-2 text-xs text-white/35">بيانات تجريبية</p>
          </div>
        </section>

        <section className="grid gap-5 lg:grid-cols-[1fr_1fr]">
          <div className="rounded-2xl border border-white/10 bg-[#101a29] p-6">
            <div className="flex items-center justify-between gap-3">
              <div>
                <p className="text-xs tracking-widest text-[#53dfd0]">CURRENT LEVEL</p>
                <h2 className="mt-2 text-xl font-bold">رحلتك نحو المستوى التالي</h2>
              </div>
              <span className="flex h-14 w-14 items-center justify-center rounded-2xl border border-[#d6b77a]/20 bg-[#d6b77a]/10 text-2xl text-[#d6b77a]">
                ★
              </span>
            </div>

            <div className="mt-8 flex items-end justify-between">
              <div>
                <p className="text-4xl font-bold text-[#d6b77a]">{points}</p>
                <p className="mt-1 text-xs text-white/40">نقطة حالية</p>
              </div>
              <p className="text-sm text-white/45">
                الهدف: {nextLevelPoints.toLocaleString("en-US")} نقطة
              </p>
            </div>

            <div className="mt-5 h-3 overflow-hidden rounded-full bg-white/10">
              <div
                className="h-full rounded-full bg-gradient-to-l from-[#53dfd0] to-[#d6b77a] transition-all duration-500"
                style={{ width: `${levelProgress}%` }}
              />
            </div>
            <p className="mt-3 text-xs text-white/40">
              تحتاج إلى {nextLevelPoints - points} نقطة للوصول إلى المستوى التالي.
            </p>
          </div>

          <div className="rounded-2xl border border-white/10 bg-[#101a29] p-6">
            <div>
              <p className="text-xs tracking-widest text-[#53dfd0]">WEEKLY ACTIVITY</p>
              <h2 className="mt-2 text-xl font-bold">نشاطك خلال الأسبوع</h2>
              <p className="mt-2 text-xs text-white/40">مؤشر نشاط تجريبي وليس سجلاً فعلياً.</p>
            </div>

            <div className="mt-8 flex h-40 items-end justify-between gap-3">
              {weeklyActivity.map((item) => (
                <div key={item.day} className="flex h-full flex-1 flex-col items-center justify-end gap-3">
                  <div className="flex h-full w-full items-end justify-center">
                    <div
                      className="w-full max-w-9 rounded-t-lg bg-gradient-to-t from-[#167c79] to-[#53dfd0] transition-all duration-300 hover:opacity-75"
                      style={{ height: `${item.value}%` }}
                    />
                  </div>
                  <span className="text-[10px] text-white/40">{item.day}</span>
                </div>
              ))}
            </div>
          </div>
        </section>

        <section className="space-y-5">
          <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-end">
            <div>
              <p className="text-xs tracking-widest text-[#53dfd0]">YOUR ACHIEVEMENTS</p>
              <h2 className="mt-2 text-2xl font-bold">الإنجازات والشارات</h2>
              <p className="mt-2 text-sm text-white/45">
                كل إنجاز هو خطوة جديدة في رحلتك.
              </p>
            </div>
            <span className="text-sm text-white/40">
              {achievements.filter((item) => item.unlocked).length} من {achievements.length} إنجازات
            </span>
          </div>

          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
            {achievements.map((item) => {
              const percentage = Math.min((item.progress / item.target) * 100, 100);

              return (
                <article
                  key={item.id}
                  className={`rounded-2xl border bg-[#101a29] p-6 transition duration-200 hover:-translate-y-1 ${
                    item.unlocked
                      ? "border-[#d6b77a]/30"
                      : "border-white/10"
                  }`}
                >
                  <div className="flex items-start justify-between gap-3">
                    <span className={`flex h-14 w-14 items-center justify-center rounded-2xl text-2xl ${
                      item.unlocked
                        ? "bg-[#d6b77a]/10"
                        : "bg-white/5 grayscale opacity-60"
                    }`}>
                      {item.icon}
                    </span>
                    <span className={`rounded-full px-3 py-1 text-xs ${
                      item.unlocked
                        ? "bg-[#d6b77a]/10 text-[#d6b77a]"
                        : "bg-white/5 text-white/40"
                    }`}>
                      {item.unlocked ? "تم الإنجاز" : "قيد التقدم"}
                    </span>
                  </div>

                  <h3 className="mt-5 font-bold">{item.title}</h3>
                  <p className="mt-2 min-h-12 text-sm leading-6 text-white/45">
                    {item.description}
                  </p>

                  <div className="mt-5 flex items-center justify-between text-xs text-white/45">
                    <span>التقدم</span>
                    <span>{item.progress} / {item.target}</span>
                  </div>
                  <div className="mt-3 h-2 overflow-hidden rounded-full bg-white/10">
                    <div
                      className="h-full rounded-full bg-[#53dfd0] transition-all duration-500"
                      style={{ width: `${percentage}%` }}
                    />
                  </div>
                </article>
              );
            })}
          </div>
        </section>

        <section className="flex flex-col justify-between gap-5 rounded-2xl border border-[#53dfd0]/15 bg-[#53dfd0]/[0.045] p-6 sm:flex-row sm:items-center">
          <div>
            <h2 className="font-bold text-[#53dfd0]">واصل رحلة التعلم</h2>
            <p className="mt-2 text-sm leading-7 text-white/50">
              خصص وقتاً للدراسة، واستكشف مصادر جديدة، واطرح أسئلتك.
            </p>
          </div>
          <div className="flex flex-wrap gap-3">
            <Link
              href="/dashboard/study"
              className="rounded-xl bg-[#53dfd0] px-5 py-3 text-sm font-bold text-[#080e19] transition hover:bg-[#72eee0]"
            >
              مساحة الدراسة
            </Link>
            <Link
              href="/dashboard/learning"
              className="rounded-xl border border-white/15 px-5 py-3 text-sm text-white/70 transition hover:border-[#53dfd0]/40 hover:text-[#53dfd0]"
            >
              مساحة التعلم
            </Link>
          </div>
        </section>

        <p className="pb-3 text-center text-xs text-white/30">
          جميع الأرقام والإنجازات في هذه الصفحة تجريبية، وسيتم ربطها ببيانات الطالب الفعلية لاحقاً.
        </p>
      </div>
    </main>
  );
}
