"use client";

import Link from "next/link";

const weeklyActivity = [
  { day: "السبت", answers: 5 },
  { day: "الأحد", answers: 8 },
  { day: "الاثنين", answers: 4 },
  { day: "الثلاثاء", answers: 9 },
  { day: "الأربعاء", answers: 6 },
  { day: "الخميس", answers: 7 },
  { day: "الجمعة", answers: 3 },
];

const subjects = [
  { name: "الرياضيات", answers: 42, percentage: 84 },
  { name: "الفيزياء", answers: 28, percentage: 56 },
  { name: "العلوم", answers: 19, percentage: 38 },
];

const metrics = [
  { label: "إجمالي الإجابات", value: "86", detail: "إجابات مقدمة", icon: "✎" },
  { label: "الإجابات المقبولة", value: "72", detail: "بعد المراجعة", icon: "✓" },
  { label: "متوسط التقييم", value: "4.8 / 5", detail: "تقييم تجريبي", icon: "★" },
  { label: "نقاط المعلم", value: "860", detail: "نقاط تجريبية", icon: "◆" },
];

export default function TeacherPerformancePage() {
  const maxAnswers = Math.max(...weeklyActivity.map((item) => item.answers));

  return (
    <main className="performance-page" dir="rtl">
      <style jsx global>{`
        .performance-page{min-height:100vh;background:#080f1d;color:#edf4fa;padding:34px clamp(16px,4vw,54px) 60px;font-family:Arial,sans-serif}
        .performance-wrap{max-width:1180px;margin:auto}
        .performance-back{color:#83d8d0;text-decoration:none;font-size:14px}
        .performance-title{font-size:30px;font-weight:800;margin:18px 0 8px}
        .performance-subtitle{color:#91a5b8;font-size:14px;margin:0 0 28px}
        .performance-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin-bottom:24px}
        .performance-card,.performance-panel{background:#101c2c;border:1px solid #20334a;border-radius:17px}
        .performance-card{padding:21px}
        .performance-icon{width:39px;height:39px;display:grid;place-items:center;border-radius:12px;background:#173b3a;color:#79e0d2;font-size:19px;margin-bottom:17px}
        .performance-card span{display:block;color:#91a5b8;font-size:13px}
        .performance-card strong{display:block;font-size:25px;margin:9px 0}
        .performance-card small{color:#71879c;font-size:12px}
        .performance-panels{display:grid;grid-template-columns:1.25fr 1fr;gap:16px}
        .performance-panel{padding:23px}
        .performance-panel h2{font-size:18px;margin:0 0 8px}
        .performance-hint{font-size:12px;color:#91a5b8;margin:0 0 25px}
        .performance-chart{height:205px;display:flex;align-items:flex-end;justify-content:space-around;gap:12px;padding-top:12px;border-bottom:1px solid #2a3c52}
        .performance-bar-wrap{height:100%;flex:1;display:flex;flex-direction:column;align-items:center;justify-content:flex-end;gap:9px}
        .performance-bar{width:min(38px,75%);min-height:5px;border-radius:8px 8px 2px 2px;background:linear-gradient(180deg,#36c7b6,#168b83);transition:height .3s}
        .performance-bar-wrap span{font-size:11px;color:#91a5b8;white-space:nowrap}
        .performance-bar-wrap small{font-size:11px;color:#c8d7e3}
        .performance-subject{margin-top:21px}
        .performance-subject-head{display:flex;justify-content:space-between;gap:12px;font-size:13px;margin-bottom:9px}
        .performance-subject-head span:last-child{color:#91a5b8}
        .performance-track{height:9px;background:#26374a;border-radius:12px;overflow:hidden}
        .performance-fill{height:100%;background:#20b5a6;border-radius:12px}
        .performance-note{margin-top:23px;color:#aab8c7;font-size:12px;line-height:1.9}
        @media(max-width:850px){.performance-grid{grid-template-columns:repeat(2,1fr)}.performance-panels{grid-template-columns:1fr}}
        @media(max-width:430px){.performance-grid{grid-template-columns:1fr 1fr}.performance-card{padding:15px}.performance-card strong{font-size:21px}.performance-title{font-size:25px}}
        @media(prefers-reduced-motion:reduce){.performance-bar{transition:none}}
      `}</style>

      <div className="performance-wrap">
        <Link href="/teacher/dashboard" className="performance-back">← العودة إلى لوحة المعلم</Link>
        <h1 className="performance-title">الأداء والتقييم</h1>
        <p className="performance-subtitle">تابع مؤشرات نشاطك وجودة مساهمتك التعليمية.</p>

        <section className="performance-grid">
          {metrics.map((metric) => (
            <article className="performance-card" key={metric.label}>
              <div className="performance-icon">{metric.icon}</div>
              <span>{metric.label}</span>
              <strong>{metric.value}</strong>
              <small>{metric.detail}</small>
            </article>
          ))}
        </section>

        <section className="performance-panels">
          <article className="performance-panel">
            <h2>نشاط الإجابات الأسبوعي</h2>
            <p className="performance-hint">عدد الإجابات المقدمة خلال أيام الأسبوع.</p>
            <div className="performance-chart">
              {weeklyActivity.map((item) => (
                <div className="performance-bar-wrap" key={item.day}>
                  <small>{item.answers}</small>
                  <div className="performance-bar" style={{ height: `${(item.answers / maxAnswers) * 100}%` }} />
                  <span>{item.day}</span>
                </div>
              ))}
            </div>
          </article>

          <article className="performance-panel">
            <h2>النشاط حسب المادة</h2>
            <p className="performance-hint">توزيع الإجابات التجريبي بين المواد.</p>
            {subjects.map((subject) => (
              <div className="performance-subject" key={subject.name}>
                <div className="performance-subject-head">
                  <strong>{subject.name}</strong>
                  <span>{subject.answers} إجابة</span>
                </div>
                <div className="performance-track">
                  <div className="performance-fill" style={{ width: `${subject.percentage}%` }} />
                </div>
              </div>
            ))}
          </article>
        </section>

        <p className="performance-note">
          تنبيه: جميع الأرقام والرسوم في هذه الصفحة تجريبية لأغراض تصميم الواجهة فقط، ولا تمثل أداء حساب حقيقي. سيتم ربط الإحصائيات بالتقييمات والإجابات والنقاط الفعلية عند تكامل الواجهة مع خدمات الخادم.
        </p>
      </div>
    </main>
  );
}
