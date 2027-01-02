"use client";

import { useMemo, useState } from "react";
import Link from "next/link";

type Student = {
  id: string;
  name: string;
  code: string;
  grade: string;
  subject: string;
  progress: number;
  status: "active" | "inactive";
  lastActivity: string;
};

const demoStudents: Student[] = [
  { id: "1", name: "طالب تجريبي 01", code: "ST-001", grade: "الصف العاشر", subject: "الرياضيات", progress: 82, status: "active", lastActivity: "اليوم" },
  { id: "2", name: "طالب تجريبي 02", code: "ST-002", grade: "الصف التاسع", subject: "الفيزياء", progress: 64, status: "active", lastActivity: "أمس" },
  { id: "3", name: "طالب تجريبي 03", code: "ST-003", grade: "الصف الحادي عشر", subject: "الرياضيات", progress: 45, status: "inactive", lastActivity: "منذ أسبوع" },
  { id: "4", name: "طالب تجريبي 04", code: "ST-004", grade: "الصف العاشر", subject: "العلوم", progress: 91, status: "active", lastActivity: "اليوم" },
];

export default function TeacherStudentsPage() {
  const [students] = useState(demoStudents);
  const [query, setQuery] = useState("");
  const [status, setStatus] = useState("all");
  const [subject, setSubject] = useState("all");

  const subjects = [...new Set(students.map((student) => student.subject))];

  const filtered = useMemo(() => students.filter((student) => {
    const matchesQuery = `${student.name} ${student.code} ${student.grade}`.toLowerCase().includes(query.toLowerCase());
    const matchesStatus = status === "all" || student.status === status;
    const matchesSubject = subject === "all" || student.subject === subject;
    return matchesQuery && matchesStatus && matchesSubject;
  }), [students, query, status, subject]);

  const activeCount = students.filter((s) => s.status === "active").length;
  const averageProgress = Math.round(students.reduce((sum, s) => sum + s.progress, 0) / Math.max(students.length, 1));

  return (
    <main className="students-page" dir="rtl">
      <style jsx global>{`
        .students-page{min-height:100vh;background:#080f1d;color:#edf4fa;padding:34px clamp(16px,4vw,54px) 60px;font-family:Arial,sans-serif}
        .students-wrap{max-width:1180px;margin:auto}
        .students-top{display:flex;justify-content:space-between;align-items:center;gap:16px;flex-wrap:wrap;margin-bottom:30px}
        .students-back{color:#83d8d0;text-decoration:none;font-size:14px}
        .students-title{font-size:30px;font-weight:800;margin:16px 0 8px}
        .students-subtitle{color:#91a5b8;font-size:14px;margin:0}
        .students-stats{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin-bottom:24px}
        .students-stat,.students-card{background:#101c2c;border:1px solid #20334a;border-radius:17px}
        .students-stat{padding:20px}
        .students-stat span{display:block;color:#91a5b8;font-size:13px}
        .students-stat strong{display:block;font-size:28px;margin-top:9px}
        .students-toolbar{display:grid;grid-template-columns:1fr 180px 180px;gap:12px;margin-bottom:18px}
        .students-input,.students-select{width:100%;box-sizing:border-box;background:#0b1524;border:1px solid #2a3c52;border-radius:10px;padding:12px;color:#edf4fa;outline:none}
        .students-input:focus,.students-select:focus{border-color:#24b6a8}
        .students-list{display:grid;gap:12px}
        .students-card{padding:19px;display:grid;grid-template-columns:1.3fr 1fr 1fr;align-items:center;gap:18px}
        .students-name{font-size:16px;font-weight:700;margin:0 0 7px}
        .students-muted{font-size:13px;color:#91a5b8;line-height:1.8}
        .students-progress{height:8px;background:#26374a;border-radius:10px;overflow:hidden;margin-top:9px}
        .students-progress span{display:block;height:100%;background:#20b5a6;border-radius:10px}
        .students-badge{display:inline-block;padding:5px 10px;border-radius:20px;font-size:12px}
        .students-active{background:#173c3a;color:#79e0d2}
        .students-inactive{background:#452b35;color:#ffb8c0}
        .students-empty{text-align:center;color:#91a5b8;padding:45px;background:#101c2c;border-radius:16px}
        .students-note{margin-top:22px;color:#aab8c7;font-size:12px;line-height:1.9}
        @media(max-width:760px){.students-stats{grid-template-columns:1fr 1fr}.students-toolbar{grid-template-columns:1fr 1fr}.students-toolbar>div:first-child{grid-column:1/-1}.students-card{grid-template-columns:1fr 1fr}.students-card>div:first-child{grid-column:1/-1}}
        @media(max-width:430px){.students-stats{grid-template-columns:1fr}.students-toolbar{grid-template-columns:1fr}.students-toolbar>div:first-child{grid-column:auto}.students-card{grid-template-columns:1fr}}
      `}</style>

      <div className="students-wrap">
        <header className="students-top">
          <div>
            <Link href="/teacher/dashboard" className="students-back">← العودة إلى لوحة المعلم</Link>
            <h1 className="students-title">الطلاب</h1>
            <p className="students-subtitle">متابعة الطلاب ومستويات تقدمهم التعليمي.</p>
          </div>
        </header>

        <section className="students-stats">
          <div className="students-stat"><span>إجمالي الطلاب</span><strong>{students.length}</strong></div>
          <div className="students-stat"><span>الطلاب النشطون</span><strong>{activeCount}</strong></div>
          <div className="students-stat"><span>متوسط التقدم</span><strong>{averageProgress}%</strong></div>
        </section>

        <section className="students-toolbar">
          <div><input className="students-input" value={query} onChange={(e) => setQuery(e.target.value)} placeholder="ابحث باسم الطالب أو رقمه أو صفه..." /></div>
          <div>
            <select className="students-select" value={status} onChange={(e) => setStatus(e.target.value)}>
              <option value="all">كل الحالات</option>
              <option value="active">نشط</option>
              <option value="inactive">غير نشط</option>
            </select>
          </div>
          <div>
            <select className="students-select" value={subject} onChange={(e) => setSubject(e.target.value)}>
              <option value="all">كل المواد</option>
              {subjects.map((item) => <option key={item} value={item}>{item}</option>)}
            </select>
          </div>
        </section>

        <section className="students-list">
          {filtered.length === 0 ? (
            <div className="students-empty">لا توجد نتائج مطابقة لبحثك.</div>
          ) : filtered.map((student) => (
            <article className="students-card" key={student.id}>
              <div>
                <h2 className="students-name">{student.name}</h2>
                <div className="students-muted">{student.code} · {student.grade}</div>
              </div>
              <div>
                <div className="students-muted">المادة: {student.subject}</div>
                <div className="students-muted">آخر نشاط: {student.lastActivity}</div>
              </div>
              <div>
                <div style={{display:"flex",justifyContent:"space-between",gap:8,alignItems:"center"}}>
                  <span className="students-muted">التقدم التعليمي</span>
                  <strong>{student.progress}%</strong>
                </div>
                <div className="students-progress"><span style={{width:`${student.progress}%`}} /></div>
                <div style={{marginTop:10}}>
                  <span className={`students-badge ${student.status === "active" ? "students-active" : "students-inactive"}`}>
                    {student.status === "active" ? "نشط" : "غير نشط"}
                  </span>
                </div>
              </div>
            </article>
          ))}
        </section>

        <p className="students-note">
          هذه بيانات تجريبية لتصميم الواجهة واختبار البحث والتصفية فقط. لا تمثل طلاباً حقيقيين، ولا توجد حالياً علاقة فعلية بين حساب المعلم وقائمة الطلاب. ستُربط البيانات بمصدرها الفعلي عند تنفيذ تكامل الخادم.
        </p>
      </div>
    </main>
  );
}
