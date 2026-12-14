"""Only the registered descriptive method is available for publication."""

from typing import Literal
from uuid import UUID

from psycopg.types.json import Jsonb
from pydantic import Field

from . import models as m
from .worker import CODE


class Policy(m.Input):
    maxFindingExamples: int = Field(ge=1, le=20)
    allowBom: bool = True


class New(m.Input):
    code: m.Code
    versionNo: int = Field(ge=1, le=2147483647)
    sessionType: m.Kind
    qcPolicy: Policy
    pipelineName: Literal["descriptive"] = "descriptive"
    pipelineVersion: Literal["1"] = "1"
    config: dict | None = None
    schemaInfo: dict | None = Field(None, alias="schema")
    codeDigest: str | None = None
    labelMapping: None = None


class Edit(m.Version):
    qcPolicy: Policy


class Default(m.Input):
    sessionType: m.Kind
    defaultProfileId: UUID
    autoAnalyze: bool


class Defaults(m.Version):
    items: list[Default] = Field(min_length=2, max_length=2)


def install(api):
    from .app import C, conflict, found, require, shape

    def show(r):
        item = shape(r)
        for field in ("schema", "config", "labelMapping", "qcPolicy"):
            item[field] = item.pop(field + "Json")
        return item

    @api.get("/analysis-profiles")
    def profiles(c: C, sessionType: m.Kind | None = None):
        rows = c.all(
            """SELECT * FROM analysis_profiles WHERE (state='PUBLISHED' OR %s)
            AND (%s::text IS NULL OR session_type=%s) ORDER BY session_type,code,version_no DESC""",
            c.role == "ADMIN",
            sessionType,
            sessionType,
        )
        return {"items": [show(r) for r in rows], "total": len(rows)}

    @api.post("/analysis-profiles", status_code=201)
    def create(c: C, data: New):
        c.admin()
        rid = c.replay(data)
        if not rid:
            source = found(
                c.one(
                    "SELECT * FROM analysis_profiles WHERE code=%s AND version_no=1",
                    "baseline-" + data.sessionType,
                )
            )
            require(
                (not data.code.startswith("baseline-") or data.code == source["code"])
                and (
                    data.schemaInfo is None or data.schemaInfo == source["schema_json"]
                )
                and (data.config is None or data.config == source["config_json"])
                and data.codeDigest in (None, CODE, source["code_digest"]),
                422,
                "METHOD_NOT_AVAILABLE",
                "Chỉ hỗ trợ cấu hình thống kê mô tả đã đăng ký.",
            )
            rid = c.one(
                """INSERT INTO analysis_profiles(code,version_no,session_type,schema_json,qc_policy_json,
                pipeline_name,pipeline_version,config_json,code_digest)
                VALUES(%s,%s,%s,%s,%s,'descriptive','1',%s,%s) RETURNING id""",
                data.code,
                data.versionNo,
                data.sessionType,
                Jsonb(source["schema_json"]),
                Jsonb(data.qcPolicy.model_dump()),
                Jsonb(source["config_json"]),
                CODE,
            )["id"]
            c.complete(rid)
            c.audit("CREATE_PROFILE", "profile", rid)
        return show(c.one("SELECT * FROM analysis_profiles WHERE id=%s", rid))

    def update(c, id, data, publish):
        c.admin()
        if not c.replay(data):
            old = found(
                c.one("SELECT * FROM analysis_profiles WHERE id=%s FOR UPDATE", id)
            )
            conflict(old["version"] == data.version and old["state"] == "DRAFT")
            if publish:
                require(old["code_digest"] == CODE)
                c.run(
                    "UPDATE analysis_profiles SET state='PUBLISHED',version=version+1 WHERE id=%s",
                    id,
                )
            else:
                c.run(
                    "UPDATE analysis_profiles SET qc_policy_json=%s,version=version+1 WHERE id=%s",
                    Jsonb(data.qcPolicy.model_dump()),
                    id,
                )
            c.audit("PUBLISH_PROFILE" if publish else "EDIT_PROFILE", "profile", id)
            c.complete(id)
        return show(c.one("SELECT * FROM analysis_profiles WHERE id=%s", id))

    @api.patch("/analysis-profiles/{id}")
    def edit(c: C, id: UUID, data: Edit):
        return update(c, id, data, False)

    @api.post("/analysis-profiles/{id}/publish")
    def publish(c: C, id: UUID, data: m.Version):
        return update(c, id, data, True)

    @api.get("/studies/{id}/analysis-policies")
    def defaults(c: C, id: UUID):
        c.admin()
        version = found(c.one("SELECT policy_version FROM studies WHERE id=%s", id))
        rows = c.all(
            """SELECT session_type,default_profile_id,auto_analyze FROM study_analysis_policies
               WHERE study_id=%s ORDER BY session_type""",
            id,
        )
        return {"version": version["policy_version"], "items": [shape(r) for r in rows]}

    @api.put("/studies/{id}/analysis-policies")
    def change(c: C, id: UUID, data: Defaults):
        c.admin()
        if not c.replay(data):
            require(len({x.sessionType for x in data.items}) == 2)
            conflict(
                c.run(
                    "UPDATE studies SET policy_version=policy_version+1 WHERE id=%s AND policy_version=%s",
                    id,
                    data.version,
                ).rowcount
            )
            for x in data.items:
                require(
                    c.one(
                        "SELECT id FROM analysis_profiles WHERE id=%s AND session_type=%s AND state='PUBLISHED'",
                        x.defaultProfileId,
                        x.sessionType,
                    )
                )
                c.run(
                    "UPDATE study_analysis_policies SET default_profile_id=%s,auto_analyze=%s WHERE study_id=%s AND session_type=%s",
                    x.defaultProfileId,
                    x.autoAnalyze,
                    id,
                    x.sessionType,
                )
            c.audit(
                "UPDATE_POLICIES",
                "study",
                id,
                items=data.model_dump(mode="json")["items"],
            )
            c.complete(id)
        return defaults(c, id)
