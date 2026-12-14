import React, { useEffect, useRef, useState } from "react";
import {
  CloudUpload,
  Download,
  FileSpreadsheet,
  Pause,
  CheckCircle2,
  Image as Photo,
  RefreshCw,
} from "lucide-react";
import "./files.css";
import { Sart } from "./Results";

const bytes = (n) => n.toLocaleString("vi-VN") + " byte";
const size = (n) =>
  n >= 1048576
    ? (n / 1048576).toLocaleString("vi-VN", { maximumFractionDigits: 2 }) +
      " MiB"
    : bytes(n);
const day = (d) => d?.split("-").reverse().join("/");
const received = (u) => u.parts.reduce((n, p) => n + p.byteSize, 0);
const failure = {
  SART_HEADER: "Thiếu cột SART2. Kiểm tra loại CSV đã chọn.",
  SART_ROW: "Dòng SART2 có dữ liệu sai định dạng. Kiểm tra lại bản xuất gốc.",
  SART_EMPTY: "Không tìm thấy lượt thử chính thức trong CSV SART2.",
  CHECKSUM_MISMATCH: "SHA-256 không khớp. Kiểm tra lại bản gốc rồi nộp mới.",
  INVALID_IMAGE:
    "Ảnh hỏng hoặc sai định dạng. Hãy chọn PNG hoặc JPEG đọc được.",
  IMAGE_LIMIT: "Chọn ảnh tĩnh có tối đa 20 triệu điểm ảnh.",
  SIZE_MISMATCH: "Dung lượng không khớp. Hãy nộp lại từ tệp gốc.",
  SESSION_LOCKED: "Phiên đo đã bị khóa.",
};

function checksum(file, signal, progress) {
  return new Promise((resolve, reject) => {
    const worker = new Worker(new URL("./hash.js", import.meta.url), {
      type: "module",
    });
    function stop() {
      worker.terminate();
      signal.removeEventListener("abort", cancel);
    }
    function cancel() {
      stop();
      reject(signal.reason);
    }
    signal.addEventListener("abort", cancel);
    worker.postMessage(file);
    worker.onerror = () => {
      stop();
      reject(Error("Không thể tính SHA-256."));
    };
    worker.onmessage = ({ data }) => {
      if (data.failed) {
        stop();
        reject(Error("Không đọc được tệp. Hãy chọn lại."));
      } else if (data.sha) {
        stop();
        resolve(data.sha);
      } else progress(data.loaded);
    };
  });
}
function send(url, chunk, token, signal, progress) {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    const abort = () => xhr.abort();
    xhr.open("PUT", url);
    xhr.setRequestHeader("X-CSRF-Token", token);
    xhr.upload.onprogress = (e) => progress(e.loaded);
    xhr.responseType = "json";
    xhr.timeout = 180000;
    xhr.onload = () =>
      xhr.status === 200
        ? resolve()
        : reject(
            Error(
              xhr.response?.title ||
                "Phần tải chưa được xác nhận. Hãy tiếp tục.",
            ),
          );
    xhr.onerror = xhr.ontimeout = () =>
      reject(Error("Mất kết nối. Khi có mạng, chọn đúng tệp để tiếp tục."));
    xhr.onabort = () => reject(signal.reason);
    xhr.onloadend = () => signal.removeEventListener("abort", abort);
    signal.addEventListener("abort", abort);
    xhr.send(chunk);
  });
}

export default function Files({
  s,
  ctx,
  canEdit,
  api,
  list,
  token,
  showReport,
}) {
  const base = "/sessions/" + s.id;
  const [data, setData] = useState(null),
    [err, error] = useState(""),
    [notice, tell] = useState("");
  const [picked, pick] = useState(null),
    [target, resume] = useState(null),
    [busy, lock] = useState(false);
  const [progress, show] = useState(null),
    [replace, select] = useState(null);
  const controller = useRef(null),
    input = useRef(null),
    live = useRef(true),
    revision = useRef(0);
  const image = picked && /\.(png|jpe?g)$/i.test(picked.name);
  const hint = picked?.name.match(/\d{4}-\d{2}-\d{2}/)?.[0];
  const focus = s.sessionType === "FOCUS";
  async function refresh() {
    const seq = ++revision.current;
    const [datasets, refs, uploads, session, sart] = await Promise.all([
      list(base + "/datasets"),
      list(base + "/references"),
      canEdit ? api(base + "/uploads") : { items: [] },
      api(base),
      focus ? api(base + "/sart") : [],
    ]);
    if (seq === revision.current && live.current)
      setData({ datasets, refs, uploads, session, sart });
    return { datasets, refs, uploads, session };
  }
  useEffect(() => {
    live.current = true;
    refresh().catch((e) => error(e.message));
    return () => {
      live.current = false;
      controller.current?.abort();
    };
  }, []);
  const waiting = data?.uploads.items.some((u) => u.status === "COMPLETING");
  useEffect(() => {
    if (!waiting || busy) return;
    const id = setTimeout(() => refresh().catch((e) => error(e.message)), 1500);
    return () => clearTimeout(id);
  }, [data, busy]);
  function reset() {
    pick(null);
    resume(null);
    if (input.current) input.current.value = "";
  }
  async function act(fn) {
    if (busy) return;
    lock(true);
    error("");
    tell("");
    const op = new AbortController();
    controller.current = op;
    try {
      await fn(op.signal);
    } catch (ex) {
      if (op.signal.aborted)
        tell(
          "Đã tạm dừng. Có thể tiếp tục trong 24 giờ kể từ phần tải gần nhất.",
        );
      else
        error(ex.message || "Kết nối bị gián đoạn. Mở lại phiên để tiếp tục.");
    } finally {
      show(null);
      controller.current = null;
      if (live.current) {
        try {
          await refresh();
        } catch {
          error(
            "Không thể cập nhật trạng thái. Hãy kiểm tra kết nối và làm mới.",
          );
        }
        lock(false);
      }
    }
  }
  function choose(file, u = null) {
    error("");
    tell("");
    const pending =
      u ||
      data.uploads.items.find(
        (item) =>
          ["UPLOADING", "INITIATED"].includes(item.status) &&
          item.filename === file?.name &&
          item.byteSize === file?.size,
      );
    resume(pending || null);
    pick(file || null);
    if (!file) return;
    const isImage = /\.(png|jpe?g)$/i.test(file.name);
    const limit = data.uploads.limits[isImage ? "REFERENCE" : "RAW"];
    if (
      !file.size ||
      (!isImage && !/\.csv$/i.test(file.name)) ||
      file.size > limit
    ) {
      reset();
      error("Chọn CSV, PNG hoặc JPG không rỗng, tối đa " + size(limit) + ".");
    } else if (u && (u.filename !== file.name || u.byteSize !== file.size)) {
      reset();
      error("Tên hoặc dung lượng không khớp. Chọn lại " + u.filename + ".");
    }
  }
  async function upload(signal, form) {
    const file = picked;
    const purpose = image
      ? "REFERENCE"
      : target?.purpose || form.get("purpose") || "RAW";
    if (file.size > data.uploads.limits[purpose])
      throw Error(
        "Giới hạn dung lượng " + size(data.uploads.limits[purpose]) + ".",
      );
    const track = (label, loaded, pausable = true) =>
      show({ label, loaded, total: file.size, pausable });
    track("Đang tính SHA-256", 0);
    const sha = await checksum(file, signal, (n) =>
      track("Đang tính SHA-256", n),
    );
    signal.throwIfAborted();
    const uploads = await api(base + "/uploads");
    const previous =
      target ||
      uploads.items.find(
        (u) =>
          u.filename === file.name &&
          u.byteSize === file.size &&
          ["INITIATED", "UPLOADING"].includes(u.status),
      );
    let u;
    if (previous) {
      if (previous.expectedSha256 !== sha)
        throw Error(
          "Nội dung khác lượt tải dở. Chọn đúng tệp hoặc hủy lượt cũ trước khi nộp mới.",
        );
      u = await api("/uploads/" + previous.id);
    } else {
      const body = {
        filename: file.name,
        byteSize: file.size,
        expectedSha256: sha,
        purpose,
        mediaType: image
          ? /\.png$/i.test(file.name)
            ? "image/png"
            : "image/jpeg"
          : "text/csv",
      };
      if (image) {
        body.reference = Object.fromEntries(
          [...form].filter(([, v]) => v.trim()),
        );
        if (body.reference.reportedValue)
          body.reference.reportedValue = Number(body.reference.reportedValue);
      } else body.schemaVersion = purpose === "SART" ? "sart2-v1" : "v1";
      signal.throwIfAborted();
      u = await api(base + "/uploads", body);
    }
    const path = "/uploads/" + u.id;
    if (["INITIATED", "UPLOADING"].includes(u.status)) {
      let sent = received(u);
      const have = new Set(u.parts.map((p) => p.partNumber));
      for (let n = 1; n <= Math.ceil(file.size / u.partSize); n++) {
        signal.throwIfAborted();
        if (have.has(n)) continue;
        const label =
          "Đang tải phần " + n + "/" + Math.ceil(file.size / u.partSize);
        track(label, sent);
        const chunk = file.slice((n - 1) * u.partSize, n * u.partSize);
        const { items } = await api(path + "/part-urls", { partNumbers: [n] });
        signal.throwIfAborted();
        await send(items[0].url, chunk, token(), signal, (loaded) =>
          track(label, sent + loaded),
        );
        sent += chunk.size;
      }
      signal.throwIfAborted();
      track("Đang xác nhận các phần", file.size, false);
      u = await api(path + "/complete", { expectedSha256: sha });
    }
    reset();
    track("Đã gửi đủ byte · Đang xác minh", file.size, false);
    for (let i = 0; u.status === "COMPLETING" && i < 20; i++) {
      await new Promise((r) => setTimeout(r, 750));
      signal.throwIfAborted();
      u = await api(path);
    }
    if (u.status === "COMPLETING")
      tell(
        "Đã gửi đủ các phần. Có thể đóng cửa sổ và xem lại trạng thái trong phiên đo.",
      );
    else if (u.status === "COMPLETED")
      tell(
        image
          ? "Đã lưu ảnh tham chiếu."
          : purpose === "SART"
            ? "Đã tính kết quả SART2 riêng."
            : "Đã xác minh tệp. Xem bản đang dùng bên dưới.",
      );
    else if (u.status !== "FAILED")
      error("Lượt tải không còn hiệu lực. Vui lòng nộp lại.");
  }
  const download = (f) => (
    <a
      className="download"
      href={"/api/v1/files/" + f.id + "/download"}
      download
      aria-label={"Tải về " + f.filename}
    >
      <Download size={16} /> Tải về
    </a>
  );
  const meta = (f) => (
    <>
      <small>
        {f.uploader} ·{" "}
        {new Date(f.uploadedAt).toLocaleString("vi-VN", {
          timeZone: ctx.study.defaultTimezone,
        })}{" "}
        · {size(f.byteSize)}
      </small>
      <details>
        <summary>SHA-256 · {bytes(f.byteSize)}</summary>
        <code>{f.sha256}</code>
      </details>
    </>
  );
  return (
    <div className="filePanel">
      <div className="split fileHeading">
        <div>
          <b>
            {ctx.e.participantCode} · {day(ctx.date)} ·{" "}
            {focus ? "Focus" : "Sleep"}
          </b>
          <small>
            {s.sessionCode} · {ctx.study.defaultTimezone}
          </small>
        </div>
        <button
          disabled={busy}
          onClick={() => act(async () => {})}
          aria-label="Làm mới trạng thái"
        >
          <RefreshCw size={17} />
        </button>
      </div>
      {err && (
        <div role="alert" className="error">
          {err}
        </div>
      )}
      {notice && (
        <div role="status" className="hint">
          {notice}
        </div>
      )}
      {!data && !err && <p>Đang đọc dữ liệu…</p>}
      {data && (
        <>
          {canEdit && (
            <>
              {data.uploads.items.map((u) => (
                <div className="fileCard" key={u.id}>
                  <b>{u.filename}</b>
                  {u.status === "FAILED" ? (
                    <small className="failed">
                      {failure[u.errorCode] ||
                        "Không xác minh được tệp. Hãy nộp lại."}
                    </small>
                  ) : u.status === "COMPLETING" ? (
                    <small>
                      {u.errorCode === "RETRY_PENDING"
                        ? "Chưa xác minh được. Máy chủ sẽ thử lại."
                        : "Đang ghép và xác minh SHA-256…"}
                    </small>
                  ) : (
                    <>
                      <small>
                        Đã nhận {bytes(received(u))} / {bytes(u.byteSize)} · Hết
                        hạn {new Date(u.expiresAt).toLocaleString("vi-VN")}
                      </small>
                      <div className="row">
                        <button
                          className="outline"
                          disabled={busy}
                          onClick={() => {
                            reset();
                            resume(u);
                            input.current.click();
                          }}
                        >
                          Chọn lại để tiếp tục
                        </button>
                        <button
                          disabled={busy}
                          onClick={() => {
                            if (
                              window.confirm(
                                "Hủy lượt tải dở của " + u.filename + "?",
                              )
                            )
                              act(async () => {
                                await api("/uploads/" + u.id + "/abort", {
                                  reason: "Người nộp hủy lượt tải dở",
                                });
                                reset();
                                tell("Đã hủy lượt tải.");
                              });
                          }}
                        >
                          Hủy lượt tải
                        </button>
                      </div>
                    </>
                  )}
                </div>
              ))}
              <form
                className="uploadForm"
                onSubmit={(e) => {
                  e.preventDefault();
                  const form = new FormData(e.currentTarget);
                  act((signal) => upload(signal, form));
                }}
              >
                <label
                  className="picker"
                  onDragOver={(e) => e.preventDefault()}
                  onDrop={(e) => {
                    e.preventDefault();
                    if (!busy) choose(e.dataTransfer.files[0]);
                  }}
                >
                  <CloudUpload size={26} />
                  <strong>{picked?.name || "Chọn hoặc thả tệp vào đây"}</strong>
                  <small>
                    {picked
                      ? bytes(picked.size)
                      : "CSV đến " +
                        size(data.uploads.limits.RAW) +
                        " · PNG, JPG đến " +
                        size(data.uploads.limits.REFERENCE)}
                  </small>
                  <input
                    ref={input}
                    aria-label="Chọn CSV hoặc ảnh"
                    type="file"
                    accept=".csv,.png,.jpg,.jpeg"
                    disabled={busy}
                    onChange={(e) => choose(e.target.files[0], target)}
                    onCancel={() => resume(null)}
                  />
                </label>
                {picked && !busy && (
                  <>
                    {focus && !image && (
                      <label>
                        Loại dữ liệu CSV
                        <select
                          key={picked.name}
                          name="purpose"
                          disabled={!!target}
                          defaultValue={
                            target?.purpose ||
                            (/^sart2_/i.test(picked.name) ? "SART" : "RAW")
                          }
                        >
                          <option value="RAW">Tín hiệu Focus</option>
                          <option value="SART">
                            Bài kiểm tra SART2 · tối đa 10 MiB
                          </option>
                        </select>
                      </label>
                    )}
                    {hint && hint !== ctx.date && (
                      <div className="hint">
                        Tên tệp gợi ý ngày {day(hint)}. Phiên đo vẫn thuộc ngày{" "}
                        {day(ctx.date)}.
                      </div>
                    )}
                    {image && !target && (
                      <>
                        <label>
                          Ngày trên ảnh (bắt buộc)
                          <input
                            type="date"
                            required
                            name="referenceDate"
                            defaultValue={hint || ctx.date}
                          />
                        </label>
                        <label>
                          Nguồn ảnh và ghi chú
                          <input
                            name="notes"
                            maxLength={2000}
                            placeholder="Ví dụ ứng dụng trên điện thoại"
                          />
                        </label>
                        <label>
                          Đối chiếu với phiếu cá nhân
                          <select name="metricCode">
                            <option value="">Tham chiếu khác</option>
                            <option value={"APP_" + s.sessionType}>
                              Điểm {s.sessionType} trên ứng dụng
                            </option>
                          </select>
                        </label>
                        <div className="refFields">
                          <label>
                            Tên chỉ số
                            <input name="originalLabel" maxLength={200} />
                          </label>
                          <label>
                            Giá trị
                            <input
                              type="number"
                              step="any"
                              name="reportedValue"
                            />
                          </label>
                          <label>
                            Đơn vị
                            <input name="reportedUnit" maxLength={48} />
                          </label>
                        </div>
                      </>
                    )}
                    <button className="primary">
                      <CloudUpload size={18} />
                      {target ? "Tiếp tục tải" : "Xác nhận nộp"} ·{" "}
                      {ctx.e.participantCode} · {day(ctx.date)}
                    </button>
                  </>
                )}
                {progress && (
                  <div role="status">
                    <div className="split">
                      <b>{progress.label}</b>
                      <span>
                        {Math.floor((100 * progress.loaded) / progress.total)}%
                      </span>
                    </div>
                    <progress
                      max={progress.total}
                      value={progress.loaded}
                      aria-label={progress.label}
                    />
                    <small>
                      {bytes(progress.loaded)} / {bytes(progress.total)}
                    </small>
                    {progress.pausable ? (
                      <button
                        type="button"
                        onClick={() => controller.current?.abort()}
                      >
                        <Pause size={15} />
                        Tạm dừng
                      </button>
                    ) : (
                      <small>
                        Có thể đóng cửa sổ sau khi máy chủ nhận đủ các phần.
                      </small>
                    )}
                  </div>
                )}
              </form>
            </>
          )}
          {data.session.selectedDatasetId && (
            <button disabled={busy} className="outline" onClick={showReport}>
              Xem kiểm tra và phân tích
            </button>
          )}
          <Sart items={data.sart} download={download} />
          <h3>
            <FileSpreadsheet size={18} /> CSV gốc · {data.datasets.length}
          </h3>
          {!data.datasets.length ? (
            <small>Chưa có bản CSV đã xác minh.</small>
          ) : (
            <small>
              Bản đầu tiên được chọn tự động. Mỗi bản mới được kiểm tra riêng.
            </small>
          )}
          {data.datasets.map((d) => {
            const f = d.rawFile,
              current = d.id === data.session.selectedDatasetId;
            const canonical = data.datasets.find(
              (x) => x.id === d.canonicalDatasetId,
            );
            return (
              <div
                key={d.id}
                className={"fileCard" + (current ? " current" : "")}
              >
                <div className="split">
                  <b>
                    Bản {d.versionNo} · {f.filename}
                  </b>
                  {current ? (
                    <span className="chosenFile">
                      <CheckCircle2 size={15} /> Đang dùng
                    </span>
                  ) : canonical ? (
                    <small>Trùng bản {canonical.versionNo}</small>
                  ) : (
                    <small>Bản lưu</small>
                  )}
                </div>
                {meta(f)}
                <div className="split">
                  {download(f)}
                  {canEdit && !canonical && !current && (
                    <button disabled={busy} onClick={() => select(d.id)}>
                      Chọn bản này
                    </button>
                  )}
                </div>
                {replace === d.id && !current && (
                  <form
                    onSubmit={(e) => {
                      e.preventDefault();
                      const reason = e.currentTarget.elements.reason.value;
                      act(async () => {
                        await api(base + "/select-dataset", {
                          datasetId: d.id,
                          version: data.session.version,
                          reason,
                        });
                        select(null);
                        tell(
                          "Đã chọn bản " +
                            d.versionNo +
                            ". Các bản trước vẫn được lưu.",
                        );
                      });
                    }}
                  >
                    <label>
                      Lý do thay bản (bắt buộc)
                      <input name="reason" maxLength={500} required />
                    </label>
                    <div className="row">
                      <button className="primary" disabled={busy}>
                        Xác nhận thay bản
                      </button>
                      <button type="button" onClick={() => select(null)}>
                        Bỏ qua
                      </button>
                    </div>
                  </form>
                )}
              </div>
            );
          })}
          <h3>
            <Photo size={18} /> Tham chiếu · {data.refs.length}
          </h3>
          <small>
            Số liệu từ ảnh được lưu riêng, không tham gia tính toán.
          </small>
          {data.refs.map((r) => (
            <div key={r.id} className="fileCard">
              <b>
                {r.file?.filename || "Ghi chú"} ·{" "}
                {day(r.referenceDate) || "Chưa rõ ngày"}
              </b>
              <p>{r.notes}</p>
              <p>
                {r.originalLabel} {r.reportedValue} {r.reportedUnit}
              </p>
              {r.file && (
                <>
                  {meta(r.file)}
                  {download(r.file)}
                </>
              )}
            </div>
          ))}
        </>
      )}
    </div>
  );
}
