"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";

type LessonStatus = "draft" | "published";

type Lesson = {
  id: string;
  title: string;
  subject: string;
  grade: string;
  language: string;
  description: string;
  videoUrl: string;
  status: LessonStatus;
  updatedAt: string;
};

const initialLessons: Lesson[] = [
  {
    id: "lesson-1",
    title: "مقدمة في المعادلات الخطية",
    subject: "الرياضيات",
    grade: "الصف العاشر",
    language: "العربية",
    description: "شرح أساسيات المعادلات الخطية وطرق حلها مع أمثلة تطبيقية.",
    videoUrl: "",
    status: "published",
    updatedAt: "2026-12-28",
  },
  {
    id: "lesson-2",
    title: "قوانين نيوتن للحركة",
    subject: "الفيزياء",
    grade: "الصف الحادي عشر",
    language: "العربية",
    description: "التعرف على قوانين نيوتن الثلاثة وتطبيقاتها.",
    videoUrl: "",
    status: "draft",
    updatedAt: "2026-12-30",
  },
];

const emptyForm = {
  title: "",
  subject: "",
  grade: "",
  language: "العربية",
  description: "",
  videoUrl: "",
  status: "draft" as LessonStatus,
};

export default function TeacherLessonsPage() {
  const [lessons, setLessons] = useState<Lesson[]>(initialLessons);
  const [form, setForm] = useState(emptyForm);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [showForm, setShowForm] = useState(false);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("all");
  const [subjectFilter, setSubjectFilter] = useState("all");
  const [notice, setNotice] = useState("");

  useEffect(() => {
    try {
      const stored = localStorage.getItem("oyoon-teacher-lessons");
      if (stored) setLessons(JSON.parse(stored) as Lesson[]);
    } catch {
      setNotice("تعذر استعادة الدروس المحفوظة على هذا الجهاز.");
    }
  }, []);

  function persistLessons(updated: Lesson[]) {
    setLessons(updated);
    try {
      localStorage.setItem("oyoon-teacher-lessons", JSON.stringify(updated));
    } catch {
      setNotice("تعذر حفظ التغييرات في التخزين المحلي.");
    }
  }

  const subjects = useMemo(
    () => [...new Set(lessons.map((lesson) => lesson.subject))],
    [lessons]
  );

  const filteredLessons = useMemo(() => {
    return lessons.filter((lesson) => {
      const matchesSearch =
        !search ||
        lesson.title.toLowerCase().includes(search.toLowerCase()) ||
        lesson.description.toLowerCase().includes(search.toLowerCase());

      const matchesStatus =
        statusFilter === "all" || lesson.status === statusFilter;

      const matchesSubject =
        subjectFilter === "all" || lesson.subject === subjectFilter;

      return matchesSearch && matchesStatus && matchesSubject;
    });
  }, [lessons, search, statusFilter, subjectFilter]);

  function openNewLesson() {
    setForm(emptyForm);
    setEditingId(null);
    setShowForm(true);
    setNotice("");
  }

  function openEditLesson(lesson: Lesson) {
    setForm({
      title: lesson.title,
      subject: lesson.subject,
      grade: lesson.grade,
      language: lesson.language,
      description: lesson.description,
      videoUrl: lesson.videoUrl,
      status: lesson.status,
    });
    setEditingId(lesson.id);
    setShowForm(true);
    setNotice("");
  }

  function saveLesson(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setNotice("");

    if (form.title.trim().length < 3) {
      setNotice("عنوان الدرس يجب أن يحتوي على 3 أحرف على الأقل.");
      return;
    }

    if (form.description.trim().length < 10) {
      setNotice("يرجى كتابة وصف واضح للدرس.");
      return;
    }

    if (form.videoUrl.trim() && !form.videoUrl.trim().startsWith("https://")) {
      setNotice("رابط الفيديو يجب أن يبدأ بـ https://");
      return;
    }

    const updatedAt = new Date().toISOString().slice(0, 10);

    if (editingId) {
      persistLessons(
        lessons.map((lesson) =>
          lesson.id === editingId
            ? {
                ...lesson,
                ...form,
                title: form.title.trim(),
                description: form.description.trim(),
                updatedAt,
              }
            : lesson
        )
      );
      setNotice("تم تحديث الدرس محلياً.");
    } else {
      const newLesson: Lesson = {
        id: crypto.randomUUID(),
        ...form,
        title: form.title.trim(),
        description: form.description.trim(),
        updatedAt,
      };
      persistLessons([newLesson, ...lessons]);
      setNotice("تمت إضافة الدرس محلياً.");
    }

    setShowForm(false);
    setEditingId(null);
    setForm(emptyForm);
  }

  function deleteLesson(id: string) {
    if (!window.confirm("هل تريد حذف هذا الدرس من قائمة هذا الجهاز؟")) return;
    persistLessons(lessons.filter((lesson) => lesson.id !== id));
    setNotice("تم حذف الدرس محلياً.");
  }

  function toggleStatus(lesson: Lesson) {
    const nextStatus: LessonStatus =
      lesson.status === "published" ? "draft" : "published";

    persistLessons(
      lessons.map((item) =>
        item.id === lesson.id
          ? { ...item, status: nextStatus, updatedAt: new Date().toISOString().slice(0, 10) }
          : item
      )
    );
    setNotice(
      nextStatus === "published"
        ? "تم تغيير حالة الدرس محلياً إلى منشور."
        : "تم تحويل الدرس محلياً إلى مسودة."
    );
  }

  return (
    <main
      dir="rtl"
      className="min-h-screen bg-[#071426] px-4 py-8 text-white sm:px-6 lg:px-10"
    >
      <div className="mx-auto max-w-6xl">
        <header className="mb-8 flex flex-wrap items-center justify-between gap-4">
          <div>
            <Link
              href="/teacher/dashboard"
              className="mb-3 inline-flex text-sm text-[#45d6c5] transition hover:text-white"
            >
              ← العودة إلى لوحة المعلم
            </Link>
            <h1 className="text-3xl font-bold">دروسي</h1>
            <p className="mt-2 text-sm text-white/50">
              أنشئ دروسك ونظّم محتواك التعليمي.
            </p>
          </div>

          <button
            type="button"
            onClick={openNewLesson}
            className="rounded-xl bg-[#35c9b8] px-5 py-3 font-bold text-[#071426] transition hover:bg-[#55dfcf]"
          >
            + إضافة درس
          </button>
        </header>

        <div className="mb-6 rounded-2xl border border-amber-400/20 bg-amber-400/10 p-4 text-sm leading-7 text-amber-200/80">
          هذه نسخة أولية: الدروس تُحفظ في التخزين المحلي للمتصفح على هذا الجهاز
          فقط، ولا تُرفع إلى الخادم أو تظهر للطلاب حالياً.
        </div>

        {notice && (
          <div className="mb-5 rounded-xl border border-[#35c9b8]/20 bg-[#35c9b8]/10 p-4 text-sm text-[#72e6d9]">
            {notice}
          </div>
        )}

        <section className="mb-6 grid gap-4 sm:grid-cols-3">
          {[
            { label: "إجمالي الدروس", value: lessons.length },
            {
              label: "الدروس المنشورة",
              value: lessons.filter((lesson) => lesson.status === "published").length,
            },
            {
              label: "المسودات",
              value: lessons.filter((lesson) => lesson.status === "draft").length,
            },
          ].map((stat) => (
            <div
              key={stat.label}
              className="rounded-2xl border border-white/10 bg-[#0b1d32] p-5"
            >
              <p className="text-sm text-white/45">{stat.label}</p>
              <p className="mt-2 text-3xl font-bold text-[#45d6c5]">
                {stat.value}
              </p>
            </div>
          ))}
        </section>

        {showForm && (
          <section className="mb-8 rounded-3xl border border-[#35c9b8]/25 bg-[#0b1d32] p-5 sm:p-7">
            <div className="mb-6 flex items-center justify-between gap-3">
              <h2 className="text-xl font-bold">
                {editingId ? "تعديل الدرس" : "إضافة درس جديد"}
              </h2>
              <button
                type="button"
                onClick={() => setShowForm(false)}
                className="rounded-lg border border-white/10 px-3 py-2 text-sm text-white/60 hover:bg-white/5"
              >
                إغلاق
              </button>
            </div>

            <form onSubmit={saveLesson} className="grid gap-5 md:grid-cols-2">
              <div>
                <label className="mb-2 block text-sm">عنوان الدرس</label>
                <input
                  required
                  minLength={3}
                  maxLength={200}
                  value={form.title}
                  onChange={(event) =>
                    setForm({ ...form, title: event.target.value })
                  }
                  placeholder="مثال: مقدمة في التفاضل"
                  className="w-full rounded-xl border border-white/10 bg-[#071426] px-4 py-3 text-sm outline-none focus:border-[#35c9b8]"
                />
              </div>

              <div>
                <label className="mb-2 block text-sm">المادة</label>
                <input
                  required
                  value={form.subject}
                  onChange={(event) =>
                    setForm({ ...form, subject: event.target.value })
                  }
                  placeholder="مثال: الرياضيات"
                  className="w-full rounded-xl border border-white/10 bg-[#071426] px-4 py-3 text-sm outline-none focus:border-[#35c9b8]"
                />
              </div>

              <div>
                <label className="mb-2 block text-sm">الصف</label>
                <input
                  required
                  value={form.grade}
                  onChange={(event) =>
                    setForm({ ...form, grade: event.target.value })
                  }
                  placeholder="مثال: الصف العاشر"
                  className="w-full rounded-xl border border-white/10 bg-[#071426] px-4 py-3 text-sm outline-none focus:border-[#35c9b8]"
                />
              </div>

              <div>
                <label className="mb-2 block text-sm">لغة الدرس</label>
                <select
                  value={form.language}
                  onChange={(event) =>
                    setForm({ ...form, language: event.target.value })
                  }
                  className="w-full rounded-xl border border-white/10 bg-[#071426] px-4 py-3 text-sm outline-none focus:border-[#35c9b8]"
                >
                  <option>العربية</option>
                  <option>English</option>
                  <option>Français</option>
                </select>
              </div>

              <div className="md:col-span-2">
                <label className="mb-2 block text-sm">وصف الدرس</label>
                <textarea
                  required
                  minLength={10}
                  maxLength={3000}
                  rows={5}
                  value={form.description}
                  onChange={(event) =>
                    setForm({ ...form, description: event.target.value })
                  }
                  placeholder="اكتب أهداف الدرس ومحتواه..."
                  className="w-full resize-y rounded-xl border border-white/10 bg-[#071426] p-4 text-sm leading-7 outline-none focus:border-[#35c9b8]"
                />
              </div>

              <div className="md:col-span-2">
                <label className="mb-2 block text-sm">
                  رابط الفيديو (اختياري)
                </label>
                <input
                  type="url"
                  value={form.videoUrl}
                  onChange={(event) =>
                    setForm({ ...form, videoUrl: event.target.value })
                  }
                  placeholder="https://..."
                  className="w-full rounded-xl border border-white/10 bg-[#071426] px-4 py-3 text-sm outline-none focus:border-[#35c9b8]"
                />
              </div>

              <div>
                <label className="mb-2 block text-sm">حالة الدرس</label>
                <select
                  value={form.status}
                  onChange={(event) =>
                    setForm({
                      ...form,
                      status: event.target.value as LessonStatus,
                    })
                  }
                  className="w-full rounded-xl border border-white/10 bg-[#071426] px-4 py-3 text-sm outline-none focus:border-[#35c9b8]"
                >
                  <option value="draft">مسودة</option>
                  <option value="published">منشور</option>
                </select>
              </div>

              <div className="flex flex-wrap items-end gap-3">
                <button
                  type="submit"
                  className="rounded-xl bg-[#35c9b8] px-6 py-3 font-bold text-[#071426] transition hover:bg-[#55dfcf]"
                >
                  {editingId ? "حفظ التعديلات" : "إضافة الدرس"}
                </button>
                <button
                  type="button"
                  onClick={() => setShowForm(false)}
                  className="rounded-xl border border-white/10 px-6 py-3 text-sm text-white/60 hover:bg-white/5"
                >
                  إلغاء
                </button>
              </div>
            </form>
          </section>
        )}

        <section className="rounded-3xl border border-white/10 bg-[#0b1d32]/80 p-5 sm:p-7">
          <div className="mb-6">
            <h2 className="text-xl font-bold">مكتبة الدروس</h2>
            <p className="mt-1 text-sm text-white/45">
              إدارة الدروس والمسودات الخاصة بك.
            </p>
          </div>

          <div className="mb-6 grid gap-3 md:grid-cols-3">
            <input
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              placeholder="ابحث عن درس..."
              className="rounded-xl border border-white/10 bg-[#071426] px-4 py-3 text-sm outline-none focus:border-[#35c9b8]"
            />

            <select
              value={subjectFilter}
              onChange={(event) => setSubjectFilter(event.target.value)}
              className="rounded-xl border border-white/10 bg-[#071426] px-4 py-3 text-sm outline-none focus:border-[#35c9b8]"
            >
              <option value="all">كل المواد</option>
              {subjects.map((subject) => (
                <option key={subject} value={subject}>
                  {subject}
                </option>
              ))}
            </select>

            <select
              value={statusFilter}
              onChange={(event) => setStatusFilter(event.target.value)}
              className="rounded-xl border border-white/10 bg-[#071426] px-4 py-3 text-sm outline-none focus:border-[#35c9b8]"
            >
              <option value="all">كل الحالات</option>
              <option value="published">منشور</option>
              <option value="draft">مسودة</option>
            </select>
          </div>

          {filteredLessons.length === 0 ? (
            <div className="rounded-2xl border border-dashed border-white/10 py-12 text-center text-sm text-white/40">
              لا توجد دروس مطابقة للبحث.
            </div>
          ) : (
            <div className="grid gap-4 md:grid-cols-2">
              {filteredLessons.map((lesson) => (
                <article
                  key={lesson.id}
                  className="rounded-2xl border border-white/10 bg-[#071426]/70 p-5 transition duration-200 hover:-translate-y-0.5 hover:border-[#35c9b8]/30"
                >
                  <div className="mb-4 flex items-center justify-between gap-3">
                    <span className="rounded-lg bg-[#35c9b8]/10 px-3 py-1 text-xs text-[#45d6c5]">
                      {lesson.subject}
                    </span>
                    <span
                      className={`rounded-lg px-3 py-1 text-xs ${
                        lesson.status === "published"
                          ? "bg-emerald-400/10 text-emerald-300"
                          : "bg-amber-400/10 text-amber-300"
                      }`}
                    >
                      {lesson.status === "published" ? "منشور" : "مسودة"}
                    </span>
                  </div>

                  <h3 className="text-lg font-bold">{lesson.title}</h3>
                  <p className="mt-2 text-sm leading-7 text-white/55">
                    {lesson.description}
                  </p>

                  <div className="mt-4 flex flex-wrap gap-3 text-xs text-white/35">
                    <span>{lesson.grade}</span>
                    <span>•</span>
                    <span>{lesson.language}</span>
                    <span>•</span>
                    <span>آخر تحديث: {lesson.updatedAt}</span>
                  </div>

                  <div className="mt-5 flex flex-wrap gap-2 border-t border-white/10 pt-4">
                    <button
                      type="button"
                      onClick={() => openEditLesson(lesson)}
                      className="rounded-lg border border-white/10 px-3 py-2 text-xs text-white/70 transition hover:bg-white/5"
                    >
                      تعديل
                    </button>
                    <button
                      type="button"
                      onClick={() => toggleStatus(lesson)}
                      className="rounded-lg border border-[#35c9b8]/20 px-3 py-2 text-xs text-[#45d6c5] transition hover:bg-[#35c9b8]/10"
                    >
                      {lesson.status === "published" ? "تحويل لمسودة" : "نشر"}
                    </button>
                    {lesson.videoUrl && (
                      <a
                        href={lesson.videoUrl}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="rounded-lg border border-white/10 px-3 py-2 text-xs text-white/70 hover:bg-white/5"
                      >
                        الفيديو
                      </a>
                    )}
                    <button
                      type="button"
                      onClick={() => deleteLesson(lesson.id)}
                      className="mr-auto rounded-lg border border-red-400/20 px-3 py-2 text-xs text-red-300 transition hover:bg-red-400/10"
                    >
                      حذف
                    </button>
                  </div>
                </article>
              ))}
            </div>
          )}
        </section>
      </div>
    </main>
  );
}
