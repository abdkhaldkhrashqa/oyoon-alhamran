"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";

type Session = {
  id: string;
  title: string;
  subject: string;
  date: string;
  time: string;
  duration: number;
  meetingUrl: string;
  notes: string;
  status: "upcoming" | "completed" | "cancelled";
};

const STORAGE_KEY = "oyoon-teacher-sessions";

const emptyForm = {
  title: "",
  subject: "",
  date: "",
  time: "",
  duration: 45,
  meetingUrl: "",
  notes: "",
};

const initialSessions: Session[] = [
  {
    id: "session-1",
    title: "مراجعة المعادلات الخطية",
    subject: "الرياضيات",
    date: "2027-01-05",
    time: "17:00",
    duration: 45,
    meetingUrl: "",
    notes: "مراجعة المفاهيم الأساسية وحل أمثلة تطبيقية.",
    status: "upcoming",
  },
  {
    id: "session-2",
    title: "مقدمة في قوانين نيوتن",
    subject: "الفيزياء",
    date: "2026-12-28",
    time: "16:00",
    duration: 60,
    meetingUrl: "",
    notes: "",
    status: "completed",
  },
];

export default function TeacherSessionsPage() {
  const [sessions, setSessions] = useState<Session[]>([]);
  const [ready, setReady] = useState(false);
  const [filter, setFilter] = useState("all");
  const [query, setQuery] = useState("");
  const [editingId, setEditingId] = useState<string | null>(null);
  const [form, setForm] = useState(emptyForm);
  const [showForm, setShowForm] = useState(false);
  const [message, setMessage] = useState("");

  useEffect(() => {
    try {
      const saved = localStorage.getItem(STORAGE_KEY);
      setSessions(saved ? JSON.parse(saved) : initialSessions);
    } catch {
      setSessions(initialSessions);
    }
    setReady(true);
  }, []);

  useEffect(() => {
    if (ready) localStorage.setItem(STORAGE_KEY, JSON.stringify(sessions));
  }, [sessions, ready]);

  const filtered = useMemo(() => {
    return sessions
      .filter((session) => filter === "all" || session.status === filter)
      .filter((session) =>
        `${session.title} ${session.subject}`.toLowerCase().includes(query.toLowerCase())
      )
      .sort((a, b) => `${a.date} ${a.time}`.localeCompare(`${b.date} ${b.time}`));
  }, [sessions, filter, query]);

  const stats = {
    total: sessions.length,
    upcoming: sessions.filter((s) => s.status === "upcoming").length,
    completed: sessions.filter((s) => s.status === "completed").length,
    cancelled: sessions.filter((s) => s.status === "cancelled").length,
  };

  function openNewForm() {
    setEditingId(null);
    setForm(emptyForm);
    setShowForm(true);
    setMessage("");
  }

  function openEditForm(session: Session) {
    setEditingId(session.id);
    setForm({
      title: session.title,
      subject: session.subject,
      date: session.date,
      time: session.time,
      duration: session.duration,
      meetingUrl: session.meetingUrl,
      notes: session.notes,
    });
    setShowForm(true);
    setMessage("");
  }

  function saveSession(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (form.meetingUrl && !form.meetingUrl.startsWith("https://")) {
      setMessage("يجب أن يبدأ رابط اللقاء بـ https://");
      return;
    }

    if (editingId) {
      setSessions((current) =>
        current.map((session) =>
          session.id === editingId ? { ...session, ...form } : session
        )
      );
    } else {
      setSessions((current) => [
        ...current,
        { ...form, id: crypto.randomUUID(), status: "upcoming" },
      ]);
    }

    setShowForm(false);
    setEditingId(null);
    setForm(emptyForm);
    setMessage("تم حفظ الجلسة محلياً.");
  }

  function updateStatus(id: string, status: Session["status"]) {
    setSessions((current) =>
      current.map((session) => session.id === id ? { ...session, status } : session)
    );
  }

  function deleteSession(id: string) {
    if (!window.confirm("هل تريد حذف هذه الجلسة؟")) return;
    setSessions((current) => current.filter((session) => session.id !== id));
  }

  const statusLabels = {
    upcoming: "قادمة",
    completed: "مكتملة",
    cancelled: "ملغاة",
  };

  return (
    <main className="sessions-page" dir="rtl">
      <style jsx global>{`
        .sessions-page{min-height:100vh;background:#080f1d;color:#edf4fa;padding:34px clamp(16px,4vw,54px) 60px;font-family:Arial,sans-serif}
        .sessions-wrap{max-width:1180px;margin:auto}
        .sessions-top{display:flex;justify-content:space-between;align-items:center;gap:16px;flex-wrap:wrap;margin-bottom:30px}
        .sessions-back{color:#83d8d0;text-decoration:none;font-size:14px}
        .sessions-heading{margin:0;font-size:30px;font-weight:800}
        .sessions-subtitle{color:#91a5b8;margin:9px 0 0;font-size:14px}
        .sessions-btn{border:0;border-radius:12px;padding:12px 18px;background:#19a99b;color:white;font-weight:700;cursor:pointer;transition:transform .2s,opacity .2s}
        .sessions-btn:hover{transform:translateY(-2px);opacity:.92}
        .sessions-btn.secondary{background:#1b2b40;color:#d9e8f3}
        .sessions-btn.danger{background:#482a35;color:#ffbdc4}
        .sessions-stats{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin-bottom:24px}
        .sessions-stat,.sessions-card,.sessions-form{background:#101c2c;border:1px solid #20334a;border-radius:17px}
        .sessions-stat{padding:20px}
        .sessions-stat span{display:block;color:#91a5b8;font-size:13px}
        .sessions-stat strong{display:block;font-size:28px;margin-top:9px}
        .sessions-toolbar{display:flex;gap:12px;flex-wrap:wrap;margin-bottom:18px}
        .sessions-input,.sessions-select,.sessions-textarea{width:100%;box-sizing:border-box;background:#0b1524;border:1px solid #2a3c52;border-radius:10px;padding:12px;color:#edf4fa;outline:none}
        .sessions-input:focus,.sessions-select:focus,.sessions-textarea:focus{border-color:#24b6a8}
        .sessions-search{flex:1;min-width:200px}
        .sessions-filter{width:180px}
        .sessions-list{display:grid;gap:13px}
        .sessions-card{padding:20px;display:flex;justify-content:space-between;gap:18px;align-items:center;flex-wrap:wrap}
        .sessions-card h3{margin:0 0 9px;font-size:18px}
        .sessions-meta{color:#9db0c1;font-size:13px;line-height:1.9}
        .sessions-actions{display:flex;gap:8px;flex-wrap:wrap}
        .sessions-badge{display:inline-block;padding:5px 10px;border-radius:20px;font-size:12px;margin-right:8px}
        .badge-upcoming{background:#173c3a;color:#79e0d2}
        .badge-completed{background:#23364c;color:#b9d5f3}
        .badge-cancelled{background:#452b35;color:#ffb8c0}
        .sessions-empty{text-align:center;color:#91a5b8;padding:48px 16px;background:#101c2c;border-radius:16px}
        .sessions-form{padding:22px;margin-bottom:22px}
        .sessions-form h2{margin:0 0 18px;font-size:20px}
        .sessions-fields{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:13px}
        .sessions-field label{display:block;color:#b4c4d2;font-size:13px;margin-bottom:7px}
        .sessions-field.full{grid-column:1/-1}
        .sessions-form-actions{display:flex;gap:9px;margin-top:17px;flex-wrap:wrap}
        .sessions-notice{color:#7dd8c9;font-size:13px;margin:12px 0}
        .sessions-demo{color:#aab8c7;font-size:12px;margin-top:22px;line-height:1.8}
        @media(max-width:700px){.sessions-stats{grid-template-columns:repeat(2,1fr)}.sessions-heading{font-size:25px}.sessions-fields{grid-template-columns:1fr}.sessions-field.full{grid-column:auto}.sessions-card{align-items:flex-start}.sessions-actions{width:100%}}
        @media(prefers-reduced-motion:reduce){.sessions-btn{transition:none}}
      `}</style>

      <div className="sessions-wrap">
        <header className="sessions-top">
          <div>
            <Link className="sessions-back" href="/teacher/dashboard">← العودة إلى لوحة المعلم</Link>
            <h1 className="sessions-heading" style={{ marginTop: 16 }}>الجلسات التعليمية</h1>
            <p className="sessions-subtitle">نظّم مواعيد جلساتك التعليمية وتابع حالتها.</p>
          </div>
          <button className="sessions-btn" onClick={openNewForm}>+ إضافة جلسة</button>
        </header>

        <section className="sessions-stats">
          <div className="sessions-stat"><span>إجمالي الجلسات</span><strong>{stats.total}</strong></div>
          <div className="sessions-stat"><span>جلسات قادمة</span><strong>{stats.upcoming}</strong></div>
          <div className="sessions-stat"><span>جلسات مكتملة</span><strong>{stats.completed}</strong></div>
          <div className="sessions-stat"><span>جلسات ملغاة</span><strong>{stats.cancelled}</strong></div>
        </section>

        {message && <p className="sessions-notice">{message}</p>}

        {showForm && (
          <form className="sessions-form" onSubmit={saveSession}>
            <h2>{editingId ? "تعديل الجلسة" : "إضافة جلسة جديدة"}</h2>
            <div className="sessions-fields">
              <div className="sessions-field">
                <label>عنوان الجلسة</label>
                <input className="sessions-input" required maxLength={160} value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} placeholder="مثال: مراجعة الوحدة الأولى" />
              </div>
              <div className="sessions-field">
                <label>المادة</label>
                <input className="sessions-input" required maxLength={100} value={form.subject} onChange={(e) => setForm({ ...form, subject: e.target.value })} placeholder="الرياضيات" />
              </div>
              <div className="sessions-field">
                <label>التاريخ</label>
                <input className="sessions-input" type="date" required value={form.date} onChange={(e) => setForm({ ...form, date: e.target.value })} />
              </div>
              <div className="sessions-field">
                <label>الوقت</label>
                <input className="sessions-input" type="time" required value={form.time} onChange={(e) => setForm({ ...form, time: e.target.value })} />
              </div>
              <div className="sessions-field">
                <label>المدة بالدقائق</label>
                <input className="sessions-input" type="number" min={10} max={240} required value={form.duration} onChange={(e) => setForm({ ...form, duration: Number(e.target.value) })} />
              </div>
              <div className="sessions-field">
                <label>رابط اللقاء (اختياري)</label>
                <input className="sessions-input" type="url" value={form.meetingUrl} onChange={(e) => setForm({ ...form, meetingUrl: e.target.value })} placeholder="https://..." />
              </div>
              <div className="sessions-field full">
                <label>ملاحظات</label>
                <textarea className="sessions-textarea" rows={3} maxLength={1500} value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} placeholder="تفاصيل أو أهداف الجلسة..." />
              </div>
            </div>
            <div className="sessions-form-actions">
              <button className="sessions-btn" type="submit">حفظ الجلسة</button>
              <button className="sessions-btn secondary" type="button" onClick={() => setShowForm(false)}>إلغاء</button>
            </div>
          </form>
        )}

        <div className="sessions-toolbar">
          <div className="sessions-search">
            <input className="sessions-input" value={query} onChange={(e) => setQuery(e.target.value)} placeholder="ابحث بعنوان الجلسة أو المادة..." />
          </div>
          <div className="sessions-filter">
            <select className="sessions-select" value={filter} onChange={(e) => setFilter(e.target.value)}>
              <option value="all">كل الجلسات</option>
              <option value="upcoming">قادمة</option>
              <option value="completed">مكتملة</option>
              <option value="cancelled">ملغاة</option>
            </select>
          </div>
        </div>

        <section className="sessions-list">
          {!ready ? (
            <div className="sessions-empty">جارٍ تحميل الجلسات...</div>
          ) : filtered.length === 0 ? (
            <div className="sessions-empty">لا توجد جلسات مطابقة. أضف جلسة جديدة للبدء.</div>
          ) : filtered.map((session) => (
            <article className="sessions-card" key={session.id}>
              <div style={{ flex: 1, minWidth: 220 }}>
                <h3>
                  {session.title}
                  <span className={`sessions-badge badge-${session.status}`}>{statusLabels[session.status]}</span>
                </h3>
                <div className="sessions-meta">
                  {session.subject} · {session.date} · {session.time} · {session.duration} دقيقة
                  {session.notes && <div>{session.notes}</div>}
                  {session.meetingUrl && <a href={session.meetingUrl} target="_blank" rel="noreferrer" style={{ color: "#7dd8c9" }}>فتح رابط اللقاء ↗</a>}
                </div>
              </div>
              <div className="sessions-actions">
                <button className="sessions-btn secondary" onClick={() => openEditForm(session)}>تعديل</button>
                {session.status === "upcoming" && <button className="sessions-btn secondary" onClick={() => updateStatus(session.id, "completed")}>إكمال</button>}
                {session.status === "upcoming" && <button className="sessions-btn secondary" onClick={() => updateStatus(session.id, "cancelled")}>إلغاء الجلسة</button>}
                {session.status !== "upcoming" && <button className="sessions-btn secondary" onClick={() => updateStatus(session.id, "upcoming")}>إعادة للقادمة</button>}
                <button className="sessions-btn danger" onClick={() => deleteSession(session.id)}>حذف</button>
              </div>
            </article>
          ))}
        </section>

        <p className="sessions-demo">
          تنبيه: هذه نسخة واجهة تجريبية. تُحفظ الجلسات في التخزين المحلي لهذا المتصفح فقط، ولا يتم إنشاء مواعيد فعلية أو إرسال دعوات أو ربط الجلسات بالطلاب حالياً.
        </p>
      </div>
    </main>
  );
}
