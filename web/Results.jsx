import React, { useEffect, useState } from "react";
import {
  Activity,
  AlertCircle,
  CheckCircle2,
  ZoomIn,
  RotateCcw,
  FlaskConical,
  BarChart3,
  ClipboardList,
} from "lucide-react";
import { ReviewPanel, MethodPicker, decision } from "./ReportActions";
import "./results.css";

const fmt = (n, d = 4) =>
  n == null ? "—" : n.toLocaleString("vi-VN", { maximumFractionDigits: d });
const percent = (n, total) => fmt((n * 100) / total, 2) + "%";
const verdict = {
  PASS: "Đạt kiểm tra",
  WARN: "Có cảnh báo",
  BLOCKED: "Bị chặn",
};
const job = {
  RUNNING: "Đang xử lý",
  QUEUED: "Đang chờ",
  FAILED: "Xử lý lỗi",
  CANCELED: "Đã hủy",
  SUCCEEDED: "Hoàn tất",
};
const running = (r) => ["QUEUED", "RUNNING"].includes(r?.status);
export function phase(s) {
  if (s.qc === "BLOCKED") return verdict.BLOCKED;
  if (["FAILED", "CANCELED"].includes(s.processing)) return job[s.processing];
  if (s.processing === "RUNNING")
    return (
      (s.stage === "CHECKING" ? "Đang kiểm tra" : "Đang phân tích") +
      " · " +
      s.progress +
      "%"
    );
  if (s.processing === "QUEUED")
    return s.latestAnalysisRunId ? "Chờ phân tích" : "Chờ kiểm tra";
  return (
    (verdict[s.qc] || "Chờ kiểm tra") +
    (s.latestAnalysisRunId ? " · Có kết quả" : "")
  );
}
function Trace({ buckets, channel, hover, setHover }) {
  const values = buckets.filter((b) => b.n);
  const min = Math.min(...values.map((b) => b.min)),
    max = Math.max(...values.map((b) => b.max));
  const y = (v) => (max === min ? 50 : 92 - (84 * (v - min)) / (max - min));
  const x = (i) => (1000 * (i + 0.5)) / buckets.length;
  const sticks = buckets
    .map((b, i) => (!b.n ? "" : "M" + x(i) + " " + y(b.min) + "V" + y(b.max)))
    .join("");
  const line = buckets
    .map((b, i) =>
      !b.n ? "" : (buckets[i - 1]?.n ? "L" : "M") + x(i) + " " + y(b.mean),
    )
    .join("");
  const point = buckets[hover];
  return (
    <div className={"trace " + channel}>
      <div className="split">
        <strong>{channel}</strong>
        <small>
          {values.length
            ? "Min " + fmt(min) + " · Max " + fmt(max)
            : "Không có mẫu hợp lệ"}
        </small>
      </div>
      {values.length > 0 && (
        <svg
          viewBox="0 0 1000 100"
          preserveAspectRatio="none"
          role="img"
          aria-label={"Biên độ " + channel + " theo thứ tự mẫu"}
          onPointerLeave={() => setHover(null)}
          onPointerMove={(ev) => {
            const r = ev.currentTarget.getBoundingClientRect();
            setHover(
              Math.min(
                buckets.length - 1,
                Math.floor(((ev.clientX - r.left) / r.width) * buckets.length),
              ),
            );
          }}
        >
          {[8, 50, 92].map((p) => (
            <path
              key={p}
              d={"M0 " + p + "h1000"}
              stroke="#dce3eb"
              strokeDasharray="4 4"
            />
          ))}
          <path
            d={sticks}
            fill="none"
            stroke="currentColor"
            strokeWidth="2.4"
            opacity=".56"
          />
          <path
            d={line}
            fill="none"
            stroke="currentColor"
            strokeWidth="1.65"
            vectorEffect="non-scaling-stroke"
          />
          {buckets.length < 80 &&
            buckets.map((b, i) =>
              b.n ? (
                <circle
                  key={i}
                  cx={x(i)}
                  cy={y(b.mean)}
                  r="3"
                  fill="currentColor"
                />
              ) : null,
            )}
          {point && (
            <path
              d={"M" + x(hover) + " 0v100"}
              stroke="#24354b"
              strokeWidth="2"
            />
          )}
        </svg>
      )}
      {point && (
        <small>
          Mẫu {fmt(point.from + 1)}–{fmt(point.to + 1)} · Min {fmt(point.min)} ·
          TB {fmt(point.mean)} · Max {fmt(point.max)}
        </small>
      )}
    </div>
  );
}
function Graph({ id, total, api }) {
  const [range, setRange] = useState([0, total - 1]),
    [data, set] = useState(),
    [err, error] = useState(""),
    [hover, highlight] = useState(null);
  const [start, end] = range;
  useEffect(() => {
    let live = true;
    set(null);
    error("");
    highlight(null);
    Promise.all(
      ["ch1", "ch2"].map((ch) =>
        api(
          "/runs/" +
            id +
            "/signal?axis=sampleIndex&channel=" +
            ch +
            "&from=" +
            start +
            "&to=" +
            end +
            "&maxBuckets=600",
        ),
      ),
    )
      .then((v) => {
        if (live) set(v);
      })
      .catch((e) => {
        if (live) error(e.message);
      });
    return () => {
      live = false;
    };
  }, [start, end, id]);
  const zoom = () => {
    const offset = Math.max(1, Math.floor((end - start + 1) / 4));
    setRange([start + offset, Math.max(start + offset, end - offset)]);
  };
  return (
    <section className="panel5">
      <div className="split">
        <h3>
          <Activity size={18} /> Tín hiệu hai kênh
        </h3>
        <div className="row">
          <button className="outline" disabled={start === end} onClick={zoom}>
            <ZoomIn size={15} />
            Phóng to
          </button>
          <button onClick={() => setRange([0, total - 1])}>
            <RotateCcw size={15} />
            Toàn bộ
          </button>
        </div>
      </div>
      <p>
        Thứ tự mẫu · Biên nhỏ nhất và lớn nhất, đường trung bình. Đơn vị gốc
        chưa xác nhận.
      </p>
      {err ? (
        <p role="alert">{err}</p>
      ) : !data ? (
        <p>Đang tải đồ thị…</p>
      ) : (
        data.map((g) => (
          <Trace key={g.channel} {...g} hover={hover} setHover={highlight} />
        ))
      )}
      <div className="split">
        <small>Mẫu {fmt(start + 1)}</small>
        <small>{fmt(end - start + 1)} mẫu</small>
        <small>{fmt(end + 1)}</small>
      </div>
      <form
        key={range.join("-")}
        className="zoom"
        onSubmit={(e) => {
          e.preventDefault();
          const fields = new FormData(e.currentTarget),
            a = Number(fields.get("a")),
            b = Number(fields.get("b"));
          if (a > b) {
            error("Mẫu đầu cần nhỏ hơn hoặc bằng mẫu cuối.");
            return;
          }
          error("");
          setRange([a - 1, b - 1]);
        }}
      >
        <label>
          Từ mẫu
          <input
            type="number"
            min={1}
            max={total}
            name="a"
            defaultValue={start + 1}
            required
          />
        </label>
        <label>
          Đến mẫu
          <input
            type="number"
            min={1}
            max={total}
            name="b"
            defaultValue={end + 1}
            required
          />
        </label>
        <button className="outline">Xem vùng</button>
      </form>
    </section>
  );
}
function Statistics({ result, api }) {
  const m = Object.fromEntries(result.metrics.map((x) => [x.code, x]));
  const n = m.raw_row_count.value;
  const p = result.provenance;
  return (
    <>
      <Graph id={result.runId} total={n} api={api} />
      <section className="panel5">
        <h3>
          <FlaskConical size={17} /> Thống kê toàn phiên
        </h3>
        <table>
          <thead>
            <tr>
              <th>Chỉ số</th>
              <th>ch1</th>
              <th>ch2</th>
            </tr>
          </thead>
          <tbody>
            {[
              ["min", "Nhỏ nhất"],
              ["max", "Lớn nhất"],
              ["mean", "Trung bình"],
              ["std", "Độ lệch chuẩn"],
              ["rms", "RMS"],
            ].map(([key, label]) => (
              <tr key={key}>
                <td>{label}</td>
                {["ch1", "ch2"].map((ch) => (
                  <td key={ch}>{fmt(m[ch + "_" + key].value, 7)}</td>
                ))}
              </tr>
            ))}
            <tr>
              <td>Dùng / loại</td>
              {["ch1", "ch2"].map((ch) => (
                <td key={ch}>
                  {fmt(m[ch + "_mean"].nUsed)} /{" "}
                  {fmt(m[ch + "_mean"].nExcluded)}
                </td>
              ))}
            </tr>
          </tbody>
        </table>
        <small>
          Độ lệch chuẩn tổng thể · RMS trên dữ liệu gốc. Dấu — cho biết kênh
          không có mẫu hợp lệ.
        </small>
      </section>
      <section className="panel5">
        <h3>
          <BarChart3 size={18} /> Phân bố mã
        </h3>
        <p>Tỷ lệ trên {fmt(n)} dòng. Mỗi mã giữ nguyên theo tệp gốc.</p>
        {Object.keys(m)
          .filter((k) => k.endsWith("_counts"))
          .sort((a, b) =>
            m[a].code === "battery_counts"
              ? 1
              : m[b].code === "battery_counts"
                ? -1
                : a.localeCompare(b),
          )
          .map((k) => (
            <details
              key={k}
              open={!["sensor_counts", "battery_counts"].includes(k)}
            >
              <summary>
                {k.split("_")[0]} · {Object.keys(m[k].value).length} mã
              </summary>
              {Object.entries(m[k].value)
                .sort(([a], [b]) => Number(a) - Number(b))
                .map(([code, v]) => (
                  <div className="frequency" key={code}>
                    <b>{code}</b>
                    <div>
                      <i style={{ width: (100 * v) / n + "%" }} />
                    </div>
                    <span>{fmt(v)}</span>
                    <span>{percent(v, n)}</span>
                  </div>
                ))}
              {m[k].nExcluded > 0 && (
                <small>{fmt(m[k].nExcluded)} ô không hợp lệ</small>
              )}
            </details>
          ))}
      </section>
      <div className="hint">
        Chưa tính được điểm {m.sleep_score ? "Sleep" : "Focus"} vì chưa có công
        thức được xác nhận. Thời lượng theo nhãn cần bảng mã và cơ sở thời gian.
      </div>
      <details className="panel5">
        <summary>Nguồn kết quả và phương pháp</summary>
        <p>
          CSV v{p.datasetVersion} · Thông tin phiên v{p.metadataRevision} ·{" "}
          {p.profile} v{p.profileVersion}
        </p>
        <p>
          {p.pipeline} v{p.pipelineVersion} · Python {p.python} · NumPy{" "}
          {p.numpy}
        </p>
        <small>SHA-256 tệp</small>
        <code>{p.sha256}</code>
        <small>SHA-256 thuật toán</small>
        <code>{p.codeDigest}</code>
      </details>
    </>
  );
}

function Quality({ qc }) {
  const n = qc.counts;
  const warnings = qc.findings.filter((x) => x.severity !== "INFO");
  return (
    <section className="panel5">
      <div className="split">
        <h3>
          {qc.verdict === "PASS" ? (
            <CheckCircle2 size={18} />
          ) : (
            <AlertCircle size={18} />
          )}{" "}
          Kiểm tra dữ liệu
        </h3>
        <b className={"quality " + qc.verdict}>{verdict[qc.verdict]}</b>
      </div>
      <div className="summary5">
        <div>
          <small>Dòng đã đọc</small>
          <b>{fmt(n.dataRows)}</b>
        </div>
        <div>
          <small>Cặp trùng giờ</small>
          <b>{fmt(n.equalAdjacentTimestamps)}</b>
        </div>
        <div>
          <small>Khoảng đồng hồ</small>
          <b>
            {qc.clock.spanMs == null
              ? "Chưa rõ"
              : fmt(qc.clock.spanMs / 1000, 3) + " s"}
          </b>
        </div>
      </div>
      {qc.clock.first && (
        <small>
          {qc.clock.first} → {qc.clock.last} · {n.midnightCandidates} lần có thể
          qua đêm · Bước tiến lớn nhất {fmt(n.largestForwardGapMs)} ms
        </small>
      )}
      {n.equalAdjacentTimestamps > 0 && (
        <small>
          Giữ nguyên các mẫu trùng giờ, kể cả {fmt(n.adjacentIdenticalRows)} cặp
          dòng giống nhau.
        </small>
      )}
      {warnings.map((x) => (
        <div className={"finding " + x.severity} key={x.code + x.column}>
          <b>
            {x.column || "Phiên đo"} ·{" "}
            {{
              EMPTY: "Ô trống",
              TEXT: "Sai kiểu số",
              NON_FINITE: "NaN hoặc vô cực",
              INVALID_TIME: "Sai định dạng giờ",
              BACKWARDS: "Giờ đi lùi",
              NO_VALID_VALUES: "Thiếu mẫu hợp lệ",
              CONFIRM_DATES: "Thiếu mốc giờ",
              CLOCK_METADATA_MISMATCH: "Mốc giờ chưa khớp",
              CLOCK_AMBIGUOUS: "Thời gian chưa rõ",
              MISSING_COLUMN: "Thiếu cột",
              SCHEMA_MISMATCH: "Sai cấu trúc",
            }[x.code] || x.code}{" "}
            {x.count > 1 ? "× " + fmt(x.count) : ""}
          </b>
          <p>{x.action}</p>
          {x.rows.length > 0 && (
            <small>
              Dòng CSV {x.rows.join(", ")}
              {x.rows.length < x.count ? " …" : ""}
            </small>
          )}
        </div>
      ))}
      {Object.entries(qc.excluded).map(([col, count]) => (
        <small key={col}>
          {col} · {fmt(count)} / {fmt(n.dataRows)} ô lỗi (
          {percent(count, n.dataRows)})
        </small>
      ))}
    </section>
  );
}

export function Sart({ items, download }) {
  return items.map(({ file, summary: r }) => (
    <section key={file.id} className="panel5">
      <div className="split">
        <h3>SART2 · {fmt(r.trials)} lượt thử</h3>
        {download?.(file)}
      </div>
      <small>
        {file.filename} · {file.uploader}
      </small>
      <div className="summary5">
        <div>
          <small>Chính xác</small>
          <b>{fmt(r.accuracy, 2)}%</b>
        </div>
        <div>
          <small>Phản hồi</small>
          <b>{fmt(r.rtMs, 2)} ms</b>
        </div>
        <div>
          <small>Tự chấm</small>
          <b>{fmt(r.meanRating, 2)}</b>
        </div>
      </div>
      <small>
        {r.correct} đúng · {r.omissions} bỏ sót · {r.commissions} nhấn nhầm ·{" "}
        {r.ratings} lần tự chấm
      </small>
      <details>
        <summary>Đối chiếu cách tính cũ</summary>
        <p>
          Loại luyện tập và dòng tự chấm khỏi lượt thử. Thời gian phản hồi là
          trung bình của {r.rtBlocks}/{r.blocks} khối có phản hồi dương.
        </p>
        <small>
          Cách cũ tính cả dòng tự chấm · {r.legacy.rows} dòng ·{" "}
          {fmt(r.legacy.accuracy, 2)}% · {fmt(r.legacy.rtMs, 2)} ms
        </small>
      </details>
    </section>
  ));
}

function SurveyInfo({ info }) {
  if (!info) return null;
  return (
    <section className="panel5">
      <h3>
        <ClipboardList size={17} /> Tự đánh giá trước và sau
      </h3>
      {info.status !== "PAIRED" ? (
        <p>
          {info.status === "STALE"
            ? "Thông tin phiên hoặc phiếu trước đã thay đổi. Mở Khảo sát để ghép lại."
            : info.status === "MISSING"
              ? "Chưa có phiếu sau cho phiên này."
              : "Phiếu sau chưa ghép với phiếu trước."}
        </p>
      ) : (
        <>
          <p>
            Trước buổi · Tập trung {fmt(info.before.focus)} · Buồn ngủ{" "}
            {fmt(info.before.sleepiness)} · Mệt {fmt(info.before.fatigue)} ·
            Căng thẳng {fmt(info.before.stress)}
          </p>
          <p>
            {Object.entries(info.after)
              .map(
                ([k, v]) =>
                  ({
                    now: "Tập trung hiện tại",
                    focus: "Tập trung trong bài",
                    quality: "Chất lượng ngủ",
                    times: "Số lần tỉnh",
                    comfort: "Thoải mái",
                  })[k] +
                  " " +
                  v,
              )
              .join(" · ")}
          </p>
          {info.focusDelta != null && (
            <b>
              Thay đổi tập trung tự chấm {info.focusDelta > 0 ? "+" : ""}
              {info.focusDelta} điểm
            </b>
          )}
          <small>Phiếu tự chấm tách riêng khỏi thống kê tín hiệu.</small>
        </>
      )}
      {info.baselineMean != null && (
        <small>
          Bảng hỏi nền · Trung bình 12 câu {fmt(info.baselineMean, 2)}/5
        </small>
      )}
    </section>
  );
}

export default function Results({ s, ctx, api, openFiles }) {
  const [data, set] = useState(null),
    [err, error] = useState(""),
    [key, pick] = useState(""),
    [rev, refresh] = useState(0),
    [busy, lock] = useState(false),
    [message, tell] = useState("");
  const base = "/sessions/" + s.id;
  const participant = ctx.user.role === "PARTICIPANT";
  const write = ctx.study.status === "RUNNING" || !participant;
  useEffect(() => {
    let active = true,
      timer;
    async function load() {
      try {
        const [rows, survey, sart] = await Promise.all([
          api(base + "/runs"),
          participant ? api(base + "/survey-summary") : null,
          api(base + "/sart"),
        ]);
        const checks = rows.filter((x) => x.kind === "QC");
        const current = checks.find((x) => !x.stale);
        const q = checks.find((x) => x.runId === key) || current;
        const a = q && rows.find((x) => x.qcRunId === q.runId);
        const [qc, result, history] = await Promise.all([
          q?.status === "SUCCEEDED"
            ? api("/runs/" + q.runId + "/qc-report")
            : null,
          a?.status === "SUCCEEDED"
            ? api("/runs/" + a.runId + "/results")
            : null,
          a?.status === "SUCCEEDED"
            ? api("/runs/" + a.runId + "/reviews")
            : null,
        ]);
        if (active) {
          set({ q, a, qc, result, checks, sart, survey, history });
          if (running(q) || running(a)) timer = setTimeout(load, 2000);
        }
      } catch (e) {
        if (active) {
          set(null);
          error(e.message);
        }
      }
    }
    load();
    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [rev, key]);
  const { q, a, qc, result, checks, survey, sart, history } = data || {};
  const current = a || q;
  async function action(verb) {
    if (busy) return;
    let reason;
    if (["retry", "cancel"].includes(verb)) {
      reason = window
        .prompt(verb === "retry" ? "Lý do chạy lại" : "Lý do hủy tác vụ")
        ?.trim();
      if (!reason) return;
    }
    lock(true);
    error("");
    tell("");
    try {
      if (reason) await api("/runs/" + current.runId + "/" + verb, { reason });
      else {
        const body = {
          profileId: q.profileId,
          sessionRevisionId: q.sessionRevisionId,
        };
        if (verb === "analyze") body.qcRunId = q.runId;
        const r = await api("/datasets/" + q.datasetId + "/" + verb, body);
        tell(
          r.status === "SUCCEEDED"
            ? "Đã có kết quả cho đúng phiên bản đầu vào này."
            : job[r.status],
        );
      }
    } catch (e) {
      error(e.message);
    } finally {
      lock(false);
      refresh((x) => x + 1);
    }
  }
  return (
    <div className="results5">
      <div className="split">
        <strong>
          {ctx.e.participantCode} ·{" "}
          {s.sessionType === "FOCUS" ? "Focus" : "Sleep"} ·{" "}
          {ctx.date.split("-").reverse().join("/")}
        </strong>
        {result && (
          <span className="draft5">
            {history?.selected ? "Đã chọn" : decision[result.reviewStatus]}
          </span>
        )}
      </div>
      {err && (
        <div role="alert" className="error">
          {err}
          <button
            onClick={() => {
              error("");
              refresh((x) => x + 1);
            }}
          >
            Tải lại
          </button>
        </div>
      )}
      {!data && !err && <p>Đang đọc kết quả…</p>}
      {data && (
        <>
          {q && (
            <>
              <label>
                Phiên bản đầu vào
                <select
                  value={q.runId}
                  onChange={(ev) => {
                    pick(ev.target.value);
                    set(null);
                    tell("");
                  }}
                >
                  {checks.map((r) => (
                    <option key={r.runId} value={r.runId}>
                      {r.profileName} v{r.profileVersion} · CSV v
                      {r.datasetVersion} · Thông tin v{r.metadataRevision} ·{" "}
                      {r.stale ? "Lịch sử" : "Đang dùng"} ·{" "}
                      {verdict[r.verdict] || job[r.status]}
                    </option>
                  ))}
                </select>
              </label>
              {q.stale && (
                <div className="hint">
                  Kết quả lịch sử. Phiên bản hiện tại có dữ liệu hoặc thông tin
                  khác.
                </div>
              )}
              <div className="split">
                <small>
                  {current.kind === "QC" ? "Kiểm tra" : "Phân tích"} ·{" "}
                  {job[current.status]} · Lần {current.attempt || 1}
                </small>
                {write && !q.stale && (
                  <div className="row">
                    {running(current) ? (
                      <button disabled={busy} onClick={() => action("cancel")}>
                        Hủy tác vụ
                      </button>
                    ) : ["FAILED", "CANCELED"].includes(current.status) ? (
                      <button
                        disabled={
                          busy ||
                          [
                            "UNSUPPORTED_INPUT",
                            "INPUT_CHANGED",
                            "TIME_LIMIT",
                            "HASH_MISMATCH",
                          ].includes(current.errorCode)
                        }
                        onClick={() => action("retry")}
                      >
                        Thử lại
                      </button>
                    ) : (
                      <>
                        <button
                          className="outline"
                          disabled={busy}
                          onClick={() => action("check")}
                        >
                          Check data
                        </button>
                        <button
                          className="primary"
                          disabled={busy || !qc?.capabilities.rowStatistics}
                          onClick={() => action("analyze")}
                        >
                          Analyze data
                        </button>
                      </>
                    )}
                  </div>
                )}
              </div>
              {message && <small role="status">{message}</small>}
              {running(current) && (
                <div className="hint" role="status">
                  {current.kind === "QC"
                    ? "Đang kiểm tra cấu trúc, số và thời gian"
                    : "Đang tính thống kê và dựng dữ liệu đồ thị"}{" "}
                  · {current.progress}%
                  <progress max="100" value={current.progress} />
                  <small>
                    Tỷ lệ byte đã đọc ở bước hiện tại. Bạn có thể đóng trang và
                    quay lại sau.
                  </small>
                </div>
              )}
              {current.status === "FAILED" && (
                <div className="error">
                  Xử lý chưa thành công · {current.errorCode}. Kiểm tra kho tệp
                  và thử lại hoặc nộp bản mới.
                </div>
              )}
              {write && (
                <MethodPicker {...{ api, q, s, refresh }} select={pick} />
              )}
              {qc && <Quality qc={qc} />}
              {result && history && (
                <ReviewPanel
                  key={"review-" + a.runId}
                  {...{ api, s, a, ctx, history, refresh }}
                />
              )}
              {qc?.verdict === "BLOCKED" && (
                <div className="hint">
                  Tệp đã lưu nhưng lỗi cấu trúc chặn phân tích. Hãy sửa CSV, nộp
                  bản mới và chọn bản đó trong danh sách tệp.
                  <button onClick={openFiles}>Mở tệp và phiên bản</button>
                </div>
              )}
              {result && (
                <Statistics key={result.runId} result={result} api={api} />
              )}
            </>
          )}
          {!q && <p>Chưa có CSV tín hiệu đang dùng.</p>}
          {!q?.stale && (
            <>
              <SurveyInfo info={survey} />
              <Sart items={sart} />
            </>
          )}
          <button className="outline" onClick={openFiles}>
            Xem tệp gốc và tham chiếu
          </button>
        </>
      )}
    </div>
  );
}
