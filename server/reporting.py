"""Versioned review, selection and per-session reporting."""

from collections import Counter
from datetime import date, timedelta
from typing import Annotated, Literal
from uuid import UUID

from fastapi import Query

from . import models as m


class Review(m.Decision):
    decision: Literal["ACCEPTED", "REJECTED"]


class Choice(m.Decision):
    runId: UUID


REVIEW_SQL = """SELECT v.*,u.username reviewer FROM reviews v JOIN users u ON u.id=v.reviewer_id """
CHOICE_SQL = """SELECT x.*,p.review_id,p.ended_at,u.username selected_by_name FROM result_selections x
    JOIN selection_periods p ON p.selection_id=x.id JOIN users u ON u.id=x.selected_by """


def state(c, s):
    return c.one("SELECT * FROM current_choices WHERE session_id=%s", s["id"])


def latest_review(c, rid):
    return c.one(REVIEW_SQL + "WHERE run_id=%s ORDER BY v.created_at DESC LIMIT 1", rid)


def authorized(c, sid):
    from .app import conflict, found, get_session

    c.admin()
    get_session(c, sid)
    s = found(c.one("SELECT * FROM sessions WHERE id=%s FOR UPDATE", sid))
    conflict(not s["archived_at"] and not s["quarantined_at"])
    return s


def items_for(
    c,
    study,
    person,
    start,
    end,
    kind,
    condition,
    metric,
    method=None,
    ids=None,
    official=True,
):
    from .app import found, require, shape

    if start is not None and end is not None:
        require(0 <= (end - start).days < 366)
    else:
        require(ids and start is None and end is None)
    scope = found(c.enrollments(study=study, person=person))
    where = [
        "s.study_participant_id=ANY(%s)",
        "s.archived_at IS NULL",
        "s.quarantined_at IS NULL",
    ]
    values = [[e["id"] for e in scope]]
    for expr, value in [
        ("v.experiment_date>=", start),
        ("v.experiment_date<=", end),
        ("s.session_type=", kind),
        ("v.metadata_json->'audio'->>'condition'=", condition),
    ]:
        if value is not None:
            where.append(expr + "%s")
            values.append(value)
    if official:
        where.append("choice.run_id IS NOT NULL")
    if ids:
        where.append("choice.run_id=ANY(%s)")
        values.append(ids)
    if method:
        where.append("m.method_version=%s")
        values.append(method)
    rows = c.all(
        """SELECT s.id session_id,s.session_code,s.session_type,s.version,s.study_participant_id enrollment_id,
        e.participant_id,p.participant_code,v.experiment_date,v.started_at,v.ended_at,v.revision_no,v.timezone,
        v.metadata_json->'audio'->>'condition' AS condition,d.id dataset_id,d.version_no dataset_version,
        choice.run_id,choice.created_at selected_at,r.profile_id,pr.code profile_code,pr.version_no profile_version,
        r.result_summary->'provenance'->>'codeDigest' AS method_digest,
        m.metric_code,m.value_numeric,m.unit,m.reason_code,m.method_version,m.status metric_status,m.n_used,m.n_excluded,
        qr_selected.verdict AS selected_qc,latest.qc,latest.processing,latest.candidate_id,latest.review_status
        FROM sessions s JOIN session_revisions v ON v.id=s.current_revision_id
        JOIN study_participants e ON e.id=s.study_participant_id JOIN participants p ON p.id=e.participant_id
        LEFT JOIN datasets d ON d.id=s.selected_dataset_id AND d.state='AVAILABLE'
        LEFT JOIN current_choices choice ON choice.session_id=s.id
        LEFT JOIN processing_runs r ON r.id=choice.run_id
        LEFT JOIN analysis_profiles pr ON pr.id=r.profile_id
        LEFT JOIN qc_reports qr_selected ON qr_selected.run_id=r.depends_on_run_id
        LEFT JOIN metric_results m ON m.run_id=choice.run_id AND m.metric_code=%s
        LEFT JOIN LATERAL (
          SELECT qr.verdict qc,coalesce(a.status,q.status) processing,
            CASE WHEN a.status='SUCCEEDED' THEN a.id END candidate_id,
            coalesce((SELECT decision FROM reviews WHERE run_id=a.id ORDER BY created_at DESC LIMIT 1),'UNREVIEWED') review_status
          FROM processing_runs q LEFT JOIN qc_reports qr ON qr.run_id=q.id
          LEFT JOIN processing_runs a ON a.depends_on_run_id=q.id
          WHERE q.kind='QC' AND q.dataset_id=d.id AND q.session_revision_id=v.id
          ORDER BY q.created_at DESC LIMIT 1) latest ON true
        WHERE """
        + " AND ".join(where)
        + " ORDER BY v.experiment_date,v.started_at,s.id",
        metric,
        *values,
    )
    if ids:
        require(
            len(rows) == len(set(ids)) == len(ids),
            409,
            "INCOMPATIBLE_METRICS",
            "Có phiên chưa được chọn hoặc không cùng phạm vi.",
        )
    items = []
    counts = Counter(
        (r["participant_id"], r["experiment_date"], r["session_type"]) for r in rows
    )
    previous = {}
    for r in rows:
        selected = bool(r["run_id"])
        if selected:
            require(
                r["metric_code"] and not metric.endswith("_counts"),
                409,
                "INCOMPATIBLE_METRICS",
                "Cần chỉ số số học chung cho các phiên.",
            )
        info = {
            "code": metric,
            "unit": r.pop("unit"),
            "status": r.pop("metric_status"),
            "value": r.pop("value_numeric"),
            "reasonCode": r.pop("reason_code"),
            "nUsed": r.pop("n_used"),
            "nExcluded": r.pop("n_excluded"),
        }
        used, excluded = info["nUsed"], info["nExcluded"]
        item = shape(r)
        item.update(
            metric=info if selected else None,
            sessionCount=counts[
                r["participant_id"], r["experiment_date"], r["session_type"]
            ],
            coverage=used / (used + excluded)
            if used is not None and used + excluded
            else None,
            overlap=False,
        )
        items.append(item)
    for x in sorted(
        [x for x in items if x["startedAt"] and x["endedAt"]],
        key=lambda x: x["startedAt"],
    ):
        key = x["participantId"], x["sessionType"]
        last = previous.get(key)
        if last and last["endedAt"] > x["startedAt"]:
            x["overlap"] = last["overlap"] = True
        if not last or last["endedAt"] < x["endedAt"]:
            previous[key] = x
    return items, scope


def series(items, start, end):
    from .app import require

    methods = {
        (
            i["sessionType"],
            i["methodVersion"],
            i["profileId"],
            i["methodDigest"],
            i["metric"]["unit"],
        )
        for i in items
    }
    require(
        len(methods) <= 1,
        409,
        "INCOMPATIBLE_METRICS",
        "Hãy chọn cùng loại phiên, đơn vị và phiên bản phương pháp.",
    )
    available = {i["experimentDate"] for i in items if i["metric"]["value"] is not None}
    missing = []
    if start and end:
        missing = [
            start + timedelta(days=n)
            for n in range((end - start).days + 1)
            if start + timedelta(days=n) not in available
        ]
    return {"items": items, "missingDays": missing}


def install(api):
    from .app import C, conflict, found, get_session, shape

    @api.get("/runs/{id}/reviews")
    def reviews(c: C, id: UUID):
        row = found(
            c.one(
                "SELECT session_id FROM processing_runs WHERE id=%s AND kind='ANALYSIS'",
                id,
            )
        )
        _, s = get_session(c, row["session_id"])
        items = c.all(REVIEW_SQL + "WHERE v.run_id=%s ORDER BY v.created_at DESC", id)
        choices = c.all(CHOICE_SQL + "WHERE x.run_id=%s ORDER BY x.created_at DESC", id)
        return {
            "items": [shape(r) for r in items],
            "selections": [shape(x) for x in choices],
            "total": len(items),
            "version": s["version"],
            "selected": bool(choices and not choices[0]["ended_at"]),
        }

    @api.post("/runs/{id}/reviews", status_code=201)
    def decide(c: C, id: UUID, data: dict):
        c.admin()
        r = found(
            c.one("SELECT * FROM processing_runs WHERE id=%s AND kind='ANALYSIS'", id)
        )
        s = authorized(c, r["session_id"])
        data = Review.model_validate(data)
        rid = c.replay(data)
        if not rid:
            conflict(r["status"] == "SUCCEEDED" and s["version"] == data.version)
            if data.decision == "ACCEPTED":
                conflict(
                    s["selected_dataset_id"] == r["dataset_id"]
                    and s["current_revision_id"] == r["session_revision_id"]
                )
            c.run(
                """UPDATE selection_periods p SET ended_at=clock_timestamp() FROM result_selections x
                WHERE p.selection_id=x.id AND x.run_id=%s AND p.ended_at IS NULL""",
                id,
            )
            rid = c.one(
                """INSERT INTO reviews(run_id,reviewer_id,decision,reason,session_version)
              VALUES(%s,%s,%s,%s,%s) RETURNING id""",
                id,
                c.uid,
                data.decision,
                data.reason,
                data.version + 1,
            )["id"]
            c.run("UPDATE sessions SET version=version+1 WHERE id=%s", s["id"])
            c.audit(
                "REVIEW",
                "run",
                id,
                reviewId=str(rid),
                decision=data.decision,
                reason=data.reason,
            )
            c.complete(rid)
        return shape(c.one(REVIEW_SQL + "WHERE v.id=%s", rid))

    @api.post("/sessions/{id}/result-selections", status_code=201)
    def choose(c: C, id: UUID, data: Choice):
        s = authorized(c, id)
        rid = c.replay(data)
        if not rid:
            r = found(
                c.one(
                    "SELECT * FROM processing_runs WHERE id=%s AND session_id=%s AND kind='ANALYSIS'",
                    data.runId,
                    id,
                )
            )
            review = latest_review(c, data.runId)
            conflict(
                data.version == s["version"]
                and r["status"] == "SUCCEEDED"
                and r["dataset_id"] == s["selected_dataset_id"]
                and r["session_revision_id"] == s["current_revision_id"]
                and review
                and review["decision"] == "ACCEPTED"
            )
            c.run(
                "UPDATE selection_periods SET ended_at=clock_timestamp() WHERE session_id=%s AND ended_at IS NULL",
                id,
            )
            rid = c.one(
                """INSERT INTO result_selections(session_id,run_id,selected_by,reason,session_version)
               VALUES(%s,%s,%s,%s,%s) RETURNING id""",
                id,
                data.runId,
                c.uid,
                data.reason,
                data.version + 1,
            )["id"]
            c.run(
                "INSERT INTO selection_periods(selection_id,session_id,review_id) VALUES(%s,%s,%s)",
                rid,
                id,
                review["id"],
            )
            c.run("UPDATE sessions SET version=version+1 WHERE id=%s", id)
            c.audit(
                "SELECT_RESULT",
                "session",
                id,
                runId=str(data.runId),
                reason=data.reason,
            )
            c.complete(rid)
        return shape(c.one(CHOICE_SQL + "WHERE x.id=%s", rid))

    @api.get("/analytics/daily")
    @api.get("/analytics/compare")
    def compare(
        c: C,
        studyId: UUID,
        participantId: UUID,
        sessionType: m.Kind,
        start: Annotated[date | None, Query(alias="from")] = None,
        to: date | None = None,
        metricCode: m.Code = "ch1_rms",
        condition: Literal["SOUND", "NO_SOUND", "UNKNOWN"] | None = None,
        methodVersion: str | None = None,
        runIds: Annotated[
            list[UUID] | None, Query(min_length=1, max_length=100)
        ] = None,
    ):
        items, _ = items_for(
            c,
            studyId,
            participantId,
            start,
            to,
            sessionType,
            condition,
            metricCode,
            methodVersion,
            runIds,
        )
        return series(items, start, to)

    @api.get("/analytics/dashboard")
    def dashboard(
        c: C,
        studyId: UUID,
        start: Annotated[date, Query(alias="from")],
        to: date,
        participantId: UUID | None = None,
        sessionType: m.Kind | None = None,
        metricCode: m.Code = "ch1_rms",
        condition: Literal["SOUND", "NO_SOUND", "UNKNOWN"] | None = None,
    ):
        items, scope = items_for(
            c,
            studyId,
            participantId,
            start,
            to,
            sessionType,
            condition,
            metricCode,
            official=False,
        )
        if items and c.role == "PARTICIPANT":
            # Keep application values separate from calculated signal metrics.
            refs = c.all(
                """SELECT session_id, reference_date, reported_value, reported_unit, metric_code
                FROM reference_observations
                WHERE session_id=ANY(%s) AND source='APP_SCREENSHOT'
                AND metric_code IN ('APP_FOCUS','APP_SLEEP') AND reported_value IS NOT NULL
                ORDER BY id""",
                [x["sessionId"] for x in items],
            )
            by_session = {}
            for ref in refs:
                sid = ref.pop("session_id")
                by_session.setdefault(sid, []).append(shape(ref))
            for row in items:
                row["appReadings"] = by_session.get(row["sessionId"], [])
        plan = c.all(
            """SELECT study_participant_id AS enrollment_id,experiment_date,session_type,expected_count
              FROM expected_sessions WHERE study_participant_id=ANY(%s) AND experiment_date BETWEEN %s AND %s
              AND (%s::text IS NULL OR session_type=%s) ORDER BY experiment_date""",
            [e["id"] for e in scope],
            start,
            to,
            sessionType,
            sessionType,
        )
        submitted = Counter(
            (x["enrollmentId"], x["experimentDate"], x["sessionType"])
            for x in items
            if x["datasetId"]
        )
        planned = []
        for row in plan:
            row["submitted"] = submitted[
                row["enrollment_id"], row["experiment_date"], row["session_type"]
            ]
            planned.append(shape(row))
        return {
            "items": items,
            "schedule": planned if not condition else [],
            "people": len(scope),
        }
