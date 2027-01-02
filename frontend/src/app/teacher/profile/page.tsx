"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { supabase } from "@/lib/supabase";
import { getMyProfile, updateMyDisplayName } from "@/lib/api";

type TeacherProfile = {
  displayName: string;
  username: string;
  specialization: string;
  experience: string;
  languages: string;
  bio: string;
};

const STORAGE_KEY = "oyoon-teacher-profile";

const emptyProfile: TeacherProfile = {
  displayName: "",
  username: "",
  specialization: "",
  experience: "",
  languages: "",
  bio: "",
};

export default function TeacherProfilePage() {
  const [profile, setProfile] = useState<TeacherProfile>(emptyProfile);
  const [ready, setReady] = useState(false);
  const [editing, setEditing] = useState(false);
  const [message, setMessage] = useState("");

  useEffect(() => {
    let active = true;

    async function loadProfile() {
      try {
        const saved = localStorage.getItem(STORAGE_KEY);
        const localProfile = saved
          ? { ...emptyProfile, ...JSON.parse(saved) }
          : { ...emptyProfile };

        const { data } = await supabase.auth.getSession();
        if (data.session) {
          const account = await getMyProfile(data.session.access_token);
          localProfile.displayName = account?.profile?.display_name ?? "";
        }

        if (active) setProfile(localProfile);
      } catch {
        if (active) setProfile(emptyProfile);
      } finally {
        if (active) setReady(true);
      }
    }

    void loadProfile();
    return () => { active = false; };
  }, []);

  function update<K extends keyof TeacherProfile>(key: K, value: TeacherProfile[K]) {
    setProfile((current) => ({ ...current, [key]: value }));
  }

  async function saveProfile(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const name = profile.displayName.trim();

    if (!name) {
      setMessage("يرجى إدخال الاسم.");
      return;
    }

    try {
      const { data } = await supabase.auth.getSession();
      if (!data.session) throw new Error("No active session");

      await updateMyDisplayName(data.session.access_token, name);

      const updated = { ...profile, displayName: name };
      localStorage.setItem(STORAGE_KEY, JSON.stringify(updated));
      setProfile(updated);
      setEditing(false);
      setMessage("تم حفظ الاسم في حسابك، وبقية البيانات محلياً.");
    } catch {
      setMessage("تعذر حفظ الاسم. حاول مرة أخرى.");
    }
  }

  return (
    <main className="teacher-profile-page" dir="rtl">
      <style jsx global>{`
        .teacher-profile-page{min-height:100vh;background:#080f1d;color:#edf4fa;padding:34px clamp(16px,4vw,54px) 60px;font-family:Arial,sans-serif}
        .teacher-profile-wrap{max-width:900px;margin:auto}
        .teacher-profile-back{color:#83d8d0;text-decoration:none;font-size:14px}
        .teacher-profile-title{font-size:30px;font-weight:800;margin:18px 0 8px}
        .teacher-profile-subtitle{color:#91a5b8;font-size:14px;margin:0 0 26px}
        .teacher-profile-card{background:#101c2c;border:1px solid #20334a;border-radius:18px;padding:26px;margin-bottom:17px}
        .teacher-profile-header{display:flex;justify-content:space-between;align-items:center;gap:15px;flex-wrap:wrap;margin-bottom:22px}
        .teacher-profile-header h2{font-size:18px;margin:0}
        .teacher-profile-avatar{width:66px;height:66px;border-radius:20px;background:#173b3a;color:#79e0d2;display:grid;place-items:center;font-size:27px;font-weight:800}
        .teacher-profile-btn{border:0;border-radius:11px;padding:11px 18px;background:#19a99b;color:white;font-weight:700;cursor:pointer;transition:transform .2s,opacity .2s}
        .teacher-profile-btn:hover{transform:translateY(-2px);opacity:.92}
        .teacher-profile-btn.secondary{background:#1b2b40;color:#d9e8f3}
        .teacher-profile-fields{display:grid;grid-template-columns:1fr 1fr;gap:16px}
        .teacher-profile-field.full{grid-column:1/-1}
        .teacher-profile-field label{display:block;color:#b4c4d2;font-size:13px;margin-bottom:8px}
        .teacher-profile-input,.teacher-profile-textarea{width:100%;box-sizing:border-box;background:#0b1524;border:1px solid #2a3c52;border-radius:10px;padding:13px;color:#edf4fa;outline:none;font:inherit}
        .teacher-profile-input:focus,.teacher-profile-textarea:focus{border-color:#24b6a8}
        .teacher-profile-value{min-height:21px;color:#edf4fa;font-size:14px;line-height:1.8;overflow-wrap:anywhere}
        .teacher-profile-placeholder{color:#71879c}
        .teacher-profile-actions{display:flex;gap:10px;margin-top:20px;flex-wrap:wrap}
        .teacher-profile-notice{color:#7dd8c9;font-size:13px;margin:0 0 15px}
        .teacher-profile-note{color:#aab8c7;font-size:12px;line-height:1.9;margin-top:20px}
        @media(max-width:600px){.teacher-profile-fields{grid-template-columns:1fr}.teacher-profile-field.full{grid-column:auto}.teacher-profile-card{padding:19px}.teacher-profile-title{font-size:25px}}
        @media(prefers-reduced-motion:reduce){.teacher-profile-btn{transition:none}}
      `}</style>

      <div className="teacher-profile-wrap">
        <Link href="/teacher/dashboard" className="teacher-profile-back">← العودة إلى لوحة المعلم</Link>
        <h1 className="teacher-profile-title">الملف الشخصي</h1>
        <p className="teacher-profile-subtitle">إدارة معلوماتك المهنية والتعريفية.</p>

        {message && <p className="teacher-profile-notice">{message}</p>}

        <section className="teacher-profile-card">
          <div className="teacher-profile-header">
            <div style={{display:"flex",alignItems:"center",gap:15}}>
              <div className="teacher-profile-avatar">
                {profile.displayName.trim() ? profile.displayName.trim().charAt(0) : "م"}
              </div>
              <div>
                <h2 style={{margin:"0 0 7px",fontSize:18}}>{profile.displayName || "اسم المعلم"}</h2>
                <div style={{color:"#91a5b8",fontSize:13}}>{profile.specialization || "التخصص غير محدد"}</div>
              </div>
            </div>
            {!editing && <button className="teacher-profile-btn" onClick={() => {setEditing(true);setMessage("");}}>تعديل الملف</button>}
          </div>

          {!ready ? (
            <p style={{color:"#91a5b8"}}>جارٍ تحميل الملف الشخصي...</p>
          ) : editing ? (
            <form onSubmit={saveProfile}>
              <div className="teacher-profile-fields">
                <div className="teacher-profile-field">
                  <label>الاسم المعروض</label>
                  <input className="teacher-profile-input" required maxLength={100} value={profile.displayName} onChange={(e) => update("displayName",e.target.value)} placeholder="أدخل اسمك" />
                </div>
                <div className="teacher-profile-field">
                  <label>اسم المستخدم (اختياري)</label>
                  <input className="teacher-profile-input" maxLength={50} value={profile.username} onChange={(e) => update("username",e.target.value)} placeholder="username" />
                </div>
                <div className="teacher-profile-field">
                  <label>التخصص</label>
                  <input className="teacher-profile-input" maxLength={100} value={profile.specialization} onChange={(e) => update("specialization",e.target.value)} placeholder="مثال: الرياضيات" />
                </div>
                <div className="teacher-profile-field">
                  <label>سنوات الخبرة</label>
                  <input className="teacher-profile-input" maxLength={50} value={profile.experience} onChange={(e) => update("experience",e.target.value)} placeholder="مثال: 5 سنوات" />
                </div>
                <div className="teacher-profile-field full">
                  <label>اللغات التي تدرّس بها</label>
                  <input className="teacher-profile-input" maxLength={200} value={profile.languages} onChange={(e) => update("languages",e.target.value)} placeholder="العربية، الإنجليزية..." />
                </div>
                <div className="teacher-profile-field full">
                  <label>نبذة مهنية</label>
                  <textarea className="teacher-profile-textarea" rows={5} maxLength={1200} value={profile.bio} onChange={(e) => update("bio",e.target.value)} placeholder="اكتب نبذة مختصرة عن خبرتك وأسلوبك التعليمي..." />
                </div>
              </div>
              <div className="teacher-profile-actions">
                <button className="teacher-profile-btn" type="submit">حفظ التعديلات</button>
                <button className="teacher-profile-btn secondary" type="button" onClick={() => {setEditing(false);setMessage("");}}>إلغاء</button>
              </div>
            </form>
          ) : (
            <div className="teacher-profile-fields">
              <div className="teacher-profile-field">
                <label>الاسم المعروض</label>
                <div className="teacher-profile-value">{profile.displayName || <span className="teacher-profile-placeholder">غير محدد</span>}</div>
              </div>
              <div className="teacher-profile-field">
                <label>اسم المستخدم</label>
                <div className="teacher-profile-value">{profile.username || <span className="teacher-profile-placeholder">غير محدد</span>}</div>
              </div>
              <div className="teacher-profile-field">
                <label>التخصص</label>
                <div className="teacher-profile-value">{profile.specialization || <span className="teacher-profile-placeholder">غير محدد</span>}</div>
              </div>
              <div className="teacher-profile-field">
                <label>سنوات الخبرة</label>
                <div className="teacher-profile-value">{profile.experience || <span className="teacher-profile-placeholder">غير محدد</span>}</div>
              </div>
              <div className="teacher-profile-field full">
                <label>اللغات</label>
                <div className="teacher-profile-value">{profile.languages || <span className="teacher-profile-placeholder">غير محدد</span>}</div>
              </div>
              <div className="teacher-profile-field full">
                <label>النبذة المهنية</label>
                <div className="teacher-profile-value">{profile.bio || <span className="teacher-profile-placeholder">لم تتم إضافة نبذة بعد.</span>}</div>
              </div>
            </div>
          )}
        </section>

        <p className="teacher-profile-note">
          يُحفظ الاسم في حسابك على الخادم، أما بقية البيانات المهنية فتُحفظ محلياً على هذا الجهاز.
        </p>
      </div>
    </main>
  );
}

