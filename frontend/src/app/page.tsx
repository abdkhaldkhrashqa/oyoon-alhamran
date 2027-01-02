"use client";

import { useState } from "react";
import Link from "next/link";

const content = {
  ar: {
    dir: "rtl",
    home: "الرئيسية",
    discover: "اكتشف المنصة",
    forStudents: "للطلاب",
    forTeachers: "للمعلمين",
    login: "تسجيل الدخول",
    start: "ابدأ رحلتك",
    badge: "مستقبل التعليم يبدأ من هنا",
    title1: "تعلّم بذكاء.",
    title2: "اكتشف",
    title3: "إمكاناتك.",
    description:
      "مساحة تعليمية متكاملة تجمع المعرفة والتقنية والإبداع، لتصنع تجربة تعلّم تتطور معك وتفتح أمامك آفاقًا جديدة.",
    explore: "اكتشف OYOON",
    more: "اكتشف المزايا",
    students: "رحلة الطالب",
    teachers: "عالم المعلم",
    studentsDesc: "تعلّم بطريقتك، وتابع تقدمك، وحقق أهدافك التعليمية.",
    teachersDesc: "اصنع تجارب تعليمية ملهمة، وأدر فصولك بذكاء.",
    sectionEyebrow: "تجربة تعليمية مختلفة",
    sectionTitle: "كل ما تحتاجه، في مكان واحد.",
    sectionDesc: "أدوات ذكية ومساحة واحدة تجعل رحلة التعليم أكثر وضوحًا وفاعلية.",
    feature1: "تعلّم مخصص",
    feature1Desc: "تجربة تتكيف مع احتياجاتك وأهدافك التعليمية.",
    feature2: "ذكاء اصطناعي",
    feature2Desc: "مساعد ذكي يدعمك في الفهم والممارسة والاستكشاف.",
    feature3: "مجتمع تعليمي",
    feature3Desc: "تواصل وتعاون وتبادل للمعرفة في بيئة آمنة.",
    feature4: "تقدم ملموس",
    feature4Desc: "تابع إنجازاتك واكتشف تطور مستواك باستمرار.",
    footer: "رحلتك نحو معرفة بلا حدود.",
    copyright: "© 2026 OYOON. جميع الحقوق محفوظة.",
    stat1: "تجربة تعليمية",
    stat2: "مساحة للنمو",
    stat3: "رؤية للمستقبل",
  },
  en: {
    dir: "ltr",
    home: "Home",
    discover: "Discover",
    forStudents: "For Students",
    forTeachers: "For Teachers",
    login: "Log in",
    start: "Start your journey",
    badge: "The future of learning starts here",
    title1: "Learn smarter.",
    title2: "Discover",
    title3: "your potential.",
    description:
      "A connected learning space where knowledge, technology, and creativity come together to shape an experience that grows with you.",
    explore: "Discover OYOON",
    more: "Explore features",
    students: "The student journey",
    teachers: "The teacher experience",
    studentsDesc: "Learn your way, track your progress, and reach your goals.",
    teachersDesc: "Create inspiring learning experiences and manage your classes.",
    sectionEyebrow: "A different learning experience",
    sectionTitle: "Everything you need. One place.",
    sectionDesc: "Smart tools and a connected space for a clearer, richer learning journey.",
    feature1: "Personalized learning",
    feature1Desc: "An experience shaped around your needs and learning goals.",
    feature2: "Artificial intelligence",
    feature2Desc: "A smart companion for understanding, practice, and discovery.",
    feature3: "Learning community",
    feature3Desc: "Connect, collaborate, and share knowledge in a safe environment.",
    feature4: "Meaningful progress",
    feature4Desc: "Track achievements and see how far you have come.",
    footer: "Your journey to knowledge without limits.",
    copyright: "© 2026 OYOON. All rights reserved.",
    stat1: "Learning experience",
    stat2: "Room to grow",
    stat3: "A vision for tomorrow",
  },
};

const features = [
  { icon: "✳", title: "feature1", desc: "feature1Desc", number: "01" },
  { icon: "⌘", title: "feature2", desc: "feature2Desc", number: "02" },
  { icon: "◎", title: "feature3", desc: "feature3Desc", number: "03" },
  { icon: "↗", title: "feature4", desc: "feature4Desc", number: "04" },
] as const;

export default function Home() {
  const [language, setLanguage] = useState<"ar" | "en">("ar");
  const t = content[language];

  return (
    <main dir={t.dir} className="site-shell">
      <header className="topbar">
        <a className="brand" href="#home" aria-label="OYOON home">
          <span className="brand-symbol">O</span>
          <span className="brand-name">OYOON<span className="brand-dot">.</span></span>
        </a>

        <nav className="main-nav">
          <a href="#home">{t.home}</a>
          <a href="#discover">{t.discover}</a>
          <a href="#students">{t.forStudents}</a>
          <a href="#teachers">{t.forTeachers}</a>
        </nav>

        <div className="nav-actions">
          <button
            className="language-button"
            onClick={() => setLanguage(language === "ar" ? "en" : "ar")}
            aria-label="Switch language"
          >
            {language === "ar" ? "EN" : "ع"}
          </button>
          <a className="login-link" href="/login">{t.login}</a>
          <a className="button button-small" href="/signup">{t.start}</a>
        </div>
      </header>

      <section className="hero" id="home">
        <div className="hero-glow hero-glow-one" />
        <div className="hero-glow hero-glow-two" />

        <div className="hero-content">
          <div className="eyebrow">
            <span className="eyebrow-dot" />
            {t.badge}
          </div>

          <h1>
            {t.title1}
            <br />
            {t.title2} <span className="gradient-text">{t.title3}</span>
          </h1>

          <p className="hero-description">{t.description}</p>

          <div className="hero-actions">
            <a href="#discover" className="button">
              {t.explore}
              <span className="button-arrow">↗</span>
            </a>
            <a href="#features" className="text-link">
              {t.more} <span>↓</span>
            </a>
          </div>

          <div className="hero-meta">
            <div className="meta-line" />
            <span>LEARN · GROW · INSPIRE</span>
          </div>
        </div>

        <div className="hero-visual" aria-label="OYOON learning platform visual">
          <div className="orbit orbit-outer" />
          <div className="orbit orbit-inner" />
          <div className="orbit-node node-top" />
          <div className="orbit-node node-bottom" />
          <div className="orbit-node node-side" />
          <div className="visual-core">
            <div className="core-ring">
              <span>O</span>
            </div>
            <div className="core-caption">BEYOND LEARNING</div>
          </div>
          <div className="floating-card card-top">
            <span className="floating-icon">✳</span>
            <div>
              <strong>Learn</strong>
              <small>Discover something new</small>
            </div>
          </div>
          <div className="floating-card card-bottom">
            <span className="floating-icon gold-icon">↗</span>
            <div>
              <strong>Grow</strong>
              <small>Make progress every day</small>
            </div>
          </div>
          <div className="visual-index">01 <span>/ 04</span></div>
        </div>

        <div className="hero-bottom">
          <span>01 — 04</span>
          <span className="scroll-indicator"><span /> SCROLL TO EXPLORE</span>
          <span>OYOON PLATFORM</span>
        </div>
      </section>

      <section className="pathways" id="discover">
        <div className="section-heading">
          <div>
            <span className="section-eyebrow">{t.sectionEyebrow}</span>
            <h2>{t.sectionTitle}</h2>
          </div>
          <p>{t.sectionDesc}</p>
        </div>

        <div className="pathway-grid">
          <a className="pathway-card student-card" id="students" href="/signup">
            <div className="pathway-top">
              <span className="card-label">01 / STUDENT</span>
              <span className="card-arrow">↗</span>
            </div>
            <div className="pathway-icon">◈</div>
            <h3>{t.students}</h3>
            <p>{t.studentsDesc}</p>
            <span className="card-bottom-label">EXPLORE YOUR PATH</span>
          </a>

          <Link href="/login" className="pathway-card teacher-card" id="teachers">
            <div className="pathway-top">
              <span className="card-label">02 / EDUCATOR</span>
              <span className="card-arrow">↗</span>
            </div>
            <div className="pathway-icon teacher-icon">✳</div>
            <h3>{t.teachers}</h3>
            <p>{t.teachersDesc}</p>
            <span className="card-bottom-label">INSPIRE THE FUTURE</span>
          </Link>
        </div>
      </section>

      <section className="features-section" id="features">
        <div className="features-heading">
          <span className="section-eyebrow">THE OYOON DIFFERENCE</span>
          <h2>{t.sectionTitle}</h2>
        </div>
        <div className="features-grid">
          {features.map((feature) => (
            <article className="feature-item" key={feature.number}>
              <div className="feature-top">
                <span className="feature-icon">{feature.icon}</span>
                <span className="feature-number">{feature.number}</span>
              </div>
              <h3>{t[feature.title]}</h3>
              <p>{t[feature.desc]}</p>
              <div className="feature-line" />
            </article>
          ))}
        </div>
      </section>

      <section className="closing-section">
        <div className="closing-glow" />
        <span className="section-eyebrow">OYOON — BEYOND LEARNING</span>
        <h2>{t.footer}</h2>
        <a href="/signup" className="button">{t.start} <span className="button-arrow">↗</span></a>
      </section>

      <footer className="footer">
        <a className="brand footer-brand" href="#home">
          <span className="brand-symbol">O</span>
          <span className="brand-name">OYOON<span className="brand-dot">.</span></span>
        </a>
        <p>{t.copyright}</p>
        <span className="footer-tagline">BEYOND LEARNING.</span>
      </footer>
    </main>
  );
}



