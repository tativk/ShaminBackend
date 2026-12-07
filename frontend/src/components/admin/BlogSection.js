import React, { useEffect, useRef, useState } from "react";
import {
  FiBookOpen,
  FiPlus,
  FiSearch,
  FiEdit3,
  FiTrash2,
  FiArrowRight,
  FiEye,
} from "react-icons/fi";
import { apiRequest } from "../../api";
import originals from "../../data/blogPosts";
import { cover } from "../../data/blogApi";
import "./admin.css";
import "./BlogSection.css";

const labels = {
  lead: "لید",
  paragraph: "پاراگراف",
  heading: "میان‌تیتر",
  quote: "نقل‌قول",
  list: "فهرست",
};
const fields = [
  ["title", "عنوان مقاله", 200],
  ["slug", "نشانی مقاله", 140],
  ["category", "دسته‌بندی", 100],
  ["author", "نویسنده", 120],
  ["date", "تاریخ نمایشی", 40],
  ["reading_time", "زمان مطالعه", 60],
  ["image_caption", "زیرنویس تصویر", 300],
];
const blank = () => ({
  slug: "",
  title: "",
  category: "",
  author: "",
  date: new Date().toLocaleDateString("fa-IR"),
  reading_time: "",
  image: "",
  image_caption: "",
  excerpt: "",
  sections: [{ type: "paragraph", text: "" }],
  is_published: false,
});
const clean = (s) =>
  String(s || "")
    .trim()
    .replace(/ي/g, "ی")
    .replace(/ك/g, "ک")
    .toLowerCase();
const idFor = (title) =>
  clean(title)
    .replace(/[^\p{L}\p{N}_-]+/gu, "-")
    .replace(/^-+|-+$/g, "")
    .slice(0, 140);
const fromOriginal = (p) => ({
  ...blank(),
  ...Object.fromEntries(
    ["slug", "title", "category", "author", "date", "image", "excerpt"].map(
      (k) => [k, p[k]],
    ),
  ),
  reading_time: p.readingTime,
  image_caption: p.imageCaption,
  sections: p.content,
});
const button = (text, action, style = "", disabled = false) => (
  <button
    type="button"
    className={"adm-btn " + style}
    onClick={action}
    disabled={disabled}
  >
    {text}
  </button>
);
export default function BlogSection() {
  const [rows, setRows] = useState([]),
    [loading, setLoading] = useState(true),
    [attempt, retry] = useState(0),
    [loadError, setLoadError] = useState(false);
  const [form, setForm] = useState(null),
    [original, setOriginal] = useState(null),
    [dirty, setDirty] = useState(false),
    [preview, setPreview] = useState(false),
    [busy, setBusy] = useState(false),
    [error, fail] = useState(""),
    [notice, say] = useState("");
  const [q, search] = useState(""),
    [status, filter] = useState("all"),
    [file, setFile] = useState(null),
    [localImage, setLocalImage] = useState("");
  const editor = useRef(null),
    lock = useRef(false);
  useEffect(() => {
    let live = true;
    setLoading(true);
    setLoadError(false);
    apiRequest("/blog-admin/")
      .then((data) => {
        if (!Array.isArray(data)) throw Error();
        if (live) setRows(data);
      })
      .catch(() => {
        if (live) setLoadError(true);
      })
      .finally(() => {
        if (live) setLoading(false);
      });
    return () => {
      live = false;
    };
  }, [attempt]);
  useEffect(() => {
    if (!file) {
      setLocalImage("");
      return;
    }
    const url = URL.createObjectURL(file);
    setLocalImage(url);
    return () => URL.revokeObjectURL(url);
  }, [file]);
  useEffect(() => {
    if (!dirty) return;
    const warn = (e) => {
      e.preventDefault();
      e.returnValue = "";
    };
    window.addEventListener("beforeunload", warn);
    return () => window.removeEventListener("beforeunload", warn);
  }, [dirty]);
  const editing = !!form;
  useEffect(() => {
    if (editing) editor.current?.focus();
  }, [editing]);
  const open = (p, slug = null) => {
    if (
      !Array.isArray(p.sections) ||
      !p.sections.every(
        (b) =>
          b &&
          Object.hasOwn(labels, b.type) &&
          (b.type === "list"
            ? Array.isArray(b.items) &&
              b.items.every((t) => typeof t === "string")
            : typeof b.text === "string"),
      )
    ) {
      fail(
        "قالب متن این مقاله شناخته نشد. برای جلوگیری از از دست رفتن متن، ویرایش باز نشد.",
      );
      return;
    }
    setForm(p);
    setOriginal(slug);
    setFile(null);
    setPreview(false);
    setDirty(false);
    fail("");
    say("");
  };
  const change = (key, value) => {
    setForm((prev) => ({ ...prev, [key]: value }));
    setDirty(true);
    fail("");
  };
  const close = () => {
    if (
      !dirty ||
      window.confirm("تغییرات ذخیره نشده‌اند. از ویرایش خارج می‌شوید؟")
    ) {
      setForm(null);
      setDirty(false);
      setFile(null);
      fail("");
    }
  };
  async function save(published) {
    if (lock.current) return;
    if (original && (!Number.isSafeInteger(form.id) || form.id <= 0)) {
      fail("شناسهٔ مقاله دریافت نشد. مقاله را از فهرست مطالب دوباره باز کنید.");
      return;
    }
    const payload = {};
    for (const [k] of fields) payload[k] = String(form[k] || "").trim();
    payload.slug = payload.slug || idFor(payload.title);
    if (
      !payload.title ||
      !payload.slug ||
      !/^[\p{L}\p{N}_-]+$/u.test(payload.slug)
    ) {
      fail(
        "عنوان و نشانی معتبر وارد کنید. در نشانی از حروف، عدد، زیرخط یا خط تیره استفاده کنید.",
      );
      return;
    }
    if (payload.slug === "upload") {
      fail(
        "نشانی upload برای بارگذاری تصویر رزرو شده است. نشانی دیگری بنویسید.",
      );
      return;
    }
    if (rows.some((r) => r.slug === payload.slug && r.slug !== original)) {
      fail("این نشانی قبلاً استفاده شده است.");
      return;
    }
    payload.sections = form.sections.filter((b) =>
      b.type === "list" ? b.items?.some((t) => t.trim()) : b.text?.trim(),
    );
    if (published && !payload.sections.length) {
      fail("برای انتشار، دست‌کم یک بخش متن بنویسید.");
      return;
    }
    if (
      original &&
      form.is_published &&
      !published &&
      !window.confirm("مقاله از سایت عمومی برداشته و به پیش‌نویس تبدیل شود؟")
    )
      return;
    Object.assign(payload, {
      excerpt: form.excerpt,
      image: form.image,
      is_published: published,
    });
    lock.current = true;
    setBusy(true);
    fail("");
    try {
      if (file) {
        const body = new FormData();
        body.append("image", file);
        const data = await apiRequest("/blog-admin/upload/", {
          method: "POST",
          body,
        });
        if (!data?.url) throw Error("نشانی تصویر دریافت نشد.");
        payload.image = data.url;
        change("image", data.url);
        setFile(null);
      }
      const row = await apiRequest(original ? `/blog-admin/by-id/${form.id}/` : "/blog-admin/", {
        method: original ? "PUT" : "POST",
        body: JSON.stringify(payload),
      });
      setRows((prev) => [
        row,
        ...prev.filter((r) => r.slug !== original && r.slug !== row.slug),
      ]);
      setForm(null);
      setDirty(false);
      say(published ? "مقاله روی سایت منتشر شد." : "پیش‌نویس ذخیره شد.");
    } catch (e) {
      fail(e.message || "ذخیره انجام نشد. دوباره تلاش کنید.");
    } finally {
      lock.current = false;
      setBusy(false);
    }
  }
  async function remove(p) {
    if (lock.current) return;
    if (!Number.isSafeInteger(p.id) || p.id <= 0) {
      fail("شناسهٔ مقاله معتبر نیست. فهرست مطالب را دوباره باز کنید.");
      return;
    }
    if (
      !window.confirm(
        `«${p.title}» برای همیشه حذف شود؟ این کار قابل بازگشت نیست.`,
      )
    )
      return;
    lock.current = true;
    setBusy(true);
    fail("");
    say("");
    try {
      await apiRequest(`/blog-admin/by-id/${p.id}/`, { method: "DELETE" });
      setRows((prev) => prev.filter((r) => r.id !== p.id));
      say("مقاله حذف شد.");
    } catch (e) {
      fail(e.message || "حذف انجام نشد.");
    } finally {
      lock.current = false;
      setBusy(false);
    }
  }
  const visible = rows.filter(
    (p) =>
      (status === "all" || p.is_published === (status === "live")) &&
      clean([p.title, p.category, p.author, p.slug].join(" ")).includes(
        clean(q),
      ),
  );
  const templates = originals.filter(
    (p) => !rows.some((r) => r.slug === p.slug),
  );
  const editBlock = (i, block) =>
    change(
      "sections",
      form.sections.map((old, j) => (j === i ? block : old)),
    );
  return (
    <section className="adm-section sh-blog" dir="rtl">
      <header className="adm-section__head">
        <div>
          <span className="adm-section__kicker">
            <FiBookOpen /> تحریریهٔ شمین
          </span>
          <h2 className="adm-section__title">
            {form
              ? original
                ? "ویرایش مقاله"
                : "مقالهٔ جدید"
              : "مدیریت وبلاگ"}
          </h2>
          <p className="adm-section__desc">
            {form
              ? "نشانی مقاله بعد از ثبت ثابت می‌ماند تا لینک‌های قبلی کار کنند."
              : "از ایده تا انتشار؛ نوشته‌های فروشگاه را اینجا مدیریت کنید."}
          </p>
        </div>
        {form
          ? button(
              <>
                <FiArrowRight /> بازگشت به مطالب
              </>,
              close,
              "",
              busy,
            )
          : button(
              <>
                <FiPlus /> مقالهٔ جدید
              </>,
              () => open(blank()),
              "adm-btn--primary",
              loading || loadError || busy,
            )}
      </header>
      {error && (
        <div role="alert" className="adm-state adm-state--error">
          {error}
        </div>
      )}
      {notice && (
        <p role="status" className="adm-state adm-state--success">
          {notice}
        </p>
      )}
      {!form ? (
        loading ? (
          <p role="status" className="adm-state">
            در حال دریافت مقاله‌ها…
          </p>
        ) : loadError ? (
          <div role="alert" className="adm-state adm-state--error">
            مقاله‌ها دریافت نشدند.{" "}
            {button("تلاش دوباره", () => retry((v) => v + 1))}
          </div>
        ) : (
          <>
            <div className="adm-toolbar">
              <label className="adm-search">
                <FiSearch />
                <input
                  aria-label="جستجوی مقاله"
                  placeholder="عنوان، نویسنده یا دسته‌بندی…"
                  value={q}
                  onChange={(e) => search(e.target.value)}
                />
              </label>
              <div className="adm-filters">
                {[
                  ["all", "همه", rows.length],
                  [
                    "live",
                    "منتشرشده",
                    rows.filter((p) => p.is_published).length,
                  ],
                  [
                    "draft",
                    "پیش‌نویس",
                    rows.filter((p) => !p.is_published).length,
                  ],
                ].map(([id, label, n]) => (
                  <button
                    key={id}
                    aria-pressed={status === id}
                    className={
                      "adm-btn " + (status === id ? "adm-btn--active" : "")
                    }
                    onClick={() => filter(id)}
                  >
                    {label} · {n.toLocaleString("fa-IR")}
                  </button>
                ))}
              </div>
            </div>
            <div className="adm-panel">
              {!visible.length ? (
                <p className="adm-state">
                  {rows.length
                    ? "مطلبی با این جست‌وجو و فیلتر پیدا نشد."
                    : "هنوز مقاله‌ای ثبت نشده؛ یک مقاله بسازید یا از مطالب قبلی انتخاب کنید."}
                </p>
              ) : (
                visible.map((p) => (
                  <article className="sh-blog-row" key={p.slug}>
                    <img src={cover(p.image)} alt="" />
                    <div>
                      <strong>{p.title}</strong>
                      <small>
                        {[p.category, p.author, p.date]
                          .filter(Boolean)
                          .join(" · ")}
                      </small>
                    </div>
                    <span
                      className={
                        "adm-badge adm-badge--" +
                        (p.is_published ? "green" : "gold")
                      }
                    >
                      {p.is_published ? "منتشرشده" : "پیش‌نویس"}
                    </span>
                    <div className="adm-actions">
                      {button(
                        <>
                          <FiEdit3 /> ویرایش
                        </>,
                        () => open(p, p.slug),
                        "",
                        busy,
                      )}
                      {button(
                        <>
                          <FiTrash2 /> حذف
                        </>,
                        () => remove(p),
                        "adm-btn--danger-soft",
                        busy,
                      )}
                    </div>
                  </article>
                ))
              )}
            </div>
            {!!templates.length && (
              <details className="adm-panel">
                <summary>
                  انتقال مطالب قبلی سایت (
                  {templates.length.toLocaleString("fa-IR")})
                </summary>
                <p>
                  عنوان را انتخاب کنید، پیش‌نمایش را ببینید و با همان نشانی
                  منتشر کنید. هیچ مطلبی خودکار منتقل نمی‌شود.
                </p>
                <div className="adm-actions">
                  {templates.map((p) => (
                    <button
                      disabled={busy}
                      className="adm-btn"
                      key={p.slug}
                      onClick={() => open(fromOriginal(p))}
                    >
                      {p.title}
                    </button>
                  ))}
                </div>
              </details>
            )}
          </>
        )
      ) : (
        <>
          <fieldset className="adm-panel sh-blog-editor" disabled={busy}>
            <legend ref={editor} tabIndex={-1}>
              شناسنامهٔ مقاله
            </legend>
            <div className="adm-form__grid">
              {fields.map(([k, label, max]) => (
                <label className="adm-field" key={k}>
                  {label}
                  <input
                    maxLength={max}
                    value={form[k] || ""}
                    readOnly={k === "slug" && !!original}
                    dir={k === "slug" ? "auto" : undefined}
                    placeholder={
                      k === "slug"
                        ? "خالی بماند، از عنوان ساخته می‌شود"
                        : undefined
                    }
                    onChange={(e) => change(k, e.target.value)}
                  />
                </label>
              ))}
              <label className="adm-field">
                تصویر جلد · حداکثر ۵ مگابایت
                <input
                  type="file"
                  accept="image/jpeg,image/png,image/webp,image/gif"
                  onChange={(e) => {
                    const f = e.target.files[0];
                    if (!f) return;
                    if (
                      ![
                        "image/jpeg",
                        "image/png",
                        "image/webp",
                        "image/gif",
                      ].includes(f.type) ||
                      f.size > 5 * 1024 * 1024
                    ) {
                      fail(
                        "یک تصویر JPG، PNG، GIF یا WebP تا ۵ مگابایت انتخاب کنید.",
                      );
                      e.target.value = "";
                      return;
                    }
                    setFile(f);
                    setDirty(true);
                    fail("");
                  }}
                />
              </label>
            </div>
            {(file || form.image) && (
              <img
                className="sh-blog-cover"
                src={localImage || cover(form.image)}
                alt="جلد انتخاب‌شده"
              />
            )}
            <label className="adm-field">
              چکیده
              <textarea
                rows="2"
                value={form.excerpt}
                onChange={(e) => change("excerpt", e.target.value)}
              />
            </label>
          </fieldset>
          <fieldset disabled={busy} className="adm-panel sh-blog-editor">
            <legend>متن مقاله</legend>
            {form.sections.map((b, i) => (
              <div key={i} className="sh-blog-block">
                <div className="adm-actions">
                  <label>
                    بخش {(i + 1).toLocaleString("fa-IR")}{" "}
                    <select
                      value={b.type}
                      onChange={(e) => {
                        const type = e.target.value,
                          text =
                            b.type === "list" ? b.items.join("\n") : b.text;
                        editBlock(
                          i,
                          type === "list"
                            ? { type, items: text.split("\n") }
                            : { type, text },
                        );
                      }}
                    >
                      {Object.entries(labels).map(([k, v]) => (
                        <option value={k} key={k}>
                          {v}
                        </option>
                      ))}
                    </select>
                  </label>
                  {button("حذف بخش", () => {
                    if (
                      !(b.text || b.items?.join("")) ||
                      window.confirm("این بخش از متن حذف شود؟")
                    )
                      change(
                        "sections",
                        form.sections.filter((_, j) => i !== j),
                      );
                  })}
                </div>
                <textarea
                  aria-label={"متن بخش " + (i + 1)}
                  rows={b.type === "heading" ? 1 : 4}
                  placeholder={
                    b.type === "list" ? "هر مورد در یک خط" : "متن این بخش…"
                  }
                  value={b.type === "list" ? b.items.join("\n") : b.text}
                  onChange={(e) =>
                    editBlock(
                      i,
                      b.type === "list"
                        ? { ...b, items: e.target.value.split("\n") }
                        : { ...b, text: e.target.value },
                    )
                  }
                />
              </div>
            ))}
            {button("+ افزودن بخش", () =>
              change("sections", [
                ...form.sections,
                { type: "paragraph", text: "" },
              ]),
            )}
          </fieldset>
          <div className="adm-actions">
            {button(
              <>
                <FiEye /> {preview ? "بستن پیش‌نمایش" : "پیش‌نمایش"}
              </>,
              () => setPreview(!preview),
            )}
          </div>
          {preview && (
            <article className="adm-panel sh-blog-preview">
              <small>پیش‌نمایش محتوا · {form.category}</small>
              <h1>{form.title || "بدون عنوان"}</h1>
              <p>{form.excerpt}</p>
              {(form.image || file) && (
                <figure>
                  <img src={localImage || cover(form.image)} alt="" />
                  <figcaption>{form.image_caption}</figcaption>
                </figure>
              )}
              {form.sections.map((b, i) =>
                b.type === "list" ? (
                  <ul key={i}>
                    {b.items.map((t, j) => (
                      <li key={j}>{t}</li>
                    ))}
                  </ul>
                ) : (
                  React.createElement(
                    b.type === "heading"
                      ? "h2"
                      : b.type === "quote"
                        ? "blockquote"
                        : "p",
                    { key: i },
                    b.text,
                  )
                ),
              )}
            </article>
          )}
          <footer className="adm-panel sh-blog-save">
            <small role="status">
              {busy
                ? "در حال ذخیره…"
                : dirty
                  ? "تغییرات هنوز ذخیره نشده‌اند"
                  : "فقط مطالب منتشرشده در سایت دیده می‌شوند"}
            </small>
            <div className="adm-actions">
              {button(
                original && form.is_published
                  ? "تبدیل به پیش‌نویس"
                  : "ذخیرهٔ پیش‌نویس",
                () => save(false),
                "",
                busy,
              )}
              {button(
                original && form.is_published
                  ? "ذخیرهٔ تغییرات و انتشار"
                  : "انتشار مقاله",
                () => save(true),
                "adm-btn--primary",
                busy,
              )}
            </div>
          </footer>
        </>
      )}
    </section>
  );
}
