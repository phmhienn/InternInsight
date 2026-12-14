import React, { useEffect, useState } from "react";
import {
  Download,
  History,
  CheckCircle2,
  ShieldCheck,
  SlidersHorizontal,
  FileDown,
} from "lucide-react";
export const decision = {
  UNREVIEWED: "Chưa duyệt",
  ACCEPTED: "Đã chấp nhận",
  REJECTED: "Đã từ chối",
};
const jobs = {
  SUCCEEDED: "Sẵn sàng",
  QUEUED: "Đang chờ",
  RUNNING: "Đang tạo",
  CANCELED: "Đã hủy",
  FAILED: "Tạo tệp lỗi",
};
const time = (s) => new Date(s).toLocaleString("vi-VN");
const profileTitle = (p) => p.code + " · v" + p.versionNo;

export function ReportList({ api, rev = 0, only }) {
  const [rows, setRows] = useState([]),
    [err, error] = useState(""),
    [tick, reload] = useState(0);
  useEffect(() => {
    let live = true,
      timer;
    async function read() {
      try {
        const data = only
          ? [await api("/exports/" + only)]
          : await api("/exports");
        if (!live) return;
        error("");
        setRows(data);
        if (data.some((x) => ["QUEUED", "RUNNING"].includes(x.status)))
          timer = setTimeout(read, 1800);
      } catch (e) {
        if (live) {
          error(e.message);
          setRows([]);
        }
      }
    }
    read();
    return () => {
      live = false;
      clearTimeout(timer);
    };
  }, [rev, only, tick]);
  return (
    <div className="reports6">
      {!only && (
        <div className="split">
          <h3>
            <History size={18} /> Tệp đã yêu cầu
          </h3>
          <button onClick={() => reload((x) => x + 1)}>Làm mới</button>
        </div>
      )}
      {err && (
        <p role="alert" className="error">
          {err}
        </p>
      )}
      {!only && !rows.length && !err && (
        <small>Chưa có tệp báo cáo trong phạm vi hiện tại.</small>
      )}
      {rows.map((x) => (
        <div key={x.exportId} className="split entry">
          <div>
            <b>
              {x.format} ·{" "}
              {x.historical
                ? "Lịch sử"
                : x.preview
                  ? "Chưa xác nhận"
                  : "Đã duyệt và chọn"}
            </b>
            <small>
              {time(x.snapshotAt)} · {x.count} kết quả · {jobs[x.status]}
              {x.status === "FAILED" &&
                " · " + (x.errorCode || "Vui lòng thử lại")}
            </small>
            {x.stale && (
              <small className="warn6">
                Đầu vào hoặc quyết định đã thay đổi sau mốc báo cáo.
              </small>
            )}
          </div>
          {x.status === "SUCCEEDED" ? (
            <a
              className="link6"
              href={"/api/v1/exports/" + x.exportId + "/download"}
              download
            >
              <Download size={15} /> Tải {x.format}
            </a>
          ) : (
            ["QUEUED", "RUNNING"].includes(x.status) && (
              <button
                onClick={async () => {
                  try {
                    await api("/exports/" + x.exportId + "/cancel", {
                      reason: "Hủy từ danh sách báo cáo",
                    });
                    reload((v) => v + 1);
                  } catch (e) {
                    error(e.message);
                  }
                }}
              >
                Hủy
              </button>
            )
          )}
        </div>
      ))}
    </div>
  );
}

export function ExportForm({ api, ids, mode, asOf, onCreated }) {
  const [busy, setBusy] = useState(false),
    [err, error] = useState(""),
    [file, setFile] = useState("");
  return (
    <>
      <form
        className="export6"
        onSubmit={async (ev) => {
          ev.preventDefault();
          if (busy) return;
          const f = new FormData(ev.currentTarget);
          setBusy(true);
          error("");
          setFile("");
          try {
            const r = await api("/exports", {
              runIds: ids,
              format: f.get("format"),
              preview: mode === "preview",
              historical: mode === "historical",
              ...(asOf ? { asOf } : {}),
              note: f.get("note"),
            });
            if (onCreated) onCreated();
            else setFile(r.exportId);
          } catch (e) {
            error(e.message);
          } finally {
            setBusy(false);
          }
        }}
      >
        <label>
          Định dạng
          <select name="format">
            <option value="pdf">PDF</option>
            <option value="xlsx">Excel</option>
            <option value="csv">CSV</option>
          </select>
        </label>
        <label>
          Ghi chú
          <textarea
            name="note"
            rows={1}
            maxLength={500}
            placeholder="Không bắt buộc"
          />
        </label>
        <button
          className="primary"
          disabled={busy || !ids.length || ids.length > 100}
        >
          <FileDown size={16} />
          {busy ? "Đang gửi…" : "Xuất báo cáo"} ({ids.length})
        </button>
      </form>
      {ids.length > 100 && (
        <p className="error">Chọn tối đa 100 kết quả mỗi lần.</p>
      )}
      {err && (
        <p role="alert" className="error">
          {err}
        </p>
      )}
      {file && <ReportList api={api} only={file} />}
    </>
  );
}

export function ReviewPanel({ ctx, api, s, a, history, refresh }) {
  const [busy, lock] = useState(false),
    [err, error] = useState(""),
    [action, set] = useState(""),
    [mode, pick] = useState("preview");
  const canReview = ctx.user.role === "ADMIN";
  const latest = history.items[0]?.decision || "UNREVIEWED";
  const historic = history.selections.find((x) => x.createdAt === mode);
  async function submit(ev) {
    ev.preventDefault();
    if (!action || busy) return;
    const reason = new FormData(ev.currentTarget).get("reason").trim();
    if (!reason) {
      error("Cần ghi lý do.");
      return;
    }
    lock(true);
    error("");
    try {
      const choice = action === "SELECT";
      await api(
        choice
          ? "/sessions/" + s.id + "/result-selections"
          : "/runs/" + a.runId + "/reviews",
        {
          version: history.version,
          reason,
          ...(choice ? { runId: a.runId } : { decision: action }),
        },
      );
      set("");
      pick("preview");
      refresh((x) => x + 1);
    } catch (e) {
      error(e.message);
      set("");
      refresh((x) => x + 1);
    } finally {
      lock(false);
    }
  }
  return (
    <section className="panel5 review6">
      <div className="split">
        <h3>
          <ShieldCheck size={18} /> Duyệt và chọn kết quả
        </h3>
        <b
          className={
            "quality " +
            (history.selected ? "PASS" : latest === "REJECTED" ? "BLOCKED" : "")
          }
        >
          {history.selected ? "Đang dùng cho báo cáo" : decision[latest]}
        </b>
      </div>
      {history.items.length > 0 && (
        <p>
          {history.items[0].reviewer} · {history.items[0].reason}
        </p>
      )}
      {canReview && !a.stale && !action && (
        <div className="row">
          {latest !== "ACCEPTED" && (
            <button className="outline" onClick={() => set("ACCEPTED")}>
              Chấp nhận
            </button>
          )}
          {latest === "ACCEPTED" && !history.selected && (
            <button className="primary" onClick={() => set("SELECT")}>
              <CheckCircle2 size={15} />
              Chọn làm kết quả chính thức
            </button>
          )}
          {latest !== "REJECTED" && (
            <button className="reject6" onClick={() => set("REJECTED")}>
              Từ chối
            </button>
          )}
        </div>
      )}
      {action && (
        <form onSubmit={submit}>
          {action === "REJECTED" && history.selected && (
            <div className="hint">
              Kết quả sẽ rời báo cáo hiện hành. Quyết định trước vẫn được lưu.
            </div>
          )}
          <label>
            Lý do{" "}
            {action === "ACCEPTED"
              ? "chấp nhận"
              : action === "SELECT"
                ? "chọn bản chính thức"
                : "từ chối"}{" "}
            (bắt buộc)
            <textarea name="reason" rows="2" required maxLength={500} />
          </label>
          <div className="row">
            <button className="primary" disabled={busy}>
              Xác nhận
            </button>
            <button type="button" onClick={() => set("")}>
              Bỏ qua
            </button>
          </div>
        </form>
      )}
      {err && <p className="error">{err}</p>}
      {!!history.items.length && (
        <details>
          <summary>Lịch sử duyệt và lựa chọn</summary>
          {[...history.items, ...history.selections]
            .sort((x, y) => y.createdAt.localeCompare(x.createdAt))
            .map((x) => (
              <div key={x.id} className="entry">
                <b>{decision[x.decision] || "Chọn cho báo cáo"}</b> ·{" "}
                {x.reviewer || x.selectedByName} · {time(x.createdAt)}
                <p>{x.reason}</p>
              </div>
            ))}
        </details>
      )}
      <details>
        <summary>Xuất riêng kết quả này</summary>
        <label>
          Chế độ báo cáo
          <select value={mode} onChange={(ev) => pick(ev.target.value)}>
            <option value="preview">Xem trước · Chưa xác nhận</option>
            {history.selected && (
              <option value="official">Đã duyệt và chọn</option>
            )}
            {history.selections.map((x) => (
              <option key={x.id} value={x.createdAt}>
                Lịch sử · {time(x.createdAt)}
              </option>
            ))}
          </select>
        </label>
        <ExportForm
          key={mode}
          api={api}
          ids={[a.runId]}
          mode={historic ? "historical" : mode}
          asOf={historic?.createdAt}
        />
      </details>
    </section>
  );
}

export function MethodPicker({ api, q, s, select, refresh }) {
  const [options, set] = useState([]),
    [err, error] = useState(""),
    [busy, lock] = useState(false);
  useEffect(() => {
    api("/analysis-profiles?sessionType=" + s.sessionType)
      .then((d) => set(d.items.filter((x) => x.state === "PUBLISHED")))
      .catch((e) => error(e.message));
  }, [s.sessionType]);
  if (q.stale || options.length < 2) return err ? <p>{err}</p> : null;
  return (
    <details className="panel5">
      <summary>Kiểm tra bằng cấu hình khác</summary>
      <form
        onSubmit={async (ev) => {
          ev.preventDefault();
          lock(true);
          error("");
          try {
            const next = await api("/datasets/" + q.datasetId + "/check", {
              profileId: new FormData(ev.currentTarget).get("profile"),
              sessionRevisionId: q.sessionRevisionId,
            });
            select(next.runId);
            refresh((x) => x + 1);
          } catch (e) {
            error(e.message);
          } finally {
            lock(false);
          }
        }}
      >
        <label>
          Cấu hình đã công bố
          <select name="profile">
            {options
              .filter((x) => x.id !== q.profileId)
              .map((x) => (
                <option key={x.id} value={x.id}>
                  {profileTitle(x)}
                </option>
              ))}
          </select>
        </label>
        <button disabled={busy} className="outline">
          Kiểm tra theo cấu hình
        </button>
      </form>
      {err && <div className="error">{err}</div>}
    </details>
  );
}

export function Profiles({ api, study }) {
  const [options, set] = useState([]),
    [policy, update] = useState(null),
    [err, error] = useState(""),
    [notice, tell] = useState(""),
    [tick, reload] = useState(0),
    [busy, lock] = useState(false);
  const url = "/studies/" + study.id + "/analysis-policies";
  useEffect(() => {
    let live = true;
    Promise.all([api("/analysis-profiles"), api(url)])
      .then(([p, d]) => {
        if (live) {
          set(p.items);
          update(d);
        }
      })
      .catch((e) => error(e.message));
    return () => {
      live = false;
    };
  }, [url, tick]);
  async function save(path, data, method, notice) {
    if (busy) return;
    lock(true);
    error("");
    tell("");
    try {
      await api(path, data, method);
      tell(notice);
      reload((x) => x + 1);
    } catch (e) {
      error(e.message);
    } finally {
      lock(false);
    }
  }
  return (
    <section className="card profiles6">
      <h2>
        <SlidersHorizontal size={18} /> Cấu hình phân tích
      </h2>
      <p>{study.name} · Thống kê mô tả v1</p>
      {policy && (
        <form
          key={policy.version}
          onSubmit={(ev) => {
            ev.preventDefault();
            const f = new FormData(ev.currentTarget);
            save(
              url,
              {
                version: policy.version,
                items: policy.items.map((x) => ({
                  sessionType: x.sessionType,
                  defaultProfileId: f.get(x.sessionType),
                  autoAnalyze: f.has(x.sessionType + "-auto"),
                })),
              },
              "PUT",
              "Đã lưu mặc định cho lần kiểm tra mới.",
            );
          }}
        >
          {policy.items.map((x) => (
            <div key={x.sessionType}>
              <label>
                Mặc định {x.sessionType}
                <select name={x.sessionType} defaultValue={x.defaultProfileId}>
                  {options
                    .filter(
                      (p) =>
                        p.state === "PUBLISHED" &&
                        p.sessionType === x.sessionType,
                    )
                    .map((p) => (
                      <option key={p.id} value={p.id}>
                        {profileTitle(p)}
                      </option>
                    ))}
                </select>
              </label>
              <label className="check">
                <input
                  type="checkbox"
                  name={x.sessionType + "-auto"}
                  defaultChecked={x.autoAnalyze}
                />{" "}
                Tự phân tích sau kiểm tra
              </label>
            </div>
          ))}
          <button className="outline" disabled={busy}>
            Lưu cấu hình mặc định
          </button>
        </form>
      )}
      <details>
        <summary>Tạo cấu hình mới</summary>
        <form
          onSubmit={(ev) => {
            ev.preventDefault();
            const f = new FormData(ev.currentTarget);
            save(
              "/analysis-profiles",
              {
                sessionType: f.get("kind"),
                code: f.get("code"),
                versionNo: Number(f.get("v")),
                qcPolicy: {
                  maxFindingExamples: Number(f.get("n")),
                  allowBom: f.has("bom"),
                },
              },
              "POST",
              "Đã tạo bản nháp. Kiểm tra trước khi công bố.",
            );
          }}
        >
          <label>
            Mã cấu hình
            <input name="code" maxLength={48} required />
          </label>
          <div className="fields">
            <label>
              Loại phiên
              <select name="kind">
                <option>FOCUS</option>
                <option>SLEEP</option>
              </select>
            </label>
            <label>
              Phiên bản
              <input name="v" type="number" min="1" defaultValue="1" required />
            </label>
          </div>
          <label>
            Ví dụ lỗi mỗi loại
            <input
              name="n"
              type="number"
              min="1"
              max="20"
              defaultValue="10"
              required
            />
          </label>
          <label className="check">
            <input name="bom" type="checkbox" defaultChecked />
            Cho phép UTF-8 BOM
          </label>
          <button className="primary" disabled={busy}>
            Tạo bản nháp
          </button>
        </form>
      </details>
      {options
        .filter((x) => x.state === "DRAFT")
        .map((p) => (
          <div className="entry" key={p.id}>
            <b>
              {profileTitle(p)} · {p.sessionType}
            </b>
            <small>
              {p.qcPolicy.maxFindingExamples} ví dụ lỗi ·{" "}
              {p.qcPolicy.allowBom ? "Cho phép" : "Chặn"} BOM
            </small>
            <button
              disabled={busy}
              onClick={() => {
                if (
                  window.confirm(
                    "Công bố và khóa cấu hình " + profileTitle(p) + "?",
                  )
                )
                  save(
                    "/analysis-profiles/" + p.id + "/publish",
                    { version: p.version },
                    "POST",
                    "Đã công bố cấu hình.",
                  );
              }}
            >
              Công bố và khóa
            </button>
            <details>
              <summary>Sửa bản nháp</summary>
              <form
                key={p.version}
                onSubmit={(ev) => {
                  ev.preventDefault();
                  const f = new FormData(ev.currentTarget);
                  save(
                    "/analysis-profiles/" + p.id,
                    {
                      version: p.version,
                      qcPolicy: {
                        allowBom: f.has("bom"),
                        maxFindingExamples: Number(f.get("n")),
                      },
                    },
                    "PATCH",
                    "Đã cập nhật bản nháp.",
                  );
                }}
              >
                <label>
                  Ví dụ lỗi mỗi loại
                  <input
                    name="n"
                    type="number"
                    min="1"
                    max="20"
                    defaultValue={p.qcPolicy.maxFindingExamples}
                    required
                  />
                </label>
                <label className="check">
                  <input
                    type="checkbox"
                    name="bom"
                    defaultChecked={p.qcPolicy.allowBom}
                  />
                  Cho phép UTF-8 BOM
                </label>
                <button className="outline" disabled={busy}>
                  Lưu bản nháp
                </button>
              </form>
            </details>
          </div>
        ))}
      {err && <div className="error">{err}</div>}
      {notice && (
        <div role="status" className="hint">
          {notice}
        </div>
      )}
    </section>
  );
}
