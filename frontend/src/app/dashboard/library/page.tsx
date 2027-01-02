"use client";

import { useMemo, useState } from "react";
import Link from "next/link";

type ResourceType = "all" | "book" | "summary" | "worksheet" | "video";

type Resource = {
  id: number;
  title: string;
  subject: string;
  grade: string;
  type: Exclude<ResourceType, "all">;
  description: string;
  available: boolean;
};

const resources: Resource[] = [
  {
    id: 1,
    title: "دليل الرياضيات",
    subject: "الرياضيات",
    grade: "الصف العاشر",
    type: "book",
    description: "مرجع دراسي لتنظيم المفاهيم والقواعد الرياضية.",
    available: true,
  },
  {
    id: 2,
    title: "ملخص أساسيات الفيزياء",
    subject: "الفيزياء",
    grade: "الصف العاشر",
    type: "summary",
    description: "مراجعة مركزة للمفاهيم الأساسية والقوانين.",
    available: true,
  },
  {
    id: 3,
    title: "تدريبات اللغة الإنجليزية",
    subject: "اللغة الإنجليزية",
    grade: "الصف العاشر",
    type: "worksheet",
    description: "مجموعة تدريبات للممارسة والمراجعة.",
    available: true,
  },
  {
    id: 4,
    title: "مقدمة في الكيمياء",
    subject: "الكيمياء",
    grade: "الصف الحادي عشر",
    type: "video",
    description: "محتوى تعليمي مرئي للتعرف على المفاهيم الأساسية.",
    available: false,
  },
  {
    id: 5,
    title: "مراجعة قواعد اللغة العربية",
    subject: "اللغة العربية",
    grade: "الصف العاشر",
    type: "summary",
    description: "ملخص للمفاهيم والقواعد اللغوية الأساسية.",
    available: true,
  },
  {
    id: 6,
    title: "تطبيقات في الأحياء",
    subject: "الأحياء",
    grade: "الصف الحادي عشر",
    type: "worksheet",
    description: "تدريبات للمراجعة وتعزيز الفهم.",
    available: false,
  },
];

const typeLabels: Record<ResourceType, string> = {
  all: "جميع الأنواع",
  book: "كتب",
  summary: "ملخصات",
  worksheet: "أوراق عمل",
  video: "فيديوهات",
};

const typeIcons: Record<Resource["type"], string> = {
  book: "▤",
  summary: "▧",
  worksheet: "▦",
  video: "▷",
};

export default function LibraryPage() {
  const [search, setSearch] = useState("");
  const [subject, setSubject] = useState("الكل");
  const [type, setType] = useState<ResourceType>("all");

  const subjects = ["الكل", ...new Set(resources.map((item) => item.subject))];

  const filteredResources = useMemo(() => {
    const query = search.trim().toLowerCase();

    return resources.filter((item) => {
      const matchesSearch =
        !query ||
        item.title.toLowerCase().includes(query) ||
        item.subject.toLowerCase().includes(query) ||
        item.description.toLowerCase().includes(query);

      const matchesSubject = subject === "الكل" || item.subject === subject;
      const matchesType = type === "all" || item.type === type;

      return matchesSearch && matchesSubject && matchesType;
    });
  }, [search, subject, type]);

  return (
    <main dir="rtl" className="min-h-screen bg-[#080e19] text-[#f3f1e9]">
      <header className="border-b border-white/10 bg-[#101a29]/90">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-5 py-5">
          <Link href="/dashboard" className="text-2xl font-bold tracking-widest text-[#53dfd0]">
            OYOON
          </Link>
          <Link
            href="/dashboard"
            className="rounded-xl border border-white/10 px-4 py-2 text-sm text-white/70 transition hover:border-[#53dfd0]/40 hover:text-[#53dfd0]"
          >
            العودة للوحة الطالب
          </Link>
        </div>
      </header>

      <div className="mx-auto max-w-7xl space-y-8 px-5 py-10">
        <section className="relative overflow-hidden rounded-3xl border border-white/10 bg-gradient-to-l from-[#153b49] via-[#102b3d] to-[#101a29] p-8 md:p-12">
          <div className="relative z-10 max-w-2xl">
            <p className="mb-4 text-xs font-semibold tracking-[0.2em] text-[#53dfd0]">
              OYOON KNOWLEDGE LIBRARY
            </p>
            <h1 className="text-3xl font-bold leading-relaxed md:text-4xl">
              مكتبتك المعرفية، <span className="text-[#53dfd0]">في مكان واحد</span>
            </h1>
            <p className="mt-4 max-w-xl text-sm leading-8 text-white/60 md:text-base">
              اكتشف الكتب والملخصات وأوراق العمل، ونظّم مصادر تعلمك في مساحة واحدة.
            </p>
          </div>
          <div className="pointer-events-none absolute -left-16 -top-24 h-72 w-72 rounded-full bg-[#53dfd0]/10 blur-3xl" />
          <div className="pointer-events-none absolute bottom-0 right-1/2 h-40 w-40 rounded-full bg-[#d6b77a]/10 blur-3xl" />
        </section>

        <section className="grid gap-4 sm:grid-cols-3">
          <div className="rounded-2xl border border-white/10 bg-[#101a29] p-5">
            <p className="text-sm text-white/45">المصادر المعروضة</p>
            <p className="mt-3 text-3xl font-bold text-[#53dfd0]">{resources.length}</p>
          </div>
          <div className="rounded-2xl border border-white/10 bg-[#101a29] p-5">
            <p className="text-sm text-white/45">المواد الدراسية</p>
            <p className="mt-3 text-3xl font-bold">{subjects.length - 1}</p>
          </div>
          <div className="rounded-2xl border border-white/10 bg-[#101a29] p-5">
            <p className="text-sm text-white/45">المصادر المتاحة للعرض</p>
            <p className="mt-3 text-3xl font-bold text-[#d6b77a]">
              {resources.filter((item) => item.available).length}
            </p>
          </div>
        </section>

        <section className="space-y-5">
          <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-end">
            <div>
              <p className="text-xs tracking-widest text-[#53dfd0]">EXPLORE RESOURCES</p>
              <h2 className="mt-2 text-2xl font-bold">استكشف المكتبة</h2>
            </div>
            <p className="text-sm text-white/45">
              {filteredResources.length} نتيجة
            </p>
          </div>

          <div className="grid gap-4 rounded-2xl border border-white/10 bg-[#101a29] p-5 md:grid-cols-[1fr_220px]">
            <input
              type="search"
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              placeholder="ابحث عن كتاب أو مادة أو موضوع..."
              className="w-full rounded-xl border border-white/10 bg-[#080e19] px-4 py-3 text-sm outline-none transition placeholder:text-white/30 focus:border-[#53dfd0]/60"
            />

            <select
              value={subject}
              onChange={(event) => setSubject(event.target.value)}
              className="rounded-xl border border-white/10 bg-[#080e19] px-4 py-3 text-sm outline-none focus:border-[#53dfd0]/60"
            >
              {subjects.map((item) => (
                <option key={item} value={item}>{item === "الكل" ? "جميع المواد" : item}</option>
              ))}
            </select>
          </div>

          <div className="flex flex-wrap gap-2">
            {(Object.keys(typeLabels) as ResourceType[]).map((item) => (
              <button
                key={item}
                type="button"
                onClick={() => setType(item)}
                className={`rounded-full border px-4 py-2 text-sm transition ${
                  type === item
                    ? "border-[#53dfd0]/50 bg-[#53dfd0]/10 text-[#53dfd0]"
                    : "border-white/10 bg-[#101a29] text-white/55 hover:border-white/25 hover:text-white"
                }`}
              >
                {typeLabels[item]}
              </button>
            ))}
          </div>
        </section>

        <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
          {filteredResources.map((resource) => (
            <article
              key={resource.id}
              className="group flex flex-col rounded-2xl border border-white/10 bg-[#101a29] p-6 transition duration-200 hover:-translate-y-1 hover:border-[#53dfd0]/35 hover:shadow-[0_12px_35px_rgba(83,223,208,0.06)]"
            >
              <div className="flex items-start justify-between gap-3">
                <span className="flex h-12 w-12 items-center justify-center rounded-xl border border-[#53dfd0]/15 bg-[#53dfd0]/10 text-2xl text-[#53dfd0]">
                  {typeIcons[resource.type]}
                </span>
                <span className={`rounded-full px-3 py-1 text-xs ${
                  resource.available
                    ? "bg-[#53dfd0]/10 text-[#53dfd0]"
                    : "bg-[#d6b77a]/10 text-[#d6b77a]"
                }`}>
                  {resource.available ? "متاح" : "قريباً"}
                </span>
              </div>

              <div className="mt-6 flex-1">
                <p className="text-xs text-[#53dfd0]/75">{resource.subject} · {resource.grade}</p>
                <h3 className="mt-2 text-lg font-bold transition group-hover:text-[#53dfd0]">
                  {resource.title}
                </h3>
                <p className="mt-3 text-sm leading-7 text-white/50">
                  {resource.description}
                </p>
              </div>

              <div className="mt-6 flex items-center justify-between border-t border-white/10 pt-4">
                <span className="text-xs text-white/40">{typeLabels[resource.type]}</span>
                <button
                  type="button"
                  disabled={!resource.available}
                  className="rounded-lg bg-[#53dfd0]/10 px-4 py-2 text-xs font-semibold text-[#53dfd0] transition hover:bg-[#53dfd0]/20 disabled:cursor-not-allowed disabled:opacity-40"
                >
                  {resource.available ? "فتح المصدر ←" : "غير متاح حالياً"}
                </button>
              </div>
            </article>
          ))}

          {filteredResources.length === 0 && (
            <div className="rounded-2xl border border-dashed border-white/15 p-10 text-center sm:col-span-2 xl:col-span-3">
              <p className="text-lg font-semibold">لم نعثر على مصادر مطابقة</p>
              <p className="mt-2 text-sm text-white/45">جرّب تغيير كلمات البحث أو خيارات التصفية.</p>
              <button
                type="button"
                onClick={() => { setSearch(""); setSubject("الكل"); setType("all"); }}
                className="mt-5 rounded-xl border border-[#53dfd0]/30 px-5 py-2 text-sm text-[#53dfd0] hover:bg-[#53dfd0]/10"
              >
                إعادة ضبط البحث
              </button>
            </div>
          )}
        </section>

        <section className="flex flex-col justify-between gap-5 rounded-2xl border border-[#d6b77a]/20 bg-[#d6b77a]/[0.045] p-6 sm:flex-row sm:items-center">
          <div>
            <h2 className="font-bold text-[#d6b77a]">لديك ملف دراسي خاص؟</h2>
            <p className="mt-2 text-sm leading-7 text-white/55">
              مساحة ملفاتك تتيح لك تنظيم ملفات PDF والعودة إليها أثناء الدراسة.
            </p>
          </div>
          <Link
            href="/dashboard/study"
            className="inline-flex shrink-0 items-center justify-center rounded-xl border border-[#d6b77a]/30 px-5 py-3 text-sm text-[#d6b77a] transition hover:bg-[#d6b77a]/10"
          >
            الانتقال لمساحة الدراسة ←
          </Link>
        </section>

        <p className="text-center text-xs text-white/30">
          بيانات المكتبة الحالية تجريبية، وسيتم ربط المصادر الفعلية لاحقاً.
        </p>
      </div>
    </main>
  );
}
