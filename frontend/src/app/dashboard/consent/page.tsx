"use client";

import { useState } from "react";
import Link from "next/link";

type ConsentPath = "adult" | "minor" | null;

export default function ConsentPage() {
  const [path, setPath] = useState<ConsentPath>(null);
  const [acceptedTerms, setAcceptedTerms] = useState(false);
  const [acceptedPrivacy, setAcceptedPrivacy] = useState(false);
  const [guardianRequested, setGuardianRequested] = useState(false);

  return (
    <main dir="rtl" className="min-h-screen bg-[#080e19] text-[#f3f1e9]">
      <header className="border-b border-white/10 bg-[#101a29]/90">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-5 py-5">
          <Link href="/dashboard" className="text-2xl font-bold tracking-widest text-[#53dfd0]">
            OYOON
          </Link>
          <Link
            href="/dashboard"
            className="rounded-xl border border-white/10 px-4 py-2 text-sm text-white/60 transition hover:border-[#53dfd0]/40 hover:text-[#53dfd0]"
          >
            العودة للوحة الطالب
          </Link>
        </div>
      </header>

      <div className="mx-auto max-w-4xl space-y-8 px-5 py-10">
        <section className="text-center">
          <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-2xl border border-[#53dfd0]/20 bg-[#53dfd0]/10 text-3xl text-[#53dfd0]">
            ◈
          </div>
          <p className="mt-5 text-xs tracking-[0.2em] text-[#53dfd0]">
            ACCOUNT CONSENT CENTER
          </p>
          <h1 className="mt-3 text-3xl font-bold md:text-4xl">
            خصوصيتك وموافقتك <span className="text-[#53dfd0]">أولويتنا</span>
          </h1>
          <p className="mx-auto mt-4 max-w-2xl text-sm leading-8 text-white/50">
            نحرص على أن تكون شروط استخدام OYOON واضحة، وأن تتم الموافقات المطلوبة
            بطريقة مناسبة لعمرك وتحمي خصوصيتك.
          </p>
        </section>

        <section className="rounded-2xl border border-white/10 bg-[#101a29] p-6 md:p-8">
          <h2 className="text-xl font-bold">اختر مسار الموافقة</h2>
          <p className="mt-2 text-sm leading-7 text-white/45">
            يعتمد المسار النهائي على تاريخ الميلاد المسجل والتحقق منه في النظام.
            الاختيار هنا للعرض التجريبي فقط.
          </p>

          <div className="mt-6 grid gap-4 sm:grid-cols-2">
            <button
              type="button"
              onClick={() => {
                setPath("adult");
                setGuardianRequested(false);
              }}
              className={`rounded-2xl border p-6 text-right transition ${
                path === "adult"
                  ? "border-[#53dfd0]/50 bg-[#53dfd0]/[0.08]"
                  : "border-white/10 bg-[#080e19] hover:border-white/25"
              }`}
            >
              <span className="text-3xl">👤</span>
              <h3 className="mt-4 font-bold">18 سنة أو أكثر</h3>
              <p className="mt-2 text-sm leading-7 text-white/45">
                مراجعة شروط الاستخدام وسياسة الخصوصية والموافقة عليهما.
              </p>
              <span className="mt-4 inline-block text-xs text-[#53dfd0]">
                اختيار مسار البالغين ←
              </span>
            </button>

            <button
              type="button"
              onClick={() => {
                setPath("minor");
                setAcceptedTerms(false);
                setAcceptedPrivacy(false);
              }}
              className={`rounded-2xl border p-6 text-right transition ${
                path === "minor"
                  ? "border-[#d6b77a]/50 bg-[#d6b77a]/[0.07]"
                  : "border-white/10 bg-[#080e19] hover:border-white/25"
              }`}
            >
              <span className="text-3xl">👨‍👩‍👧</span>
              <h3 className="mt-4 font-bold">دون 18 سنة</h3>
              <p className="mt-2 text-sm leading-7 text-white/45">
                يتطلب الحساب مسار موافقة ولي الأمر والتحقق منها قبل التفعيل.
              </p>
              <span className="mt-4 inline-block text-xs text-[#d6b77a]">
                اختيار مسار ولي الأمر ←
              </span>
            </button>
          </div>
        </section>

        {path === "adult" && (
          <section className="space-y-5 rounded-2xl border border-[#53dfd0]/20 bg-[#101a29] p-6 md:p-8">
            <div>
              <p className="text-xs tracking-widest text-[#53dfd0]">ADULT CONSENT</p>
              <h2 className="mt-2 text-xl font-bold">مراجعة السياسات والموافقة</h2>
              <p className="mt-3 text-sm leading-7 text-white/45">
                يرجى مراجعة المستندات التالية قبل متابعة استخدام المنصة.
              </p>
            </div>

            <article className="rounded-xl border border-white/10 bg-[#080e19] p-5">
              <h3 className="font-semibold">شروط الاستخدام</h3>
              <p className="mt-2 text-sm leading-7 text-white/45">
                توضح شروط الاستخدام مسؤوليات المستخدم، وضوابط استخدام الخدمات
                التعليمية، وحقوق المنصة والمستخدم.
              </p>
              <span className="mt-3 inline-block text-xs text-[#d6b77a]">
                النص القانوني النهائي قيد الاعتماد والنشر.
              </span>
            </article>

            <article className="rounded-xl border border-white/10 bg-[#080e19] p-5">
              <h3 className="font-semibold">سياسة الخصوصية</h3>
              <p className="mt-2 text-sm leading-7 text-white/45">
                توضح سياسة الخصوصية البيانات التي تتم معالجتها وأغراض استخدامها
                وطرق حمايتها وحقوق المستخدم المتعلقة بها.
              </p>
              <span className="mt-3 inline-block text-xs text-[#d6b77a]">
                النص القانوني النهائي قيد الاعتماد والنشر.
              </span>
            </article>

            <label className="flex cursor-pointer items-start gap-3 rounded-xl border border-white/10 p-4">
              <input
                type="checkbox"
                checked={acceptedTerms}
                onChange={(event) => setAcceptedTerms(event.target.checked)}
                className="mt-1 h-4 w-4 accent-[#53dfd0]"
              />
              <span className="text-sm leading-7 text-white/70">
                أقر بأنني راجعت شروط الاستخدام وفهمتها.
              </span>
            </label>

            <label className="flex cursor-pointer items-start gap-3 rounded-xl border border-white/10 p-4">
              <input
                type="checkbox"
                checked={acceptedPrivacy}
                onChange={(event) => setAcceptedPrivacy(event.target.checked)}
                className="mt-1 h-4 w-4 accent-[#53dfd0]"
              />
              <span className="text-sm leading-7 text-white/70">
                أقر بأنني راجعت سياسة الخصوصية وفهمت كيفية معالجة بياناتي.
              </span>
            </label>

            <div className="rounded-xl border border-[#d6b77a]/20 bg-[#d6b77a]/[0.05] p-4">
              <p className="text-sm font-semibold text-[#d6b77a]">مرحلة تجريبية</p>
              <p className="mt-2 text-xs leading-6 text-white/50">
                لم يتم اعتماد النصوص القانونية أو تسجيل موافقتك على الخادم بعد.
                تحديد المربعات لا ينشئ موافقة موثقة ولا يفعّل الحساب.
              </p>
            </div>

            <button
              type="button"
              disabled={!acceptedTerms || !acceptedPrivacy}
              className="w-full cursor-not-allowed rounded-xl bg-[#53dfd0]/20 px-5 py-3 text-sm font-bold text-[#53dfd0]/50"
              title="سيتم تفعيل الإجراء بعد ربط خدمة تسجيل الموافقات والتحقق منها"
            >
              الموافقة والمتابعة — غير مفعّل حالياً
            </button>
          </section>
        )}

        {path === "minor" && (
          <section className="space-y-5 rounded-2xl border border-[#d6b77a]/20 bg-[#101a29] p-6 md:p-8">
            <div>
              <p className="text-xs tracking-widest text-[#d6b77a]">GUARDIAN CONSENT</p>
              <h2 className="mt-2 text-xl font-bold">موافقة ولي الأمر</h2>
              <p className="mt-3 text-sm leading-8 text-white/50">
                إذا كان عمرك أقل من 18 سنة، فإن استخدام الخدمات التي تتطلب موافقة
                ولي الأمر يعتمد على الحصول على موافقة موثقة والتحقق منها.
              </p>
            </div>

            <div className="rounded-xl border border-white/10 bg-[#080e19] p-5">
              <h3 className="font-semibold">كيف ستتم العملية؟</h3>
              <div className="mt-5 space-y-5">
                <div className="flex gap-4">
                  <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-[#d6b77a]/10 text-sm text-[#d6b77a]">1</span>
                  <div>
                    <p className="text-sm font-semibold">تحديد ولي الأمر</p>
                    <p className="mt-1 text-xs leading-6 text-white/45">
                      توفير وسيلة مناسبة لإرسال طلب الموافقة بعد اعتماد آلية التحقق.
                    </p>
                  </div>
                </div>
                <div className="flex gap-4">
                  <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-[#d6b77a]/10 text-sm text-[#d6b77a]">2</span>
                  <div>
                    <p className="text-sm font-semibold">مراجعة المعلومات والسياسات</p>
                    <p className="mt-1 text-xs leading-6 text-white/45">
                      يحصل ولي الأمر على المعلومات اللازمة لفهم الخدمات والبيانات المستخدمة.
                    </p>
                  </div>
                </div>
                <div className="flex gap-4">
                  <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-[#d6b77a]/10 text-sm text-[#d6b77a]">3</span>
                  <div>
                    <p className="text-sm font-semibold">التحقق من الموافقة</p>
                    <p className="mt-1 text-xs leading-6 text-white/45">
                      يتحقق النظام من هوية ولي الأمر ويسجل الموافقة وتاريخها وإصدار السياسة.
                    </p>
                  </div>
                </div>
              </div>
            </div>

            <div className="rounded-xl border border-[#d6b77a]/20 bg-[#d6b77a]/[0.05] p-4">
              <p className="text-sm font-semibold text-[#d6b77a]">حالة مسار الموافقة</p>
              <p className="mt-2 text-xs leading-6 text-white/50">
                {guardianRequested
                  ? "تم تسجيل اختيارك التجريبي. لم يُرسل طلب حقيقي إلى ولي الأمر."
                  : "لم يتم بدء طلب موافقة ولي الأمر بعد."}
              </p>
            </div>

            <button
              type="button"
              onClick={() => setGuardianRequested(true)}
              disabled={guardianRequested}
              className="w-full rounded-xl border border-[#d6b77a]/30 bg-[#d6b77a]/10 px-5 py-3 text-sm font-bold text-[#d6b77a] transition hover:bg-[#d6b77a]/15 disabled:cursor-not-allowed disabled:opacity-50"
            >
              {guardianRequested ? "تم تسجيل الاختيار التجريبي" : "استعراض بدء طلب موافقة ولي الأمر"}
            </button>

            <p className="text-xs leading-6 text-white/35">
              هذا الإجراء تجريبي ولا يرسل رسالة أو يطلب بيانات ولي الأمر أو يغيّر حالة الحساب.
            </p>
          </section>
        )}

        <section className="rounded-2xl border border-white/10 bg-[#101a29] p-5">
          <h2 className="font-semibold">معلومات مهمة</h2>
          <ul className="mt-3 space-y-2 text-sm leading-7 text-white/45">
            <li>• يتم تحديد العمر النهائي اعتماداً على تاريخ الميلاد والتحقق منه في الخادم.</li>
            <li>• لا يمكن تجاوز متطلبات الموافقة بتغيير الاختيار من هذه الصفحة.</li>
            <li>• يجب الاحتفاظ بسجل الموافقات وإصدارات السياسات وتواريخها.</li>
            <li>• قد تتطلب التغييرات الجوهرية في السياسات الحصول على موافقة جديدة.</li>
          </ul>
        </section>

        <p className="pb-3 text-center text-xs text-white/25">
          OYOON · الخصوصية والثقة أساس تجربتك التعليمية
        </p>
      </div>
    </main>
  );
}
