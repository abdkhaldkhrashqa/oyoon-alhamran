"use client";

import { useEffect, useState } from "react";
import Link from "next/link";

export default function StudyPage() {
  const [file, setFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState("");
  const [notes, setNotes] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
    };
  }, [previewUrl]);

  function handleFileChange(event: React.ChangeEvent<HTMLInputElement>) {
    const selected = event.target.files?.[0];

    if (!selected) return;

    if (
      selected.type !== "application/pdf" &&
      !selected.name.toLowerCase().endsWith(".pdf")
    ) {
      setError("يرجى اختيار ملف PDF فقط.");
      event.target.value = "";
      return;
    }

    setError("");
    setFile(selected);
    setPreviewUrl(URL.createObjectURL(selected));
  }

  return (
    <main dir="rtl" className="min-h-screen bg-[#080e19] text-[#f3f1e9]">
      <header className="border-b border-white/10 bg-[#101a29]/90">
        <div className="mx-auto flex max-w-[1500px] items-center justify-between px-5 py-5">
          <Link href="/dashboard" className="text-2xl font-bold tracking-widest text-[#53dfd0]">
            OYOON
          </Link>
          <div className="flex items-center gap-3">
            <Link
              href="/dashboard/library"
              className="hidden rounded-xl border border-white/10 px-4 py-2 text-sm text-white/60 transition hover:border-[#53dfd0]/40 hover:text-[#53dfd0] sm:block"
            >
              المكتبة التعليمية
            </Link>
            <Link
              href="/dashboard"
              className="rounded-xl border border-white/10 px-4 py-2 text-sm text-white/60 transition hover:border-[#53dfd0]/40 hover:text-[#53dfd0]"
            >
              لوحة الطالب
            </Link>
          </div>
        </div>
      </header>

      <div className="mx-auto max-w-[1500px] space-y-7 px-5 py-8">
        <section className="flex flex-col justify-between gap-5 md:flex-row md:items-end">
          <div>
            <p className="text-xs tracking-[0.2em] text-[#53dfd0]">OYOON STUDY SPACE</p>
            <h1 className="mt-3 text-3xl font-bold">مساحة الدراسة</h1>
            <p className="mt-3 text-sm leading-7 text-white/50">
              اقرأ ملفاتك، دوّن أفكارك، واستعد لتجربة تعلم أكثر تركيزاً.
            </p>
          </div>

          <label className="inline-flex cursor-pointer items-center justify-center gap-3 rounded-xl bg-[#53dfd0] px-6 py-3 font-bold text-[#080e19] transition hover:bg-[#72eee0]">
            <span className="text-xl">＋</span>
            اختيار ملف PDF
            <input
              type="file"
              accept=".pdf,application/pdf"
              onChange={handleFileChange}
              className="hidden"
            />
          </label>
        </section>

        {error && (
          <div role="alert" className="rounded-xl border border-red-400/20 bg-red-400/10 px-5 py-3 text-sm text-red-300">
            {error}
          </div>
        )}

        <section className="grid gap-5 xl:grid-cols-[minmax(0,1fr)_350px]">
          <div className="min-w-0 space-y-5">
            <div className="overflow-hidden rounded-2xl border border-white/10 bg-[#101a29]">
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-white/10 px-5 py-4">
                <div className="min-w-0">
                  <h2 className="font-bold">عارض المستندات</h2>
                  <p className="mt-1 truncate text-xs text-white/40">
                    {file ? file.name : "لم يتم اختيار ملف بعد"}
                  </p>
                </div>
                {file && (
                  <span className="rounded-lg bg-[#53dfd0]/10 px-3 py-2 text-xs text-[#53dfd0]">
                    {(file.size / (1024 * 1024)).toFixed(2)} MB
                  </span>
                )}
              </div>

              {previewUrl ? (
                <iframe
                  key={previewUrl}
                  src={previewUrl}
                  title="معاينة الملف الدراسي"
                  className="h-[650px] w-full bg-white"
                />
              ) : (
                <div className="flex min-h-[420px] flex-col items-center justify-center px-6 text-center">
                  <div className="flex h-20 w-20 items-center justify-center rounded-3xl border border-[#53dfd0]/20 bg-[#53dfd0]/10 text-4xl text-[#53dfd0]">
                    PDF
                  </div>
                  <h3 className="mt-6 text-lg font-bold">ابدأ جلسة دراستك</h3>
                  <p className="mt-3 max-w-sm text-sm leading-7 text-white/45">
                    اختر ملف PDF من جهازك لعرضه هنا والبدء في تدوين ملاحظاتك.
                  </p>
                </div>
              )}
            </div>

            <div className="rounded-2xl border border-white/10 bg-[#101a29] p-5">
              <div className="flex items-center justify-between gap-3">
                <div>
                  <h2 className="font-bold">ملاحظاتي الدراسية</h2>
                  <p className="mt-1 text-xs text-white/40">
                    سجّل الأفكار والقوانين والنقاط المهمة.
                  </p>
                </div>
                <span className="text-xl text-[#d6b77a]">✎</span>
              </div>

              <textarea
                value={notes}
                onChange={(event) => setNotes(event.target.value)}
                placeholder="اكتب ملاحظاتك هنا..."
                rows={9}
                className="mt-5 w-full resize-y rounded-xl border border-white/10 bg-[#080e19] p-4 text-sm leading-8 text-white outline-none transition placeholder:text-white/25 focus:border-[#53dfd0]/50"
              />

              <p className="mt-3 text-xs text-white/35">
                {notes.length} حرف · الملاحظات محلية حالياً ولا تُحفظ على الخادم.
              </p>
            </div>
          </div>

          <aside className="space-y-5">
            <div className="rounded-2xl border border-[#53dfd0]/15 bg-gradient-to-b from-[#12303a] to-[#101a29] p-6">
              <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-[#53dfd0]/10 text-2xl text-[#53dfd0]">
                ✧
              </div>
              <h2 className="mt-5 text-xl font-bold">المساعد الذكي</h2>
              <p className="mt-3 text-sm leading-7 text-white/55">
                مساعدك لفهم الدروس وتبسيط المفاهيم والإجابة عن الأسئلة أثناء الدراسة.
              </p>
              <div className="mt-6 rounded-xl border border-dashed border-[#53dfd0]/20 bg-black/10 p-4">
                <p className="text-sm font-semibold text-[#53dfd0]">قريباً</p>
                <p className="mt-2 text-xs leading-6 text-white/40">
                  سيتم تفعيل المحادثة وتحليل محتوى الملفات بعد ربط خدمات الذكاء الاصطناعي.
                </p>
              </div>
            </div>

            <div className="rounded-2xl border border-white/10 bg-[#101a29] p-6">
              <h2 className="font-bold">أدوات مساحة الدراسة</h2>
              <div className="mt-5 space-y-4">
                <div className="flex items-center gap-3">
                  <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-[#53dfd0]/10 text-[#53dfd0]">▤</span>
                  <div>
                    <p className="text-sm">قراءة ملفات PDF</p>
                    <p className="mt-1 text-xs text-white/35">معاينة من جهازك</p>
                  </div>
                </div>
                <div className="flex items-center gap-3">
                  <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-[#d6b77a]/10 text-[#d6b77a]">✎</span>
                  <div>
                    <p className="text-sm">تدوين الملاحظات</p>
                    <p className="mt-1 text-xs text-white/35">مساحة كتابة مستقلة</p>
                  </div>
                </div>
                <div className="flex items-center gap-3">
                  <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-[#53dfd0]/10 text-[#53dfd0]">✧</span>
                  <div>
                    <p className="text-sm">المساعد الذكي</p>
                    <p className="mt-1 text-xs text-white/35">قيد التجهيز</p>
                  </div>
                </div>
              </div>
            </div>

            <div className="rounded-2xl border border-white/10 bg-[#101a29] p-5">
              <p className="text-sm font-semibold text-[#d6b77a]">تنبيه</p>
              <p className="mt-2 text-xs leading-6 text-white/45">
                الملفات والملاحظات في هذه النسخة مؤقتة داخل المتصفح. لا تغلق الصفحة قبل الاحتفاظ بنسخة من ملاحظاتك.
              </p>
            </div>
          </aside>
        </section>

        <p className="pb-4 text-center text-xs text-white/25">
          OYOON · مساحة مخصصة للتعلم والتركيز
        </p>
      </div>
    </main>
  );
}
