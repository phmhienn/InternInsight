import React, { useEffect, useState } from "react";
import {
  CalendarCheck2,
  ClipboardCheck,
  FileWarning,
  Clock3,
  ChartNoAxesCombined,
  ArrowUpRight,
} from "lucide-react";
import { decision, ReportList, ExportForm } from "./ReportActions";
const measures = {
  rms: "RMS",
  mean: "Trung bình",
  std: "Độ lệch chuẩn",
  min: "Nhỏ nhất",
  max: "Lớn nhất",
};
const metrics = Object.fromEntries(
  ["ch1", "ch2"].flatMap((ch) =>
    Object.entries(measures).map(([code, label]) => [
      ch + "_" + code,
      ch.toUpperCase() + " · " + label,
    ]),
  ),
);
const quality = {
  PASS: "Đạt",
  WARNING: "Cảnh báo",
  WARN: "Cảnh báo",
  BLOCKED: "Bị chặn",
};
const status = {
  RUNNING: "Đang xử lý",
  QUEUED: "Đang chờ",
  CANCELED: "Đã hủy",
  FAILED: "Lỗi xử lý",
  SUCCEEDED: "Chờ phân tích",
};
const palette = { SOUND: "#6044d4", NO_SOUND: "#087e71", UNKNOWN: "#7a8396" };
const num = (n) =>
  n == null
    ? "—"
    : Number(n).toLocaleString("vi-VN", { maximumSignificantDigits: 6 });
const options = (d) =>
  Object.entries(d).map(([v, t]) => (
    <option key={v} value={v}>
      {t}
    </option>
  ));

function surveyRows(surveys, items, fmt) {
  const byId = new Map(surveys.map((r) => [r.id, r])),
    posts = new Map(
      surveys.filter((r) => r.sessionId).map((r) => [r.sessionId, r]),
    );
  const rows = items.map((x) => ({ ...x, post: posts.get(x.sessionId) }));
  const linked = rows.filter(
    (x) => x.post && !x.post.stale && byId.has(x.post.priorId),
  );
  return (
    <details className="card survey6">
      <summary>
        Khảo sát và điểm từ ảnh ứng dụng · {linked.length}/{rows.length} phiên
        đã ghép cặp
      </summary>
      <p>
        Chỉ bạn xem được phiếu cá nhân tại đây. Điểm ứng dụng do người nộp ghi
        từ ảnh. Chỉ đối chiếu các giá trị cùng ngày và cùng loại phiên.
      </p>
      {rows.map(
        ({
          sessionId,
          sessionCode,
          sessionType,
          experimentDate,
          post,
          appReadings = [],
        }) => {
          const pre = post && !post.stale && byId.get(post.priorId),
            focus = sessionType === "FOCUS";
          return (
            <div className="entry" key={sessionId}>
              <b>
                {fmt(experimentDate)} · {sessionType} · {sessionCode}
              </b>
              <p>
                {!post
                  ? "Thiếu phiếu sau"
                  : post.stale
                    ? "Cần ghép lại phiếu"
                    : !pre
                      ? "Chưa ghép phiếu trước"
                      : focus
                        ? "Tập trung hiện tại trước → sau · " +
                          num(pre.answers.focus) +
                          " → " +
                          num(post.answers.now) +
                          "/10"
                        : "Buồn ngủ trước buổi · " +
                          num(pre.answers.sleepiness) +
                          "/10"}
              </p>
              {post && !post.stale && (
                <p>
                  {focus
                    ? "Tự chấm trong bài · " + num(post.answers.focus)
                    : "Tự chấm chất lượng ngủ · " + num(post.answers.quality)}
                  /10
                </p>
              )}
              {appReadings.map((r, i) => (
                <small key={i}>
                  Ảnh ứng dụng · {num(r.reportedValue)} {r.reportedUnit} ·{" "}
                  {r.referenceDate ? fmt(r.referenceDate) : "Chưa rõ ngày"}
                  {(r.referenceDate !== experimentDate ||
                    r.metricCode !== "APP_" + sessionType ||
                    r.reportedValue > 100 ||
                    r.reportedValue < 0 ||
                    appReadings.length > 1) &&
                    " · Cần xác minh"}
                </small>
              ))}
              {!appReadings.length && (
                <small>Chưa có điểm từ ảnh ứng dụng.</small>
              )}
            </div>
          );
        },
      )}
    </details>
  );
}
const mean = (xs) => xs.reduce((s, x) => s + x, 0) / xs.length;
function soundDifference(rows) {
  const values = (k) =>
    rows.filter((x) => x.condition === k).map((x) => Number(x.metric.value));
  const sound = values("SOUND"),
    quiet = values("NO_SOUND");
  return sound.length && quiet.length ? mean(sound) - mean(quiet) : null;
}

function Cohort({ groups, label }) {
  const methods = new Map();
  for (const rows of groups.values()) {
    const x = rows[0];
    const k = JSON.stringify([
      x.sessionType,
      x.profileId,
      x.methodDigest,
      x.methodVersion,
      x.metric.unit,
    ]);
    if (!methods.has(k)) methods.set(k, []);
    methods.get(k).push(rows);
  }
  function summary(people, onlyPass) {
    const deltas = [];
    let count = 0;
    for (const rows of people) {
      const available = rows.filter(
        (x) =>
          x.metric.value != null &&
          ["SOUND", "NO_SOUND"].includes(x.condition) &&
          (!onlyPass || x.selectedQc === "PASS"),
      );
      const delta = soundDifference(available);
      if (delta != null) {
        deltas.push(delta);
        count += available.length;
      }
    }
    return (
      <span>
        <b>{deltas.length ? num(mean(deltas)) : "—"}</b> · {deltas.length}/
        {people.length} người · {count} phiên
      </span>
    );
  }
  return (
    <section className="card">
      <h2>Chênh lệch theo nhóm · {label}</h2>
      <p>
        Với mỗi người, lấy trung bình các phiên có âm thanh trừ trung bình các
        phiên không âm thanh. Mỗi người có đủ hai điều kiện đóng góp một giá
        trị.
      </p>
      {[...methods].map(([k, people]) => {
        const x = people[0][0];
        return (
          <div className="entry" key={k}>
            <b>
              {x.sessionType} · {x.profileCode} v{x.profileVersion} ·{" "}
              {x.methodDigest?.slice(0, 8)} · {x.metric.unit}
            </b>
            <div className="split">Kể cả cảnh báo {summary(people, false)}</div>
            <div className="split">Chỉ giữ QC đạt {summary(people, true)}</div>
          </div>
        );
      })}
    </section>
  );
}
function Trend({ data, from, to, label, sounds, fmt }) {
  const first = data[0],
    available = data.filter((x) => x.metric.value != null);
  const dates = Math.round((Date.parse(to) - Date.parse(from)) / 86400000);
  const vals = available.map((x) => Number(x.metric.value));
  const low = Math.min(...vals),
    high = Math.max(...vals);
  const missing =
    dates + 1 - new Set(available.map((x) => x.experimentDate)).size;
  const counts = new Map();
  for (const x of available)
    counts.set(x.experimentDate, (counts.get(x.experimentDate) || 0) + 1);
  const known = available.filter((x) =>
    ["SOUND", "NO_SOUND"].includes(x.condition),
  );
  const passed = known.filter((x) => x.selectedQc === "PASS");
  const seen = new Map();
  return (
    <section className="card trend6">
      <div className="split">
        <h3>
          <ChartNoAxesCombined size={19} />
          {first.participantCode} · {first.sessionType} · {label} (
          {first.metric.unit})
        </h3>
        <small title={first.methodDigest}>
          {first.profileCode} v{first.profileVersion} · {first.methodVersion} ·{" "}
          {first.methodDigest?.slice(0, 8)}
        </small>
      </div>
      {available.length > 0 ? (
        <div className="chart6">
          <div>
            <div
              className="plot6"
              role="img"
              aria-label={label + " theo ngày, mỗi điểm là một phiên"}
            >
              {[0, 0.5, 1].map((p) => (
                <div
                  key={p}
                  className="grid6"
                  style={{ bottom: p * 100 + "%" }}
                >
                  <span>
                    {low === high
                      ? p === 0.5
                        ? num(low)
                        : ""
                      : num(low + (high - low) * p)}
                  </span>
                </div>
              ))}
              {available.map((x) => {
                const d = x.experimentDate,
                  i = seen.get(d) || 0,
                  n = counts.get(d);
                seen.set(d, i + 1);
                const left = dates
                  ? ((Date.parse(d) - Date.parse(from)) / 86400000 / dates) *
                    100
                  : 50;
                return (
                  <i
                    key={x.sessionId}
                    title={
                      fmt(d) +
                      " · " +
                      x.sessionCode +
                      " · " +
                      sounds[x.condition] +
                      " · " +
                      num(x.metric.value)
                    }
                    style={{
                      background: palette[x.condition],
                      left: left + "%",
                      marginLeft:
                        ((i + 0.5) / n - 0.5) * Math.min(32, 12 * n) + "px",
                      bottom:
                        (high === low
                          ? 50
                          : ((x.metric.value - low) / (high - low)) * 100) +
                        "%",
                    }}
                  />
                );
              })}
            </div>
            <div className="split axis6">
              <small>{fmt(from)}</small>
              {from !== to && <small>{fmt(to)}</small>}
            </div>
          </div>
          <div>
            <small>Trung bình theo phiên</small>
            {Object.entries(sounds).map(([k, title]) => {
              const rows = available.filter((x) => x.condition === k);
              if (!rows.length) return null;
              return (
                <div key={k} className="split">
                  <span>
                    <i style={{ background: palette[k] }} />
                    {title} ({rows.length})
                  </span>
                  <strong>
                    {num(
                      rows.reduce((s, r) => s + Number(r.metric.value), 0) /
                        rows.length,
                    )}
                  </strong>
                </div>
              );
            })}
          </div>
        </div>
      ) : (
        <p>Chưa có giá trị hợp lệ.</p>
      )}
      {soundDifference(known) != null && (
        <p>
          Chênh lệch có âm thanh trừ không âm thanh ·{" "}
          <strong>{num(soundDifference(known))}</strong> ({known.length} phiên,
          kể cả cảnh báo). Chỉ giữ QC đạt ·{" "}
          <strong>{num(soundDifference(passed))}</strong> ({passed.length}{" "}
          phiên).
        </p>
      )}
      <small>
        {available.length}/{data.length} phiên có số liệu · {missing} ngày thiếu
        số liệu. Mỗi phiên có trọng số như nhau.
        {data.some((x) => x.overlap) &&
          " Có phiên trùng giờ. Xem từng phiên ở bảng dưới."}
      </small>
    </section>
  );
}

export default function Dashboard({ ctx, api, shift, sounds, fmt, openDay }) {
  const key = "pulse-dashboard-" + ctx.user.id + "-" + ctx.study.id;
  const [filters, change] = useState(() => {
    const stored = JSON.parse(sessionStorage.getItem(key) || "null");
    return stored &&
      (!stored.participantId ||
        ctx.people.some((e) => e.participantId === stored.participantId))
      ? stored
      : {
          from: shift(ctx.date, -6),
          to: ctx.date,
          participantId: ctx.e.participantId,
          sessionType: "",
          condition: "",
          metricCode: "ch1_rms",
        };
  });
  const [data, set] = useState(null),
    [err, error] = useState(""),
    [rev, reload] = useState(0),
    [mode, pick] = useState("official"),
    [ids, select] = useState([]);
  const { from, to, metricCode, condition } = filters;
  const query = new URLSearchParams({
    studyId: ctx.study.id,
    ...Object.fromEntries(Object.entries(filters).filter(([, v]) => v)),
  }).toString();
  const update = (patch) => {
    if (Object.entries(patch).every(([k, v]) => filters[k] === v)) return;
    change({ ...filters, ...patch });
    set(null);
    select([]);
  };
  const field = (k) => ({
    value: filters[k],
    onChange: (ev) => update({ [k]: ev.target.value }),
  });
  useEffect(() => {
    let live = true;
    error("");
    const days = (Date.parse(to) - Date.parse(from)) / 86400000;
    if (!(days >= 0 && days < 366)) {
      error("Chọn khoảng ngày hợp lệ, tối đa 366 ngày.");
      return;
    }
    sessionStorage.setItem(key, JSON.stringify(filters));
    api("/analytics/dashboard?" + query)
      .then((r) => {
        if (live) set(r);
      })
      .catch((e) => {
        if (live) error(e.message);
      });
    return () => {
      live = false;
    };
  }, [query]);
  const list = data?.items || [],
    schedule = data?.schedule || [];
  const plan = schedule.reduce((n, x) => n + x.expectedCount, 0);
  const filled = schedule.reduce(
    (n, x) => n + Math.min(x.expectedCount, x.submitted),
    0,
  );
  const groups = new Map();
  for (const x of list.filter((x) => x.metric)) {
    const k = JSON.stringify([
      x.participantId,
      x.sessionType,
      x.profileId,
      x.methodDigest,
      x.methodVersion,
      x.metric.unit,
    ]);
    if (!groups.has(k)) groups.set(k, []);
    groups.get(k).push(x);
  }
  const permissions = new Set(ctx.people.map((e) => e.id));
  const target = (x) =>
    permissions.has(x.enrollmentId) &&
    (mode === "official" ? x.runId : x.candidateId);
  const all = list.map(target).filter(Boolean);
  const end = to || ctx.date;
  const kpis = [
    [
      CalendarCheck2,
      "Đã nộp CSV",
      list.filter((x) => x.datasetId).length,
      plan
        ? filled + "/" + plan + " theo lịch"
        : condition
          ? "Đã lọc âm thanh"
          : "Chưa đặt lịch",
    ],
    [
      Clock3,
      "Chờ duyệt",
      list.filter((x) => x.candidateId && x.reviewStatus === "UNREVIEWED")
        .length,
      "Bản phân tích mới nhất",
    ],
    [
      FileWarning,
      "Cần kiểm tra",
      list.filter(
        (x) => x.qc === "BLOCKED" || x.processing === "FAILED" || !x.datasetId,
      ).length,
      "Thiếu CSV, bị chặn hoặc lỗi",
    ],
    [
      ClipboardCheck,
      "Đã chọn",
      list.filter((x) => x.runId).length,
      "Đưa vào báo cáo chính thức",
    ],
  ];
  return (
    <div className="stack board6">
      <section className="card">
        <div className="split">
          <h2>Phạm vi theo dõi</h2>
          <div className="row presets6">
            {[
              [1, "Ngày"],
              [7, "7 ngày"],
              [30, "30 ngày"],
            ].map(([n, title]) => (
              <button
                className={from === shift(end, 1 - n) ? "active" : ""}
                key={n}
                onClick={() => update({ to: end, from: shift(end, 1 - n) })}
              >
                {title}
              </button>
            ))}
            <button
              onClick={() => {
                const start = end.slice(0, 7) + "-01";
                update({
                  from: start,
                  to: shift(shift(start, 32).slice(0, 7) + "-01", -1),
                });
              }}
            >
              Cả tháng
            </button>
          </div>
        </div>
        <div className="filters6">
          <label>
            Từ ngày
            <input type="date" {...field("from")} />
          </label>
          <label>
            Đến ngày
            <input type="date" {...field("to")} />
          </label>
          <label>
            Người tham gia
            <select {...field("participantId")}>
              {ctx.people.length > 1 && <option value="">Tất cả</option>}
              {ctx.people.map((e) => (
                <option key={e.id} value={e.participantId}>
                  {e.participantCode}
                </option>
              ))}
            </select>
          </label>
          <label>
            Loại phiên
            <select {...field("sessionType")}>
              <option value="">Tất cả</option>
              <option value="FOCUS">Focus</option>
              <option value="SLEEP">Sleep</option>
            </select>
          </label>
          <label>
            Âm thanh
            <select aria-label="Âm thanh" {...field("condition")}>
              <option value="">Tất cả</option>
              {options(sounds)}
            </select>
          </label>
          <label>
            Chỉ số<select {...field("metricCode")}>{options(metrics)}</select>
          </label>
        </div>
      </section>
      {err ? (
        <p role="alert" className="error">
          {err}
        </p>
      ) : !data ? (
        <p role="status">Đang tổng hợp…</p>
      ) : (
        <>
          <div className="kpis6">
            {kpis.map(([Icon, title, count, hint]) => (
              <div className="card" key={title}>
                <div className="split">
                  {title}
                  <Icon size={20} />
                </div>
                <strong>{count}</strong>
                <small>{hint}</small>
              </div>
            ))}
          </div>
          {plan > filled && (
            <details className="card">
              <summary>Còn thiếu {plan - filled} phiên theo lịch</summary>
              {schedule
                .filter((r) => r.expectedCount > r.submitted)
                .map((x) => (
                  <button
                    key={x.enrollmentId + x.experimentDate + x.sessionType}
                    onClick={() => openDay(x)}
                  >
                    {
                      ctx.people.find((e) => e.id === x.enrollmentId)
                        ?.participantCode
                    }{" "}
                    · {fmt(x.experimentDate)} · {x.sessionType} · {x.submitted}/
                    {x.expectedCount} <ArrowUpRight size={14} />
                  </button>
                ))}
            </details>
          )}
          <small>
            {new Set(list.map((x) => x.participantId)).size}/{data.people} người
            có phiên · {list.length} phiên trong bộ lọc. Biểu đồ dùng dữ liệu
            CSV đã duyệt và chọn. Chênh lệch chỉ mang tính mô tả.
          </small>
          {ctx.user.role === "PARTICIPANT" &&
            list.length > 0 &&
            surveyRows(ctx.surveys, list, fmt)}
          {!filters.participantId && !condition && groups.size > 0 && (
            <Cohort groups={groups} label={metrics[metricCode]} />
          )}
          {[...groups].map(([k, items]) => (
            <Trend
              key={k}
              {...{ data: items, from, to, sounds, fmt }}
              label={metrics[metricCode]}
            />
          ))}
          <section className="card">
            <div className="split">
              <div>
                <h2>Phiên thử nghiệm ({list.length})</h2>
                <p>
                  {groups.size
                    ? "Biểu đồ và chỉ số dùng kết quả chính thức."
                    : "Chọn kết quả đã duyệt để hiển thị biểu đồ."}
                </p>
              </div>
              {!!permissions.size && (
                <label>
                  Chế độ xuất
                  <select
                    value={mode}
                    onChange={(e) => {
                      pick(e.target.value);
                      select([]);
                    }}
                  >
                    <option value="official">Đã duyệt và chọn</option>
                    <option value="preview">Xem trước · Chưa xác nhận</option>
                  </select>
                </label>
              )}
            </div>
            {list.length ? (
              <>
                <div className="table6">
                  <table>
                    <thead>
                      <tr>
                        {!!permissions.size && (
                          <th className="choose6">
                            <input
                              aria-label="Chọn tất cả"
                              type="checkbox"
                              disabled={!all.length}
                              checked={
                                !!all.length && ids.length === all.length
                              }
                              onChange={(e) =>
                                select(e.target.checked ? all : [])
                              }
                            />
                          </th>
                        )}
                        <th>Ngày / Người</th>
                        <th>Phiên đo</th>
                        <th>Kiểm tra mới nhất</th>
                        <th>Phân tích mới nhất</th>
                        <th>{metrics[metricCode]}</th>
                        <th>Mẫu dùng / loại</th>
                      </tr>
                    </thead>
                    <tbody>
                      {list.map((x) => {
                        const id = target(x),
                          m = x.metric;
                        return (
                          <tr key={x.sessionId}>
                            {!!permissions.size && (
                              <td className="choose6">
                                <input
                                  type="checkbox"
                                  aria-label={"Chọn " + x.sessionCode}
                                  checked={ids.includes(id)}
                                  disabled={!id}
                                  onChange={(e) =>
                                    select(
                                      e.target.checked
                                        ? [...ids, id]
                                        : ids.filter((y) => y !== id),
                                    )
                                  }
                                />
                              </td>
                            )}
                            <td>
                              <button onClick={() => openDay(x)}>
                                {fmt(x.experimentDate)}
                                <ArrowUpRight size={14} />
                              </button>
                              <small>
                                {x.participantCode} · {x.sessionCode}
                              </small>
                            </td>
                            <td>
                              {x.sessionType}{" "}
                              <small>{sounds[x.condition]}</small>
                              {x.overlap && (
                                <small className="warn6">Trùng giờ</small>
                              )}
                            </td>
                            <td data-label="Kiểm tra mới nhất">
                              {x.datasetId
                                ? quality[x.qc] ||
                                  status[x.processing] ||
                                  "Chờ kiểm tra"
                                : "Chưa nộp"}
                              <small>
                                {x.datasetId &&
                                  "CSV v" + x.datasetVersion + " · "}
                                Thông tin v{x.revisionNo}
                              </small>
                            </td>
                            <td data-label="Phân tích mới nhất">
                              {x.candidateId
                                ? decision[x.reviewStatus]
                                : x.qc === "BLOCKED"
                                  ? "Đã chặn"
                                  : status[x.processing] || "—"}
                              {x.runId && (
                                <small className="chosen6">
                                  {x.candidateId === x.runId
                                    ? "Đã chọn"
                                    : "Đã chọn bản khác"}
                                </small>
                              )}
                            </td>
                            <td data-label={metrics[metricCode]}>
                              <b>
                                {num(m?.value)} {m?.unit}
                              </b>
                              <small>
                                {m
                                  ? x.profileCode + " v" + x.profileVersion
                                  : "Chưa chọn"}
                              </small>
                              {m?.reasonCode && (
                                <small title={m.reasonCode}>
                                  Thiếu dữ liệu hợp lệ
                                </small>
                              )}
                            </td>
                            <td data-label="Mẫu dùng / loại">
                              {m?.nUsed != null && m.nExcluded != null
                                ? m.nUsed.toLocaleString("vi-VN") +
                                  " / " +
                                  m.nExcluded.toLocaleString("vi-VN")
                                : "—"}
                              <small>
                                {x.coverage != null &&
                                  num(x.coverage * 100) + "% hợp lệ"}
                              </small>
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
                <small>
                  Nhấn vào ngày để xem, duyệt hoặc nộp dữ liệu. Dấu — biểu thị
                  chưa có số liệu.
                  {mode === "preview" &&
                    " Bản xem trước lấy lần phân tích mới nhất của từng phiên."}
                </small>
                {!!permissions.size && (
                  <ExportForm
                    key={mode}
                    api={api}
                    ids={ids}
                    mode={mode}
                    onCreated={() => {
                      reload((n) => n + 1);
                      select([]);
                    }}
                  />
                )}
              </>
            ) : (
              <p className="hint">
                Chưa có phiên trong khoảng này. Hãy đổi khoảng ngày hoặc bộ lọc.
              </p>
            )}
          </section>
        </>
      )}
      {!!permissions.size && (
        <section className="card">
          <ReportList api={api} rev={rev} />
        </section>
      )}
    </div>
  );
}
