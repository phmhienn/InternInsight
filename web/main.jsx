import React, { useState as state, useEffect as effect, useRef } from "react";
import { createRoot } from "react-dom/client";
import {
  Activity,
  CalendarDays,
  ChartNoAxesCombined,
  ShieldCheck,
  LogOut,
  ChevronRight,
  ChevronLeft,
  X,
  Plus,
  LockKeyhole,
  ClipboardList,
  Moon,
  ScanLine,
  ChevronDown,
  CalendarCheck,
  History,
  ArrowRight,
  RefreshCw,
  CloudUpload,
} from "lucide-react";
import Files from "./Files";
import Results, { phase } from "./Results";
import "./styles.css";
import Dashboard from "./Dashboard";
import { Profiles } from "./ReportActions";
import "./dashboard.css";

const roles = {
  ADMIN: "Quản trị viên",
  PARTICIPANT: "Người tham gia",
};
const statuses = { DRAFT: "Bản nháp", RUNNING: "Đang mở", CLOSED: "Đã đóng" };
const labels = {
  FOCUS: "Focus",
  SLEEP: "Sleep",
  PRE: "Trước buổi",
  BASELINE: "Bảng hỏi nền",
};
const sounds = {
  SOUND: "Có âm thanh",
  NO_SOUND: "Không âm thanh",
  UNKNOWN: "Chưa xác định",
};
const fmt = (d) => d.split("-").reverse().join("/");
function localInstant(value, zone) {
  const wall = Date.parse(value + "Z");
  let instant = wall;
  for (let pass = 0; pass < 2; pass++) {
    instant += wall - Date.parse(iso(new Date(instant), zone) + "Z");
  }
  if (iso(new Date(instant), zone) !== value)
    throw Error("Giờ này không tồn tại trong múi giờ đã chọn.");
  return new Date(instant).toISOString();
}
function iso(time, zone = "Asia/Ho_Chi_Minh") {
  const parts = new Intl.DateTimeFormat("sv-SE", {
    timeZone: zone,
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    hourCycle: "h23",
  }).format(time);
  return parts.replace(" ", "T");
}
const today = () => iso(new Date()).slice(0, 10);
const shift = (d, n) =>
  new Date(Date.parse(d) + n * 86400000).toISOString().slice(0, 10);
const makeOpts = (obj) =>
  Object.entries(obj).map(([k, v]) => (
    <option key={k} value={k}>
      {v}
    </option>
  ));
const inputData = (f) => Object.fromEntries(new FormData(f));
const field = (
  label,
  name,
  type = "text",
  val = "",
  required = true,
  props = {},
) => (
  <label>
    {label}
    {required ? " *" : ""}
    <input
      type={type}
      name={name}
      required={required}
      defaultValue={val}
      {...props}
    />
  </label>
);
const choice = (label, name, opts, val) => (
  <label>
    {label}
    <select name={name} defaultValue={val}>
      {makeOpts(opts)}
    </select>
  </label>
);
let csrf;
async function api(path, body, method = body ? "POST" : "GET") {
  if (!csrf && body) csrf = (await api("/auth/csrf")).token;
  const request = {
    method,
    headers: body
      ? {
          "Content-Type": "application/json",
          "X-CSRF-Token": csrf,
          "Idempotency-Key": crypto.randomUUID(),
        }
      : {},
    body: body ? JSON.stringify(body) : undefined,
  };
  let response;
  try {
    response = await fetch("/api/v1" + path, request);
  } catch {
    // Keep the original idempotency key when the response is lost.
    if (!body || path.includes("/auth/") || path === "/me/change-password")
      throw Error("Không kết nối được tới máy chủ.");
    response = await fetch("/api/v1" + path, request);
  }
  if (response.status === 204) return;
  const result = await response.json();
  if (!response.ok) {
    if (response.status === 401) window.dispatchEvent(new Event("signedOut"));
    if (result.code === "CSRF") csrf = null;
    throw Object.assign(
      new Error(result.title || "Không thể thực hiện yêu cầu."),
      { status: response.status },
    );
  }
  return result;
}
async function list(path) {
  const items = [];
  for (let page = 0; ; page++) {
    const r = await api(
      path + (path.includes("?") ? "&" : "?") + "size=100&page=" + page,
    );
    items.push(...r.items);
    if (items.length >= r.total || !r.items.length) return items;
  }
}
function Brand() {
  return (
    <div className="brand">
      <i>
        <Activity />
      </i>
      PulseLab
    </div>
  );
}
function Form({ submit, children, action = "Lưu thay đổi" }) {
  const [err, setErr] = state(""),
    [busy, setBusy] = state(false);
  return (
    <form
      onSubmit={async (e) => {
        e.preventDefault();
        if (busy) return;
        setBusy(true);
        setErr("");
        try {
          await submit(inputData(e.currentTarget));
        } catch (e) {
          setErr(e.message);
        } finally {
          setBusy(false);
        }
      }}
    >
      {children}
      {err && (
        <div className="error" role="alert">
          {err}
        </div>
      )}
      <button className="primary" disabled={busy}>
        {busy ? "Đang lưu…" : action}
        <ArrowRight size={17} />
      </button>
    </form>
  );
}
function Dialog({ title, children, close }) {
  const ref = useRef();
  effect(() => {
    ref.current.showModal();
  }, []);
  return (
    <dialog ref={ref} onCancel={close} aria-label={title}>
      <div className="split">
        <h2>{title}</h2>
        <button aria-label="Đóng" onClick={close}>
          <X size={19} />
        </button>
      </div>
      {children}
    </dialog>
  );
}
function Password({ done }) {
  return (
    <Form
      action="Đổi mật khẩu"
      submit={async (data) => {
        await api("/me/change-password", data);
        done();
      }}
    >
      <p>Đổi mật khẩu sẽ kết thúc các phiên đăng nhập hiện tại.</p>
      {field("Mật khẩu hiện tại", "currentPassword", "password")}
      {field(
        "Mật khẩu mới · từ 10 ký tự",
        "newPassword",
        "password",
        "",
        true,
        { minLength: 10 },
      )}
    </Form>
  );
}
function Login({ user, change, logout }) {
  return (
    <main className="landing">
      <div className="intro">
        <Brand />
        <div>
          <div className="kicker">NHẬT KÝ NGHIÊN CỨU</div>
          <h1>
            Theo dõi từng
            <br />
            phiên thử nghiệm.
          </h1>
          <p>
            Lên lịch đo, ghi nhận phiên Focus và Sleep, lưu khảo sát trước và
            sau mỗi buổi.
          </p>
        </div>
        <div className="wave">
          <svg viewBox="0 0 560 110" aria-hidden="true">
            {[0, 1, 2, 3, 4, 5].map((k) => (
              <path
                key={k}
                fill="none"
                stroke={k < 3 ? "#a794ff" : "#75e1ce"}
                strokeWidth="2"
                opacity={1 - k * 0.08}
                d={
                  "M0 55 " +
                  Array.from(
                    { length: 280 },
                    (_, i) =>
                      "L" +
                      i * 2 +
                      " " +
                      (55 +
                        Math.sin(i * 0.086 + k * 0.33) *
                          Math.sin(i * 0.022) *
                          46),
                  ).join(" ")
                }
              />
            ))}
          </svg>
        </div>
        <small>PulseLab · Môi trường thử nghiệm cục bộ</small>
      </div>
      <section className="login">
        <div>
          <span className="tile">
            <LockKeyhole />
          </span>
          {user ? (
            <>
              <h2>Đổi mật khẩu tạm</h2>
              <Password done={logout} />
              <button onClick={logout}>Đăng xuất</button>
            </>
          ) : (
            <>
              <h2>Đăng nhập</h2>
              <p>Sử dụng tài khoản được cấp cho nghiên cứu.</p>
              <Form
                action="Đăng nhập"
                submit={async (data) =>
                  change((await api("/auth/login", data)).user)
                }
              >
                {field("Tên đăng nhập", "username", "text", "", true, {
                  autoComplete: "username",
                })}
                {field("Mật khẩu", "password", "password", "", true, {
                  autoComplete: "current-password",
                })}
              </Form>
            </>
          )}
          <div className="hint">
            Chỉ sử dụng thông tin thử nghiệm. Dữ liệu được lưu trên máy này.
          </div>
        </div>
      </section>
    </main>
  );
}
function Calendar({ date, setDate, days }) {
  const month = date.slice(0, 7),
    first = month + "-01",
    offset = (new Date(first).getUTCDay() + 6) % 7;
  return (
    <section className="card cal">
      <div className="split">
        <h2>
          Tháng {+month.slice(5)}, {month.slice(0, 4)}
        </h2>
        <div className="row">
          <button
            aria-label="Tháng trước"
            onClick={() => setDate(shift(first, -1))}
          >
            <ChevronLeft />
          </button>
          <button
            aria-label="Tháng sau"
            onClick={() => setDate(shift(first, 32).slice(0, 7) + "-01")}
          >
            <ChevronRight />
          </button>
        </div>
      </div>
      <div
        className="calendar"
        role="group"
        aria-label="Lịch ngày đo. Dùng phím mũi tên và Enter để chọn ngày."
        onKeyDown={(ev) => {
          const step = {
            ArrowLeft: -1,
            ArrowRight: 1,
            ArrowUp: -7,
            ArrowDown: 7,
          }[ev.key];
          if (!step) return;
          ev.preventDefault();
          const buttons = [...ev.currentTarget.querySelectorAll("button")];
          buttons[buttons.indexOf(ev.target) + step]?.focus();
        }}
      >
        {"T2 T3 T4 T5 T6 T7 CN".split(" ").map((t) => (
          <b key={t}>{t}</b>
        ))}
        {Array.from({ length: 42 }, (_, i) => {
          const d = shift(first, i - offset),
            day = days.filter((x) => x.experimentDate === d);
          return (
            <button
              key={d}
              aria-label={fmt(d)}
              aria-description={
                day
                  .filter((r) => r.sessions.length || r.expectedCount)
                  .map(
                    (r) =>
                      labels[r.sessionType] +
                      " · " +
                      r.sessions.length +
                      " phiên, lịch " +
                      (r.expectedCount || 0),
                  )
                  .join(". ") || "Chưa có lịch"
              }
              tabIndex={date === d ? 0 : -1}
              aria-pressed={date === d}
              className={
                d === date
                  ? "chosen"
                  : d.startsWith(month)
                    ? d === today()
                      ? "now"
                      : ""
                    : "outside"
              }
              onClick={() => setDate(d)}
            >
              {+d.slice(-2)}
              <span>
                {day
                  .filter((r) => r.sessions.length || r.expectedCount)
                  .map((r) => (
                    <i
                      key={r.sessionType}
                      className={
                        r.sessionType + (r.sessions.length ? "" : " hollow")
                      }
                    />
                  ))}
              </span>
            </button>
          );
        })}
      </div>
      <div className="split legend">
        <span>
          <i className="FOCUS" /> Focus
        </span>
        <span>
          <i className="SLEEP" /> Sleep
        </span>
        <span>
          <i className="FOCUS hollow" /> Theo lịch
        </span>
      </div>
      <button className="outline full" onClick={() => setDate(today())}>
        Về hôm nay
      </button>
    </section>
  );
}
function SessionForm({ s, ctx, done }) {
  const { study, e, date } = ctx,
    r = s?.currentRevision,
    zone = r?.timezone || study.defaultTimezone;
  const [kind, setKind] = state(s?.sessionType || "FOCUS");
  const [day, setDay] = state(date);
  return (
    <Form
      action={s ? "Lưu phiên bản mới" : "Xác nhận tạo phiên"}
      submit={async (data) => {
        const { start, end, overnight, reason, device, condition } = data;
        const tm = (d, t) => (t ? localInstant(d + "T" + t, zone) : null);
        const fields = {
          experimentDate: day,
          timezone: zone,
          audio: { ...r?.audio, condition },
          deviceModel: device.trim() || null,
          startedAt: tm(day, start),
          endedAt: tm(overnight ? shift(day, 1) : day, end),
        };
        if (end && (!start || fields.endedAt <= fields.startedAt))
          throw Error(
            "Kiểm tra giờ bắt đầu và kết thúc. Chọn hôm sau nếu đo qua đêm.",
          );
        if (s)
          await api(
            "/sessions/" + s.id + "/metadata",
            { fields, changeReason: reason, version: s.version },
            "PATCH",
          );
        else
          await api("/sessions", {
            ...fields,
            sessionType: kind,
            studyId: study.id,
            participantId: e.participantId,
          });
        done(day);
      }}
    >
      <div className="hint">
        {study.name} · {zone}
        <br />
        Người đo <b>{e.participantCode}</b> · Người thao tác{" "}
        <b>{ctx.user.username}</b>
      </div>
      {!s && (
        <div className="tabs">
          {["FOCUS", "SLEEP"].map((k) => (
            <button
              type="button"
              key={k}
              aria-pressed={kind === k}
              className={kind === k ? "active" : ""}
              onClick={() => setKind(k)}
            >
              {k === "FOCUS" ? <ScanLine /> : <Moon />}
              {labels[k]}
            </button>
          ))}
        </div>
      )}
      <div className="fields">
        <label>
          Ngày thử nghiệm *
          <input
            type="date"
            value={day}
            onChange={(ev) => setDay(ev.target.value)}
            required
          />
        </label>
        {choice(
          "Âm thanh *",
          "condition",
          sounds,
          r?.audio.condition || "UNKNOWN",
        )}
        {field(
          "Giờ bắt đầu",
          "start",
          "time",
          r?.startedAt?.slice(11, 16),
          false,
        )}
        {field("Giờ kết thúc", "end", "time", r?.endedAt?.slice(11, 16), false)}
      </div>
      <label className="check">
        <input
          type="checkbox"
          name="overnight"
          defaultChecked={!!r?.endedAt && r.endedAt.slice(0, 10) > date}
        />
        Kết thúc vào hôm sau
      </label>
      {field("Thiết bị", "device", "text", r?.deviceModel || "", false)}
      {s && field("Lý do sửa", "reason")}
      <strong>
        {e.participantCode} · {labels[kind]} · {day ? fmt(day) : "Chọn ngày"}
      </strong>
    </Form>
  );
}
function Timeline({ s }) {
  const [items, set] = state([]),
    [err, error] = state("");
  effect(() => {
    list("/sessions/" + s.id + "/revisions")
      .then(set)
      .catch((e) => error(e.message));
  }, []);
  return (
    <div>
      {err}
      {items.map((r) => (
        <div key={r.id} className="entry">
          <strong>
            v{r.revisionNo} · {fmt(r.experimentDate)} · {r.createdByName}
          </strong>
          <p>
            {r.startedAt?.slice(11, 16) || "—"} →{" "}
            {r.endedAt?.slice(0, 16).replace("T", " ") || "—"} ·{" "}
            {sounds[r.audio.condition]} · {r.deviceModel || "Chưa rõ thiết bị"}
          </p>
          {r.changeReason}
          <small>{new Date(r.createdAt).toLocaleString("vi-VN")}</small>
        </div>
      ))}
    </div>
  );
}
function Survey({ kind, s, previous, ctx, done }) {
  const { e, surveys, templates, study, date } = ctx;
  const t = templates.find((t) => t.kind === kind);
  const [audio, setAudio] = state(previous?.answers.audio),
    [awake, setAwake] = state(previous?.answers.awake);
  const zone = study.defaultTimezone;
  const start = s?.currentRevision.startedAt;
  const options = surveys.filter(
    (x) =>
      x.kind === "PRE" &&
      start &&
      Date.parse(start) >= Date.parse(x.recordedAt) &&
      Date.parse(start) - Date.parse(x.recordedAt) <= 21600000,
  );
  return (
    <Form
      action="Lưu phiếu"
      submit={async (data) => {
        const { recordedAt, priorId, ...answers } = data;
        for (const [k, , type] of t.questions) {
          if (!answers[k]) delete answers[k];
          else if (
            typeof type === "number" ||
            ["hours", "minutes", "count"].includes(type)
          )
            answers[k] = Number(answers[k]);
        }
        if (awake === "Không") answers.times = 0;
        if (!Object.keys(answers).length)
          throw Error("Cần ít nhất một câu trả lời.");
        await api("/enrollments/" + e.id + "/surveys", {
          kind,
          templateVersion: t.version,
          experimentDate: kind === "BASELINE" ? null : date,
          sessionId: s?.id,
          priorId: priorId || null,
          replacesId: previous?.id,
          recordedAt: localInstant(recordedAt, zone),
          answers,
        });
        done(date);
      }}
    >
      <div className="hint">
        {e.participantCode} · {labels[kind]} · {s?.sessionCode || study.name}
        <br />
        {kind === "BASELINE"
          ? "1 ít khi, 5 thường xuyên"
          : "Thang 1–10 từ thấp đến cao. Để trống nếu chưa rõ."}
      </div>
      {field(
        "Thời điểm trả lời · " + zone,
        "recordedAt",
        "datetime-local",
        iso(previous ? new Date(previous.recordedAt) : new Date(), zone),
      )}
      {s &&
        choice(
          "Phiếu trong 6 giờ trước",
          "priorId",
          {
            "": "Chưa ghép",
            ...Object.fromEntries(
              options.map((x) => [
                x.id,
                iso(new Date(x.recordedAt), zone).replace("T", " "),
              ]),
            ),
          },
          previous?.priorId || "",
        )}
      <div className="fields">
        {t.questions.map(([k, q, type]) => {
          const v = previous?.answers[k] ?? "";
          if (
            (k === "help" && audio !== "Có") ||
            (k === "times" && awake !== "Có")
          )
            return null;
          const opts = Array.isArray(type)
            ? type
            : type === "yes"
              ? ["Có", "Không", "Chưa rõ"]
              : typeof type === "number"
                ? Array.from({ length: type }, (_, i) => i + 1)
                : null;
          return (
            <label key={k}>
              {q}
              {opts ? (
                <select
                  name={k}
                  defaultValue={v}
                  onChange={(ev) => {
                    if (k === "audio") setAudio(ev.target.value);
                    if (k === "awake") setAwake(ev.target.value);
                  }}
                >
                  <option value="">Chưa trả lời</option>
                  {opts.map((o) => (
                    <option key={o}>{o}</option>
                  ))}
                </select>
              ) : (
                <input
                  name={k}
                  defaultValue={v}
                  type={type === "time" ? "time" : "number"}
                  min={type === "time" ? undefined : 0}
                  step={type === "hours" ? 0.1 : undefined}
                />
              )}
            </label>
          );
        })}
      </div>
    </Form>
  );
}
function AuditLog({ initial }) {
  const [data, set] = state(initial),
    [err, error] = state("");
  async function show(n) {
    try {
      set(await api("/audit-logs?page=" + n + "&size=8"));
      error("");
    } catch (e) {
      error(e.message);
    }
  }
  return (
    <section className="card">
      <h2>Nhật ký thao tác</h2>
      {data.items.map((l) => (
        <div className="entry" key={l.id}>
          <b>{l.username}</b> · {l.action}
          <small>
            {new Date(l.occurredAt).toLocaleString("vi-VN")} ·{" "}
            {l.metadata.sessionCode || l.targetId.slice(0, 8)}
          </small>
          {l.metadata.reason}
        </div>
      ))}
      {!data.total && <p>Chưa có thao tác.</p>}
      {data.total > 8 && (
        <div className="split">
          <button disabled={!data.page} onClick={() => show(data.page - 1)}>
            Trang trước
          </button>
          <small>
            {data.page + 1} / {Math.ceil(data.total / 8)}
          </small>
          <button
            disabled={(data.page + 1) * 8 >= data.total}
            onClick={() => show(data.page + 1)}
          >
            Trang sau
          </button>
        </div>
      )}
      {err && <p className="error">{err}</p>}
    </section>
  );
}
function Admin({ ctx, open, done }) {
  const { study, e, users, participants, date, schedule, logs, user } = ctx;
  const submit = (title, path, children, fn = (d) => d, method = "POST") =>
    open(
      title,
      <Form
        submit={async (d) => {
          await api(path, fn(d), method);
          done(date);
        }}
      >
        {children}
      </Form>,
    );
  const optionMap = (rows, key = "username") =>
    Object.fromEntries(rows.map((x) => [x.id, x[key]]));
  const studyPath = "/studies/" + study?.id,
    path = "/enrollments/" + e?.id;
  const action =
    study &&
    { DRAFT: "start", CLOSED: "reopen", RUNNING: "close" }[study.status];
  const caption = {
    start: "Mở nghiên cứu",
    close: "Đóng nghiên cứu",
    reopen: "Mở lại",
  }[action];
  return (
    <div className="admin">
      <section className="card">
        <div className="split">
          <h2>Nghiên cứu</h2>
          <button
            className="outline"
            onClick={() =>
              submit(
                "Nghiên cứu mới",
                "/studies",
                <>
                  {field("Mã nghiên cứu", "code")}
                  {field("Tên nghiên cứu", "name")}
                  {choice("Múi giờ", "defaultTimezone", {
                    "Asia/Ho_Chi_Minh": "Việt Nam · UTC+7",
                    UTC: "UTC",
                  })}
                </>,
              )
            }
          >
            + Tạo mới
          </button>
        </div>
        {study && (
          <div className="entry">
            <b>
              {study.name} · {statuses[study.status]}
            </b>
            <div className="row">
              <button
                onClick={() =>
                  submit(
                    caption,
                    studyPath + "/" + action,
                    <>
                      <p>{study.name}</p>
                      {action === "reopen" && field("Lý do", "reason")}
                    </>,
                    (d) => ({ ...d, version: study.version }),
                  )
                }
              >
                {caption}
              </button>
              <button
                onClick={() =>
                  submit(
                    "Ghi danh",
                    studyPath + "/participants",
                    choice(
                      "Mã người",
                      "participantId",
                      optionMap(participants, "participantCode"),
                    ),
                  )
                }
              >
                Ghi danh
              </button>
            </div>
          </div>
        )}
        <button
          className="outline full"
          onClick={() =>
            submit(
              "Thêm người tham gia",
              "/participants",
              <>
                {field("Mã người", "participantCode")}
                {choice("Tài khoản liên kết", "linkedUserId", {
                  "": "Chưa có tài khoản",
                  ...optionMap(
                    users.filter(
                      (x) =>
                        x.role === "PARTICIPANT" &&
                        !participants.some((p) => p.linkedUserId === x.id),
                    ),
                  ),
                })}
              </>,
              (d) => ({ ...d, linkedUserId: d.linkedUserId || null }),
            )
          }
        >
          Thêm người tham gia
        </button>
      </section>
      <section className="card">
        <h2>Lịch đo · {e?.participantCode || "—"}</h2>
        {e && (
          <button
            className="outline full"
            onClick={() =>
              submit(
                "Lịch đo · " + e.participantCode,
                path + "/schedule",
                <>
                  {field("Ngày", "day", "date", date)}
                  {choice("Loại đo", "kind", {
                    FOCUS: "Focus",
                    SLEEP: "Sleep",
                  })}
                  {field(
                    "Số phiên · 0 để bỏ lịch",
                    "count",
                    "number",
                    1,
                    true,
                    { min: 0, max: 1000 },
                  )}
                </>,
                (d) => {
                  const items = schedule.items.filter(
                    (x) =>
                      x.experimentDate !== d.day || x.sessionType !== d.kind,
                  );
                  if (+d.count)
                    items.push({
                      experimentDate: d.day,
                      sessionType: d.kind,
                      expectedCount: +d.count,
                    });
                  return { version: schedule.version, items };
                },
                "PUT",
              )
            }
          >
            Đặt lịch kỳ vọng
          </button>
        )}
      </section>
      <section className="card">
        <div className="split">
          <h2>Tài khoản</h2>
          <button
            className="outline"
            onClick={() =>
              submit(
                "Cấp tài khoản",
                "/users",
                <>
                  {field("Tên đăng nhập", "username")}
                  {choice("Vai trò", "role", roles, "PARTICIPANT")}
                  {field(
                    "Mật khẩu tạm",
                    "temporaryPassword",
                    "password",
                    "",
                    true,
                    { minLength: 10 },
                  )}
                </>,
              )
            }
          >
            + Tạo mới
          </button>
        </div>
        {users.map((u) => (
          <div key={u.id} className="entry split">
            <span>
              <strong>{u.username}</strong>
              <small>
                {roles[u.role]} {u.active ? "" : "· Đã khóa"}
              </small>
            </span>
            {u.id !== user.id && (
              <div className="row">
                <button
                  onClick={() =>
                    submit(
                      "Đặt lại mật khẩu · " + u.username,
                      "/users/" + u.id + "/reset-password",
                      field(
                        "Mật khẩu tạm",
                        "temporaryPassword",
                        "password",
                        "",
                        true,
                        { minLength: 10 },
                      ),
                      (d) => ({ ...d, version: u.version }),
                    )
                  }
                >
                  Đặt lại
                </button>
                <button
                  onClick={() =>
                    submit(
                      "Cập nhật tài khoản",
                      "/users/" + u.id,
                      <p>
                        {u.active ? "Khóa" : "Mở khóa"} {u.username}?
                      </p>,
                      () => ({ version: u.version, active: !u.active }),
                      "PATCH",
                    )
                  }
                >
                  {u.active ? "Khóa" : "Mở khóa"}
                </button>
              </div>
            )}
          </div>
        ))}
      </section>
      {study && <Profiles key={study.id} api={api} study={study} />}
      <AuditLog initial={logs} />
    </div>
  );
}

function Workspace({ user, logout }) {
  const key = "pulse-day-" + user.id;
  const [saved] = state(() => JSON.parse(sessionStorage.getItem(key) || "{}"));
  const [ctx, setCtx] = state(null),
    [date, setDate] = state(saved.date || today()),
    [studyId, setStudy] = state(saved.studyId || ""),
    [eid, setE] = state(saved.eid || "");
  const [modal, setModal] = state(null),
    [rev, refresh] = state(0),
    [err, setErr] = state(""),
    [view, setView] = state("day");
  const [busy, setBusy] = state(true);
  const admin = user.role === "ADMIN",
    participant = user.role === "PARTICIPANT";
  const open = (title, body) => setModal({ title, body });
  const done = (d) => {
    setModal(null);
    setDate(d);
    refresh((x) => x + 1);
  };
  effect(() => {
    let active = true;
    setBusy(true);
    setErr("");
    async function read() {
      const studies = await list("/studies");
      const study = studies.find((s) => s.id === studyId) || studies[0];
      const people = study
        ? await list("/studies/" + study.id + "/participants")
        : [];
      const e = people.find((x) => x.id === eid) || people[0];
      const base = {
        user,
        studies,
        study,
        people,
        e,
        date,
        days: [],
        sessions: [],
        templates: [],
        surveys: [],
      };
      if (e) {
        const scope =
          "studyId=" + study.id + "&participantId=" + e.participantId;
        const from = date.slice(0, 7) + "-01",
          to = shift(shift(from, 32).slice(0, 7) + "-01", -1);
        const [cal, items] = await Promise.all([
          api("/calendar?" + scope + "&from=" + from + "&to=" + to),
          list("/sessions?" + scope + "&experimentDate=" + date),
        ]);
        base.days = cal.days;
        base.sessions = items;
        if (participant)
          [base.templates, base.surveys] = await Promise.all([
            api("/survey-templates"),
            api("/enrollments/" + e.id + "/surveys"),
          ]);
        if (admin)
          base.schedule = await api("/enrollments/" + e.id + "/schedule");
      }
      if (admin)
        [base.users, base.participants, base.logs] = await Promise.all([
          list("/users"),
          list("/participants"),
          api("/audit-logs?size=8"),
        ]);
      return base;
    }
    read()
      .then((data) => {
        if (active) {
          setCtx(data);
          sessionStorage.setItem(
            key,
            JSON.stringify({ date, studyId: data.study?.id, eid: data.e?.id }),
          );
        }
      })
      .catch((e) => {
        if (active) {
          setErr(e.message);
          setCtx(null);
          setModal(null);
        }
      })
      .finally(() => {
        if (active) setBusy(false);
      });
    return () => {
      active = false;
    };
  }, [date, eid, studyId, rev]);
  effect(() => {
    function reload() {
      if (!document.querySelector("dialog[open]")) refresh((n) => n + 1);
    }
    window.addEventListener("focus", reload);
    return () => window.removeEventListener("focus", reload);
  }, []);
  const { e, study, days = [], sessions = [], surveys = [] } = ctx || {};
  effect(() => {
    if (
      modal ||
      busy ||
      !sessions.some(
        (s) =>
          s.myUploadStatus === "COMPLETING" ||
          ["QUEUED", "RUNNING"].includes(s.processing),
      )
    )
      return;
    let active = true;
    const id = setTimeout(async () => {
      try {
        const updated = await Promise.all(
          sessions.map((item) =>
            item.myUploadStatus === "COMPLETING" ||
            ["QUEUED", "RUNNING"].includes(item.processing)
              ? api("/sessions/" + item.id)
              : item,
          ),
        );
        if (active)
          setCtx((v) =>
            v && v.sessions === sessions ? { ...v, sessions: updated } : v,
          );
      } catch {
        if (active) refresh((n) => n + 1);
      }
    }, 3000);
    return () => {
      active = false;
      clearTimeout(id);
    };
  }, [sessions, modal, busy]);
  const active = study?.status === "RUNNING";
  const canEdit = active && (admin || participant);
  const openFiles = (s) =>
    setModal({
      title: "Dữ liệu phiên đo",
      updateOnClose: true,
      body: (
        <Files
          {...{ s, ctx, canEdit, api, list }}
          token={() => csrf}
          showReport={() => openResults(s)}
        />
      ),
    });
  const openResults = (s) =>
    setModal({
      title: "Kết quả phiên đo",
      updateOnClose: true,
      body: <Results {...{ s, ctx, api }} openFiles={() => openFiles(s)} />,
    });
  const daily = days.filter((r) => r.experimentDate === date);
  const planned = daily.reduce((s, x) => s + (x.expectedCount || 0), 0);
  const filled = daily.reduce(
    (s, x) => s + Math.min(x.sessions.length, x.expectedCount || 0),
    0,
  );
  const currentSurveys = surveys.filter((r) => r.experimentDate === date);
  const showSession = (s) =>
    open(
      s ? "Sửa phiên " + s.sessionCode : "Tạo phiên đo",
      <SessionForm s={s} ctx={ctx} done={done} />,
    );
  const surveyRow = (kind, s, previous, title) => {
    const prior = surveys.find((x) => x.id === previous?.priorId);
    const rating =
      prior?.answers.focus && previous?.answers.focus && !previous?.stale;
    return (
      <button
        className="survey entry"
        key={s?.id || previous?.id || kind}
        disabled={!active}
        onClick={() =>
          open(title, <Survey {...{ s, kind, previous, ctx, done }} />)
        }
      >
        <span>
          {title}
          <small>
            {previous ? "Đã lưu · v" + previous.revisionNo : "Chưa điền"}
            {s &&
              previous &&
              (previous.stale
                ? " · Cần ghép lại"
                : prior
                  ? " · Đã ghép"
                  : " · Chưa ghép")}
            {rating
              ? " · " +
                prior.answers.focus +
                " → " +
                previous.answers.focus +
                "/10"
              : ""}
          </small>
        </span>
        <ChevronRight size={18} />
      </button>
    );
  };
  return (
    <>
      <header>
        <div className="wrap split">
          <Brand />
          <nav>
            {[
              ["day", "Lịch đo", CalendarDays],
              ["reports", "Tổng quan", ChartNoAxesCombined],
              ...(participant ? [["survey", "Khảo sát", ClipboardList]] : []),
              ...(admin ? [["admin", "Quản trị", ShieldCheck]] : []),
            ].map(([k, title, I]) => (
              <button
                key={k}
                className={view === k ? "active" : ""}
                onClick={() => {
                  setView(k);
                  refresh((n) => n + 1);
                }}
              >
                <I size={18} />
                {title}
              </button>
            ))}
          </nav>
          <button
            className="account"
            onClick={() =>
              open(
                "Tài khoản · " + user.username,
                <>
                  <Password done={logout} />
                  <button onClick={logout}>
                    <LogOut size={17} />
                    Đăng xuất
                  </button>
                </>,
              )
            }
          >
            <i>{user.username.slice(0, 2).toUpperCase()}</i>
            <span>
              {user.username}
              <small>{roles[user.role]}</small>
            </span>
            <ChevronDown size={15} />
          </button>
        </div>
      </header>
      <main className="wrap workspace">
        <div className="split heading">
          <div>
            <p className="kicker">
              {study?.code || "PULSELAB"} ·{" "}
              {statuses[study?.status] || roles[user.role]}
            </p>
            <h1>
              {
                {
                  admin: "Quản trị nghiên cứu",
                  day: "Lịch thử nghiệm",
                  reports: "Tổng quan và báo cáo",
                  survey: "Khảo sát của tôi",
                }[view]
              }
            </h1>
          </div>
          <div className="row">
            {study && (
              <select
                aria-label="Nghiên cứu"
                value={study.id}
                onChange={(ev) => {
                  setStudy(ev.target.value);
                  setE("");
                }}
              >
                {ctx.studies.map((x) => (
                  <option key={x.id} value={x.id}>
                    {x.name}
                  </option>
                ))}
              </select>
            )}
            {e && view !== "reports" && (
              <select
                aria-label="Người được đo"
                value={e.id}
                onChange={(ev) => setE(ev.target.value)}
              >
                {ctx.people.map((x) => (
                  <option key={x.id} value={x.id}>
                    {x.participantCode}
                  </option>
                ))}
              </select>
            )}
            <button
              className="outline"
              aria-label="Tải lại"
              onClick={() => refresh((n) => n + 1)}
            >
              <RefreshCw size={17} />
            </button>
          </div>
        </div>
        {err && (
          <div className="error" role="alert">
            {err}
          </div>
        )}
        {busy ? (
          <p role="status">Đang tải…</p>
        ) : (
          ctx &&
          (view === "admin" ? (
            <Admin {...{ ctx, open, done }} />
          ) : !e ? (
            <section className="card">
              Chưa có người tham gia trong phạm vi của tài khoản.
            </section>
          ) : view === "reports" ? (
            <Dashboard
              {...{ ctx, api, shift, sounds, fmt }}
              openDay={(x) => {
                setE(x.enrollmentId);
                setDate(x.experimentDate);
                setView("day");
              }}
            />
          ) : (
            <>
              {!active && (
                <div className="hint">
                  Nghiên cứu chưa mở hoặc đã đóng. Chỉ xem dữ liệu hiện có.
                </div>
              )}
              <div className="layout">
                <Calendar {...{ date, setDate, days }} />
                <div className="stack">
                  <section className="card">
                    <div className="split">
                      <div>
                        <h2>
                          {fmt(date)} · {e.participantCode}
                        </h2>
                        <p>
                          {planned
                            ? "Đã tạo " +
                              filled +
                              "/" +
                              planned +
                              " phiên theo lịch"
                            : "Chưa đặt lịch"}{" "}
                          · {sessions.filter((x) => x.selectedDatasetId).length}
                          /{sessions.length} phiên đã nộp CSV
                        </p>
                      </div>
                      {canEdit && (
                        <button
                          className="primary"
                          onClick={() => showSession()}
                        >
                          <Plus size={17} />
                          Tạo phiên đo
                        </button>
                      )}
                    </div>
                    {view === "day" ? (
                      <>
                        <div className="metrics">
                          {daily.map((x) => (
                            <div key={x.sessionType} className={x.sessionType}>
                              <div className="row">
                                {x.sessionType === "FOCUS" ? (
                                  <ScanLine />
                                ) : (
                                  <Moon />
                                )}
                                {labels[x.sessionType]}
                              </div>
                              <strong>{x.sessions.length}</strong>
                              <small>
                                {
                                  sessions.filter(
                                    (s) =>
                                      s.sessionType === x.sessionType &&
                                      s.selectedDatasetId,
                                  ).length
                                }{" "}
                                đã nộp ·{" "}
                                {
                                  sessions.filter(
                                    (s) =>
                                      s.sessionType === x.sessionType &&
                                      s.qc === "BLOCKED",
                                  ).length
                                }{" "}
                                bị chặn
                              </small>
                              <small>
                                {x.expectedCount
                                  ? "Dự kiến " + x.expectedCount + " phiên"
                                  : "Chưa đặt lịch"}
                              </small>
                            </div>
                          ))}
                        </div>
                        {sessions.length === 0 && (
                          <div className="empty">
                            <CalendarCheck />
                            <h3>Chưa có phiên đo</h3>
                            <p>
                              {canEdit
                                ? "Tạo phiên Focus hoặc Sleep cho ngày đã chọn."
                                : "Chọn ngày khác để xem dữ liệu."}
                            </p>
                          </div>
                        )}
                        {sessions.map((s) => {
                          const r = s.currentRevision;
                          return (
                            <div key={s.id} className="split entry">
                              <div>
                                <b>
                                  {labels[s.sessionType]} ·{" "}
                                  {r.startedAt?.slice(11, 16) || "Chưa rõ giờ"}
                                  {r.endedAt
                                    ? " – " +
                                      r.endedAt.slice(11, 16) +
                                      (r.endedAt.slice(0, 10) > date
                                        ? " (+1 ngày)"
                                        : "")
                                    : ""}
                                </b>
                                <small>
                                  {sounds[r.audio.condition]} · {s.sessionCode}{" "}
                                  · v{s.version}
                                </small>
                                <small>
                                  Cập nhật bởi {r.createdByName} ·{" "}
                                  {s.selectedDatasetId
                                    ? "Đã nộp CSV · " +
                                      phase(s) +
                                      (s.selectedRunId
                                        ? " · Đã chọn cho báo cáo"
                                        : "")
                                    : "Chưa nộp CSV"}
                                  {canEdit &&
                                    s.myUploadStatus &&
                                    (s.myUploadStatus === "COMPLETING"
                                      ? " · Đang xác minh tệp"
                                      : " · Có tệp tải dở")}
                                </small>
                              </div>
                              <div className="row">
                                {s.selectedDatasetId && (
                                  <button
                                    className="primary"
                                    onClick={() => openResults(s)}
                                  >
                                    <Activity size={17} />{" "}
                                    {s.qc === "BLOCKED"
                                      ? "Xem lỗi CSV"
                                      : "Xem kết quả"}
                                  </button>
                                )}
                                <button
                                  className={
                                    canEdit && !s.selectedDatasetId
                                      ? "primary"
                                      : "outline"
                                  }
                                  onClick={() => openFiles(s)}
                                >
                                  <CloudUpload size={17} />
                                  {canEdit && !s.selectedDatasetId
                                    ? "Nộp tệp"
                                    : "Tệp và phiên bản"}
                                </button>
                                <button
                                  onClick={() =>
                                    open(
                                      "Lịch sử · " + s.sessionCode,
                                      <Timeline s={s} />,
                                    )
                                  }
                                >
                                  <History size={16} />
                                  Lịch sử
                                </button>
                                {admin && (
                                  <button
                                    className="reject6"
                                    onClick={async () => {
                                      const reason = window
                                        .prompt(
                                          "Lý do cách ly phiên " +
                                            s.sessionCode,
                                        )
                                        ?.trim();
                                      if (
                                        !reason ||
                                        !window.confirm(
                                          "Cách ly phiên " +
                                            s.sessionCode +
                                            " sẽ ẩn dữ liệu, chặn tải báo cáo liên quan và hủy tác vụ đang chạy. Tiếp tục?",
                                        )
                                      )
                                        return;
                                      try {
                                        await api(
                                          "/sessions/" + s.id + "/quarantine",
                                          { reason },
                                        );
                                        done(date);
                                      } catch (e) {
                                        setErr(e.message);
                                      }
                                    }}
                                  >
                                    Cách ly
                                  </button>
                                )}
                                {canEdit && (
                                  <button
                                    className="outline"
                                    onClick={() => showSession(s)}
                                  >
                                    Sửa
                                  </button>
                                )}
                              </div>
                            </div>
                          );
                        })}
                      </>
                    ) : (
                      <>
                        <h3>Trước thử nghiệm</h3>
                        {surveyRow(
                          "BASELINE",
                          null,
                          surveys.find((x) => x.kind === "BASELINE"),
                          "Bảng hỏi nền · một lần",
                        )}
                        {currentSurveys
                          .filter((x) => x.kind === "PRE")
                          .map((x) =>
                            surveyRow(
                              "PRE",
                              null,
                              x,
                              "Phiếu trước · " +
                                iso(
                                  new Date(x.recordedAt),
                                  study.defaultTimezone,
                                ).slice(11),
                            ),
                          )}
                        <button
                          disabled={!active}
                          className="outline full"
                          onClick={() =>
                            open(
                              "Phiếu trước buổi",
                              <Survey kind="PRE" ctx={ctx} done={done} />,
                            )
                          }
                        >
                          <Plus size={16} />
                          Thêm phiếu trước buổi
                        </button>
                        <h3>Sau thử nghiệm</h3>
                        {sessions.map((s) =>
                          surveyRow(
                            s.sessionType,
                            s,
                            surveys.find((x) => x.sessionId === s.id),
                            "Sau " +
                              labels[s.sessionType] +
                              " · " +
                              s.sessionCode,
                          ),
                        )}
                        {!sessions.length && (
                          <p>Tạo phiên đo để điền phiếu sau.</p>
                        )}
                      </>
                    )}
                  </section>
                  {participant && view === "day" && (
                    <section className="card split">
                      <div className="row">
                        <i className="tile">
                          <ClipboardList />
                        </i>
                        <div>
                          <h3>Khảo sát theo ngày</h3>
                          <small>{currentSurveys.length} phiếu đã lưu</small>
                        </div>
                      </div>
                      <button onClick={() => setView("survey")}>
                        Mở khảo sát
                        <ChevronRight size={16} />
                      </button>
                    </section>
                  )}
                </div>
              </div>
            </>
          ))
        )}
        <footer>PulseLab · 0.7.1 · Dữ liệu thử nghiệm trên máy này</footer>
      </main>
      {modal && (
        <Dialog
          title={modal.title}
          close={() => (modal.updateOnClose ? done(date) : setModal(null))}
        >
          {modal.body}
        </Dialog>
      )}
    </>
  );
}

function App() {
  const [user, setUser] = state(undefined);
  effect(() => {
    const clear = () => setUser(null);
    window.addEventListener("signedOut", clear);
    api("/me")
      .then((x) => setUser(x.user))
      .catch(clear);
    return () => window.removeEventListener("signedOut", clear);
  }, []);
  const logout = async () => {
    try {
      await api("/auth/logout", {});
    } finally {
      setUser(null);
    }
  };
  if (user === undefined) return <div className="empty">Đang mở PulseLab…</div>;
  return !user || user.mustChangePassword ? (
    <Login user={user} change={setUser} logout={logout} />
  ) : (
    <Workspace user={user} logout={logout} />
  );
}
createRoot(document.getElementById("root")).render(<App />);
