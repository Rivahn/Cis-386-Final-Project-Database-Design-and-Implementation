"""Quality HealthCare - web interface for the existing MongoDB (Atlas) data.

Works with these collections: Patients, Staff, MedicalRecords.

Setup:   py -m pip install flask pymongo
Run:     py app.py        then open http://localhost:5000

Connection: paste your Atlas connection string where it says MONGO_URI below.
"""
import json
import os
import re
from datetime import datetime

from bson import ObjectId
from bson.errors import InvalidId
from flask import Flask, Response, abort, flash, redirect, render_template, request, url_for
from jinja2 import DictLoader
from pymongo import MongoClient

# ====================================================== CONNECTION SETTINGS
# Paste your Atlas connection string between the quotes (with your real password).
MONGO_URI = os.environ.get("MONGO_URI", "mongodb+srv://Ryan:pass12345@cluster0.k90xezh.mongodb.net/")
# Leave blank and the app finds the database that contains your "Patients" collection.
DATABASE_NAME = os.environ.get("MONGO_DB", "")
# ==========================================================================

app = Flask(__name__, static_folder=None)
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-change-me")
client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)


def pick_db():
    if DATABASE_NAME:
        return client[DATABASE_NAME]
    try:
        for name in client.list_database_names():
            if name in ("admin", "local", "config"):
                continue
            if "Patients" in client[name].list_collection_names():
                print(f"Using database: {name}")
                return client[name]
    except Exception as e:  # noqa: BLE001
        print("Could not search for the database:", e)
    print("Using database: quality_healthcare (set DATABASE_NAME if this is wrong)")
    return client["quality_healthcare"]


db = pick_db()

# ---------------------------------------------------------------- schema
BLOOD = ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]
STAFF_ROLES = ["Doctor", "Nurse", "Technician", "Pharmacist", "Administrator"]


def F(name, label, ftype="text", required=False, suggest=None, ref=None,
      sub=None, idkey=None, item=None):
    """One field. 'object'/'array' fields with sub=[...] are shown as labeled inputs."""
    return dict(name=name, label=label, type=ftype, required=required, suggest=suggest,
                ref=ref, sub=sub, idkey=idkey, item=item)


def person(d):
    return f"{d.get('fName', '')} {d.get('lName', '')}".strip() or str(d.get("_id"))


COLLECTIONS = {
    "Patients": dict(
        title="Patients", single="Patient", id="patientId", label=person,
        list=["patientId", "fName", "lName", "dob", "gender", "phone", "email", "bloodType",
              "account.username"],
        col_labels={"account.username": "Username"},
        fields=[
            F("fName", "First name", required=True),
            F("lName", "Last name", required=True),
            F("dob", "Date of birth", "date", True),
            F("gender", "Gender", suggest=["Female", "Male", "Other"]),
            F("phone", "Phone"),
            F("email", "Email", "email"),
            F("address", "Address"),
            F("bloodType", "Blood type", suggest=BLOOD),
            F("account", "Account", "object", sub=[
                F("username", "Username"),
                F("role", "Role", suggest=["Patient"]),
            ]),
            F("admissions", "Admissions", "array", idkey="admissionId", item="Admission", sub=[
                F("admissionDate", "Admission date", "dtflex"),
                F("dischargeDate", "Discharge date", "dtflex"),
                F("roomNumber", "Room number"),
                F("status", "Status", suggest=["Admitted", "Discharged"]),
            ]),
        ]),
    "Staff": dict(
        title="Staff", single="Staff member", id="staffId", label=person,
        list=["staffId", "fName", "lName", "role", "department", "phone", "hireDate",
              "account.username"],
        col_labels={"account.username": "Username"},
        fields=[
            F("fName", "First name", required=True),
            F("lName", "Last name", required=True),
            F("department", "Department"),
            F("role", "Role", suggest=STAFF_ROLES),
            F("phone", "Phone"),
            F("email", "Email", "email"),
            F("hireDate", "Hire date", "date"),
            F("address", "Address"),
            F("account", "Account", "object", sub=[
                F("username", "Username"),
                F("role", "Role", suggest=STAFF_ROLES),
            ]),
        ]),
    "MedicalRecords": dict(
        title="Medical Records", single="Medical record", id="recordId",
        label=lambda d: f"Record {d.get('recordId', d.get('_id'))}",
        list=["recordId", "patientId", "staffId", "appointment.appointmentDate",
              "appointment.status", "visit.visitDate", "visit.diagnosis", "labTests.testName"],
        col_labels={"appointment.appointmentDate": "Appointment",
                    "appointment.status": "Appt. status", "visit.visitDate": "Visit date",
                    "visit.diagnosis": "Diagnosis", "labTests.testName": "Lab tests"},
        fields=[
            F("patientId", "Patient", "ref", True, ref=("Patients", "patientId")),
            F("staffId", "Staff member", "ref", True, ref=("Staff", "staffId")),
            F("appointment", "Appointment", "object", idkey="appointmentId", sub=[
                F("appointmentDate", "Date and time", "dtflex"),
                F("status", "Status", suggest=["Scheduled", "Completed", "Cancelled", "No-Show"]),
                F("reason", "Reason"),
            ]),
            F("visit", "Visit", "object", sub=[
                F("visitDate", "Visit date", "date"),
                F("diagnosis", "Diagnosis"),
                F("treatment", "Treatment"),
                F("clinicalNotes", "Clinical notes", "textarea"),
                F("allergies", "Allergies (comma separated)", "list"),
                F("immunizations", "Immunizations (comma separated)", "list"),
            ]),
            F("labTests", "Lab tests", "array", idkey="labTestId", item="Lab test", sub=[
                F("testName", "Test name", required=True),
                F("requestDate", "Request date", "date"),
                F("resultDate", "Result date", "date"),
                F("result", "Result"),
                F("status", "Status", suggest=["Requested", "In Progress", "Completed", "Cancelled"]),
            ]),
        ]),
}

# A patient or staff member that records still point to cannot be deleted.
DEPENDENTS = {
    "Patients": [("MedicalRecords", "patientId")],
    "Staff": [("MedicalRecords", "staffId")],
}
# Shown on the detail page: records that belong to this patient / staff member.
RELATED = {
    "Patients": ("MedicalRecords", "patientId"),
    "Staff": ("MedicalRecords", "staffId"),
}

JSON_TYPES = ("object", "array", "json")


# --------------------------------------------------------------- helpers
def get_config(coll):
    for key in COLLECTIONS:
        if key.lower() == coll.lower():
            return key, COLLECTIONS[key]
    abort(404)


def to_oid(value):
    try:
        return ObjectId(value)
    except (InvalidId, TypeError):
        abort(404)


def guess_type(value):
    if isinstance(value, dict):
        return "object"
    if isinstance(value, list):
        return "array"
    if isinstance(value, bool):
        return "json"
    if isinstance(value, (int, float)):
        return "number"
    return "text" if isinstance(value, str) or value is None else "json"


def all_fields(coll):
    """Known fields plus any extra top-level fields found in the real documents."""
    cfg = COLLECTIONS[coll]
    fields = list(cfg["fields"])
    known = {f["name"] for f in fields} | {"_id", cfg["id"]}
    for d in db[coll].find().limit(50):
        for k, v in d.items():
            if k not in known:
                known.add(k)
                fields.append(F(k, k, guess_type(v)))
    return fields


def is_group(f):
    return bool(f.get("sub")) and f["type"] in ("object", "array")


def get_field(coll, name):
    cfg = COLLECTIONS[coll]
    if name == cfg["id"]:
        return F(name, "ID", "number")
    if "." in name:
        return F(name, cfg.get("col_labels", {}).get(name, name))
    for f in all_fields(coll):
        if f["name"] == name:
            return f
    return F(name, name)


def get_path(d, path):
    """d['visit']['diagnosis'] for 'visit.diagnosis'; maps over lists (labTests.testName)."""
    parts = path.split(".")
    cur = d
    for i, p in enumerate(parts):
        if isinstance(cur, list):
            rest = ".".join(parts[i:])
            return [get_path(x, rest) for x in cur if isinstance(x, dict)]
        if not isinstance(cur, dict):
            return None
        cur = cur.get(p)
    return cur


def name_map(coll):
    cfg = COLLECTIONS[coll]
    return {d.get(cfg["id"]): cfg["label"](d) for d in db[coll].find()}


def compact(v, key=""):
    if v is None:
        return ""
    if isinstance(v, dict):
        return " · ".join(f"{k}: {compact(x, k)}" for k, x in v.items())
    if isinstance(v, (list, tuple)):
        return " | ".join(s for s in (compact(x, key) for x in v) if s)
    if "pass" in key.lower():
        return "********"
    if isinstance(v, datetime):
        return v.strftime("%Y-%m-%d %H:%M")
    return str(v)


def show(value, field, names):
    if field["type"] == "ref" and value is not None:
        return names[field["ref"][0]].get(value, f"(missing: {value})")
    s = compact(value, field["name"])
    return s if len(s) <= 90 else s[:87] + "..."


def to_input(v, f):
    """Stored value -> text for an HTML input."""
    if v is None:
        return ""
    t = f["type"]
    if t in JSON_TYPES and not f.get("sub"):
        return json.dumps(v, indent=2, default=str)
    if isinstance(v, list):
        return ", ".join(str(x) for x in v)
    if isinstance(v, datetime):
        return v.strftime("%Y-%m-%d") if t == "date" else v.strftime("%Y-%m-%dT%H:%M")
    if t == "dtflex" and isinstance(v, str):
        m = re.match(r"(\d{4}-\d{2}-\d{2})[ T](\d{2}:\d{2})", v)
        return f"{m.group(1)}T{m.group(2)}" if m else v
    return str(v)


# ---- turning documents / submitted forms into what the form template shows
def sub_view(subs, d, idkey):
    d = d if isinstance(d, dict) else {}
    values = {s["name"]: to_input(d.get(s["name"]), s) for s in subs}
    if idkey:
        values[idkey] = "" if d.get(idkey) is None else str(d[idkey])
    known = {s["name"] for s in subs} | ({idkey} if idkey else set())
    extra = {k: v for k, v in d.items() if k not in known}
    return dict(vals=values, extra=json.dumps(extra, default=str) if extra else "")


def field_view(f, v):
    if is_group(f) and f["type"] == "object":
        return sub_view(f["sub"], v, f.get("idkey"))
    if is_group(f):
        return [sub_view(f["sub"], it, f.get("idkey")) for it in v
                if isinstance(it, dict)] if isinstance(v, list) else []
    return to_input(v, f)


def doc_to_view(coll, doc):
    return {f["name"]: field_view(f, doc.get(f["name"])) for f in all_fields(coll)}


def row_indices(form, name):
    found = set()
    for k in form.keys():
        m = re.match(rf"^{re.escape(name)}\.(\d+)\.", k)
        if m:
            found.add(int(m.group(1)))
    return sorted(found)


def form_sub_view(form, prefix, f):
    values = {s["name"]: form.get(f"{prefix}.{s['name']}", "") for s in f["sub"]}
    if f.get("idkey"):
        values[f["idkey"]] = form.get(f"{prefix}.{f['idkey']}", "")
    return dict(vals=values, extra=form.get(f"{prefix}._extra", ""))


def form_to_view(coll, form):
    out = {}
    for f in all_fields(coll):
        name = f["name"]
        if is_group(f) and f["type"] == "object":
            out[name] = form_sub_view(form, name, f)
        elif is_group(f):
            out[name] = [form_sub_view(form, f"{name}.{i}", f) for i in row_indices(form, name)]
        else:
            out[name] = form.get(name, "")
    return out


# ---- turning a submitted form into a document
def parse_value(f, raw, orig=None):
    """Return (value, error). A blank input gives (None, None)."""
    if not raw:
        return None, None
    t = f["type"]
    try:
        if t == "number":
            return (int(raw) if re.fullmatch(r"-?\d+", raw) else float(raw)), None
        if t == "ref":
            tcoll, tid = f["ref"]
            value = int(raw)
            if db[tcoll].find_one({tid: value}) is None:
                raise ValueError
            return value, None
        if t == "date":
            datetime.strptime(raw, "%Y-%m-%d")
            return raw, None
        if t == "dtflex":
            if re.fullmatch(r"\d{4}-\d{2}-\d{2}", raw):
                datetime.strptime(raw, "%Y-%m-%d")
                return raw, None
            m = re.fullmatch(r"(\d{4}-\d{2}-\d{2})[T ](\d{2}:\d{2})(:\d{2})?", raw)
            if not m:
                raise ValueError
            val = f"{m.group(1)} {m.group(2)}{m.group(3) or ':00'}"
            datetime.strptime(val, "%Y-%m-%d %H:%M:%S")
            return val, None
        if t == "email":
            if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", raw):
                raise ValueError
            return raw.lower(), None
        if t == "list":
            if isinstance(orig, str):
                return raw, None
            return [x.strip() for x in raw.split(",") if x.strip()], None
        return raw, None
    except (ValueError, TypeError):
        return None, f"{f['label']} is not valid."


def max_nested_id(coll, group, idkey, form):
    top = 0
    for d in db[coll].find({}, {group: 1}):
        v = d.get(group)
        for it in (v if isinstance(v, list) else [v] if isinstance(v, dict) else []):
            if isinstance(it, dict) and isinstance(it.get(idkey), (int, float)):
                top = max(top, int(it[idkey]))
    for k, val in form.items():
        if k.startswith(group + ".") and k.endswith("." + idkey) and str(val).isdigit():
            top = max(top, int(val))
    return top


def read_row(form, prefix, f, orig, errors, where):
    """Read one nested object. Returns (object, has_content)."""
    obj, filled = {}, False
    for s in f["sub"]:
        raw = (form.get(f"{prefix}.{s['name']}") or "").strip()
        value, err = parse_value(s, raw, (orig or {}).get(s["name"]))
        if err:
            errors.append(f"{where}{err}")
        if raw:
            filled = True
        obj[s["name"]] = value
    try:
        extra = json.loads(form.get(f"{prefix}._extra") or "{}")
        extra = extra if isinstance(extra, dict) else {}
    except ValueError:
        extra = {}
    idval = (form.get(f"{prefix}.{f['idkey']}") or "").strip() if f.get("idkey") else ""
    return obj, extra, idval, (filled or bool(extra))


def parse(coll, form, existing=None):
    """Read a submitted form into a document. Returns (doc, errors)."""
    existing = existing or {}
    doc, errors, counters = {}, [], {}

    def new_id(group, idkey):
        if group not in counters:
            counters[group] = max_nested_id(coll, group, idkey, form)
        counters[group] += 1
        return counters[group]

    for f in all_fields(coll):
        name, label, t = f["name"], f["label"], f["type"]

        if is_group(f):
            idkey = f.get("idkey")

            def build(obj, extra, idval, prefix_group=name):
                out = {}
                if idkey:
                    out[idkey] = int(idval) if idval.isdigit() else new_id(prefix_group, idkey)
                out.update(obj)
                out.update(extra)
                return out

            if t == "object":
                obj, extra, idval, filled = read_row(form, name, f, existing.get(name), errors, f"{label}: ")
                doc[name] = build(obj, extra, idval) if filled else {}
            else:
                rows = []
                for n, i in enumerate(row_indices(form, name), 1):
                    obj, extra, idval, filled = read_row(form, f"{name}.{i}", f, None, errors,
                                                         f"{f['item'] or label} {n}: ")
                    if not filled:
                        continue
                    for s in f["sub"]:
                        if s["required"] and obj[s["name"]] is None:
                            errors.append(f"{f['item'] or label} {len(rows) + 1}: {s['label']} is required.")
                    rows.append(build(obj, extra, idval))
                doc[name] = rows
            continue

        raw = (form.get(name) or "").strip()
        if t in JSON_TYPES:                      # extra fields shown as raw JSON
            if not raw:
                doc[name] = {} if t == "object" else [] if t == "array" else None
                continue
            try:
                value = json.loads(raw)
                if (t == "object" and not isinstance(value, dict)) or \
                        (t == "array" and not isinstance(value, list)):
                    raise ValueError
                doc[name] = value
            except ValueError:
                errors.append(f"{label} must be valid JSON.")
                doc[name] = None
            continue
        if not raw and f["required"]:
            errors.append(f"{label} is required.")
        value, err = parse_value(f, raw, existing.get(name))
        if err:
            errors.append(err)
        doc[name] = value
    return doc, errors


def validate(coll, doc, oid=None):
    errors = []
    email = doc.get("email")
    if email and coll in ("Patients", "Staff"):
        q = {"email": {"$regex": f"^{re.escape(email)}$", "$options": "i"}}
        if oid:
            q["_id"] = {"$ne": oid}
        if db[coll].find_one(q):
            errors.append("That email is already in use.")
    return errors


def next_id(coll):
    idf = COLLECTIONS[coll]["id"]
    top = list(db[coll].find({idf: {"$type": "number"}}).sort(idf, -1).limit(1))
    return (top[0][idf] + 1) if top else 1


def text_cols(coll):
    return [n for n in COLLECTIONS[coll]["list"]
            if get_field(coll, n)["type"] in ("text", "email", "date", "dtflex")]


def search_query(coll, q):
    cfg = COLLECTIONS[coll]
    pat = {"$regex": re.escape(q), "$options": "i"}
    ors = [{n: pat} for n in text_cols(coll)]
    for n in cfg["list"]:
        f = get_field(coll, n)
        if f["type"] == "ref":
            tcoll, tid = f["ref"]
            tors = [{c: pat} for c in text_cols(tcoll)]
            ids = [d[tid] for d in db[tcoll].find({"$or": tors}) if tid in d] if tors else []
            if ids:
                ors.append({n: {"$in": ids}})
    if q.isdigit():
        ors.append({cfg["id"]: int(q)})
    return {"$or": ors} if ors else {"_id": None}


def table_rows(coll, docs, skip=()):
    cfg = COLLECTIONS[coll]
    names = {c: name_map(c) for c in ("Patients", "Staff")}
    fields = [get_field(coll, n) for n in cfg["list"] if n not in skip]
    headers = [f["label"] for f in fields]
    rows = [dict(id=str(d["_id"]),
                 cells=[show(get_path(d, f["name"]), f, names) for f in fields])
            for d in docs]
    return headers, rows


# ------------------------------------------------------- page templates
TEMPLATES = {
"base.html": r"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{% block title %}Quality HealthCare{% endblock %}</title>
  <link rel="stylesheet" href="{{ url_for('stylesheet') }}">
</head>
<body>
<header>
  <h1>Quality HealthCare</h1>
  <nav>
    <a href="{{ url_for('index') }}">Dashboard</a>
    <a href="{{ url_for('list_view', coll='Patients') }}">Patients</a>
    <a href="{{ url_for('list_view', coll='Staff') }}">Staff</a>
    <a href="{{ url_for('list_view', coll='MedicalRecords') }}">Medical Records</a>
  </nav>
</header>
<main>
  {% with messages = get_flashed_messages(with_categories=true) %}
    {% for category, message in messages %}
      <div class="flash {{ category }}">{{ message }}</div>
    {% endfor %}
  {% endwith %}
  {% block content %}{% endblock %}
</main>
</body>
</html>
""",
"macros.html": r"""{% macro value(v, key='') %}
{%- if v is none -%}
{%- elif v is mapping -%}
<table class="nested">{% for k, x in v.items() %}<tr><th>{{ k }}</th><td>{{ value(x, k) }}</td></tr>{% endfor %}</table>
{%- elif v is string -%}{{ '********' if 'pass' in key|lower else v }}
{%- elif v is iterable -%}{% for x in v %}<div class="item">{{ value(x, key) }}</div>{% else %}<span class="empty">none</span>{% endfor %}
{%- else -%}{{ '********' if 'pass' in key|lower else v }}
{%- endif -%}
{% endmacro %}

{% macro table(headers, rows, coll, actions=true) %}
{% if rows %}
<table>
  <tr>{% for h in headers %}<th>{{ h }}</th>{% endfor %}{% if actions %}<th></th>{% endif %}</tr>
  {% for r in rows %}
  <tr>
    {% for c in r.cells %}<td>{% if loop.first %}<a href="{{ url_for('view', coll=coll, doc_id=r.id) }}">{{ c }}</a>{% else %}{{ c }}{% endif %}</td>{% endfor %}
    {% if actions %}
    <td class="actions">
      <a class="small" href="{{ url_for('view', coll=coll, doc_id=r.id) }}">View</a>
      <a class="small" href="{{ url_for('edit', coll=coll, doc_id=r.id) }}">Edit</a>
      <form class="inline" method="post" action="{{ url_for('delete', coll=coll, doc_id=r.id) }}"
            onsubmit="return confirm('Delete this record?');">
        <button class="danger">Delete</button>
      </form>
    </td>
    {% endif %}
  </tr>
  {% endfor %}
</table>
{% else %}
<p class="empty">Nothing to show.</p>
{% endif %}
{% endmacro %}

{% macro field_input(name, f, v, dl) %}
{%- if f.type == 'ref' -%}
  <select name="{{ name }}">
    <option value="">-- choose --</option>
    {% for val, text in f.choices %}<option value="{{ val }}" {{ 'selected' if v|string == val|string }}>{{ text }}</option>{% endfor %}
  </select>
{%- elif f.type in ('object', 'array', 'json') -%}
  <textarea name="{{ name }}" rows="6" style="font-family:monospace" placeholder="{{ '{ }' if f.type == 'object' else '[ ]' }}">{{ v }}</textarea>
  <small class="hint">JSON. Leave empty for none.</small>
{%- elif f.type == 'textarea' -%}
  <textarea name="{{ name }}" rows="3">{{ v }}</textarea>
{%- elif f.type == 'date' -%}
  <input type="date" name="{{ name }}" value="{{ v }}">
{%- elif f.type == 'dtflex' -%}
  <input type="{{ 'datetime-local' if ('T' in v or not v) else 'date' }}" name="{{ name }}" value="{{ v }}">
{%- elif f.suggest -%}
  <input name="{{ name }}" value="{{ v }}" list="{{ dl }}">
{%- else -%}
  <input name="{{ name }}" value="{{ v }}">
{%- endif -%}
{% endmacro %}

{% macro datalists(f) %}
{% for s in f.sub %}{% if s.suggest %}<datalist id="dl_{{ f.name }}_{{ s.name }}">{% for o in s.suggest %}<option value="{{ o }}">{% endfor %}</datalist>{% endif %}{% endfor %}
{% endmacro %}

{% macro row(f, i, r) %}
<div class="row">
  <div class="grid">
  {% for s in f.sub %}
    <div class="sub"><label>{{ s.label }}{% if s.required %} <span class="req">*</span>{% endif %}</label>{{ field_input(f.name ~ '.' ~ i ~ '.' ~ s.name, s, r.vals[s.name], 'dl_' ~ f.name ~ '_' ~ s.name) }}</div>
  {% endfor %}
  </div>
  {% if f.idkey %}<input type="hidden" name="{{ f.name }}.{{ i }}.{{ f.idkey }}" value="{{ r.vals[f.idkey] }}">{% endif %}
  <input type="hidden" name="{{ f.name }}.{{ i }}._extra" value="{{ r.extra }}">
  <button type="button" class="rm danger">Remove</button>
</div>
{% endmacro %}
""",
"index.html": r"""{% extends "base.html" %}
{% from "macros.html" import table %}
{% block content %}
<h2>Dashboard</h2>
<div class="tiles">
  {% for label, coll, n in counts %}
  {% if coll %}<a class="tile" href="{{ url_for('list_view', coll=coll) }}"><b>{{ n }}</b>{{ label }}</a>
  {% else %}<div class="tile"><b>{{ n }}</b>{{ label }}</div>{% endif %}
  {% endfor %}
</div>
<h3>Latest medical records</h3>
{{ table(headers, rows, 'MedicalRecords', actions=false) }}
{% endblock %}
""",
"list.html": r"""{% extends "base.html" %}
{% from "macros.html" import table %}
{% block title %}{{ cfg.title }}{% endblock %}
{% block content %}
<div class="bar">
  <h2 style="margin:0">{{ cfg.title }}</h2>
  <div style="display:flex; gap:10px; align-items:center;">
    <form method="get">
      <input name="q" value="{{ q }}" placeholder="Search...">
      <button>Search</button>
      {% if q %}<a class="btn light" href="{{ url_for('list_view', coll=coll) }}">Clear</a>{% endif %}
    </form>
    <a class="btn" href="{{ url_for('create', coll=coll) }}">+ Add {{ cfg.single|lower }}</a>
  </div>
</div>
{{ table(headers, rows, coll) }}
{% endblock %}
""",
"form.html": r"""{% extends "base.html" %}
{% from "macros.html" import field_input, datalists, row %}
{% block title %}{{ cfg.single }}{% endblock %}
{% block content %}
<h2>{{ 'Edit' if doc_id else 'Add' }} {{ cfg.single|lower }}</h2>
{% for e in errors %}<div class="flash error">{{ e }}</div>{% endfor %}
<form method="post" class="card" style="max-width:820px">
  {% for f in fields %}
  {% if f.sub and f.type == 'object' %}
    <fieldset class="group"><legend>{{ f.label }}</legend>
      {{ datalists(f) }}
      <div class="grid">
      {% for s in f.sub %}
        <div class="sub"><label>{{ s.label }}</label>{{ field_input(f.name ~ '.' ~ s.name, s, f.view.vals[s.name], 'dl_' ~ f.name ~ '_' ~ s.name) }}</div>
      {% endfor %}
      </div>
      {% if f.idkey %}<input type="hidden" name="{{ f.name }}.{{ f.idkey }}" value="{{ f.view.vals[f.idkey] }}">{% endif %}
      <input type="hidden" name="{{ f.name }}._extra" value="{{ f.view.extra }}">
    </fieldset>
  {% elif f.sub and f.type == 'array' %}
    <fieldset class="group"><legend>{{ f.label }}</legend>
      {{ datalists(f) }}
      <div id="rows_{{ f.name }}">
        {% for r in f.view %}{{ row(f, loop.index0, r) }}{% endfor %}
      </div>
      <template id="tpl_{{ f.name }}">{{ row(f, '__i__', f.blank) }}</template>
      <button type="button" class="btn light" data-add="{{ f.name }}">+ Add {{ (f.item or 'item')|lower }}</button>
    </fieldset>
  {% else %}
    <div class="field">
      <label>{{ f.label }}{% if f.required %} <span class="req">*</span>{% endif %}</label>
      {{ field_input(f.name, f, f.view, 'dl_' ~ f.name) }}
      {% if f.suggest %}<datalist id="dl_{{ f.name }}">{% for o in f.suggest %}<option value="{{ o }}">{% endfor %}</datalist>{% endif %}
    </div>
  {% endif %}
  {% endfor %}
  <button>Save</button>
  <a class="btn light" href="{{ url_for('list_view', coll=coll) }}">Cancel</a>
</form>
<script>
document.querySelectorAll('[data-add]').forEach(function (b) {
  b.addEventListener('click', function () {
    var g = b.dataset.add;
    var html = document.getElementById('tpl_' + g).innerHTML.split('__i__').join(Date.now());
    document.getElementById('rows_' + g).insertAdjacentHTML('beforeend', html);
  });
});
document.addEventListener('click', function (e) {
  if (e.target.classList.contains('rm')) { e.target.closest('.row').remove(); }
});
</script>
{% endblock %}
""",
"detail.html": r"""{% extends "base.html" %}
{% from "macros.html" import table, value %}
{% block title %}{{ name }}{% endblock %}
{% block content %}
<div class="bar">
  <h2 style="margin:0">{{ name }}</h2>
  <div>
    <a class="btn light" href="{{ url_for('edit', coll=coll, doc_id=doc._id) }}">Edit</a>
    <a class="btn light" href="{{ url_for('list_view', coll=coll) }}">Back to {{ cfg.title|lower }}</a>
  </div>
</div>
<div class="card"><dl>
  {% for label, v, key in info %}<dt>{{ label }}</dt><dd>{{ value(v, key) }}</dd>{% endfor %}
</dl></div>
{% if related %}
  <h3>{{ related.title }}</h3>
  {{ table(related.headers, related.rows, related.coll, actions=false) }}
{% endif %}
{% endblock %}
""",
}
app.jinja_loader = DictLoader(TEMPLATES)

CSS = r"""* { box-sizing: border-box; }
body { margin: 0; font-family: system-ui, Segoe UI, Arial, sans-serif; background: #f4f7fa; color: #1d2b36; }
header { background: #0b5c7a; color: #fff; padding: 14px 28px; }
header h1 { margin: 0 0 8px; font-size: 20px; }
nav a { color: #d6eef7; text-decoration: none; margin-right: 16px; font-size: 14px; }
nav a:hover { color: #fff; text-decoration: underline; }
main { max-width: 1100px; margin: 24px auto; padding: 0 20px; }
h2 { margin: 0 0 14px; }
h3 { margin: 28px 0 8px; }
.card { background: #fff; border: 1px solid #dbe3ea; border-radius: 8px; padding: 18px 20px; }
.tiles { display: grid; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap: 12px; margin-bottom: 8px; }
.tile { background: #fff; border: 1px solid #dbe3ea; border-radius: 8px; padding: 14px; text-decoration: none; color: inherit; }
a.tile:hover { border-color: #0b5c7a; }
.tile b { display: block; font-size: 26px; color: #0b5c7a; }
table { width: 100%; border-collapse: collapse; background: #fff; border: 1px solid #dbe3ea; border-radius: 8px; overflow: hidden; }
th, td { text-align: left; padding: 9px 12px; border-bottom: 1px solid #e8eef3; font-size: 14px; vertical-align: top; }
th { background: #eaf2f7; }
tr:last-child td { border-bottom: none; }
td.actions { white-space: nowrap; }
table.nested { border: 1px solid #e3eaf0; }
table.nested th { width: 150px; font-weight: 600; background: #f3f8fb; }
.item { margin-bottom: 6px; }
.empty { color: #66798a; font-style: italic; }
.bar { display: flex; justify-content: space-between; align-items: center; gap: 12px; margin-bottom: 14px; flex-wrap: wrap; }
.bar form { display: flex; gap: 6px; }
input, select, textarea { font: inherit; padding: 7px 9px; border: 1px solid #b9c7d3; border-radius: 6px; width: 100%; background: #fff; }
.bar input { width: 220px; }
.btn, button { font: inherit; background: #0b5c7a; color: #fff; border: none; border-radius: 6px; padding: 7px 14px; cursor: pointer; text-decoration: none; display: inline-block; }
.btn:hover, button:hover { background: #084a63; }
.btn.light { background: #e1ebf1; color: #0b5c7a; }
button.danger { background: #b3261e; padding: 4px 10px; font-size: 13px; }
a.small { font-size: 13px; margin-right: 8px; color: #0b5c7a; }
form.inline { display: inline; }
.field { margin-bottom: 14px; }
.field label, .sub label { display: block; font-weight: 600; font-size: 14px; margin-bottom: 4px; }
fieldset.group { border: 1px solid #cfdbe5; border-radius: 8px; margin: 0 0 16px; padding: 12px 14px 14px; }
fieldset.group legend { font-weight: 700; color: #0b5c7a; padding: 0 6px; }
.grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(220px, 1fr)); gap: 10px 14px; }
.row { background: #f6fafc; border: 1px solid #dbe6ee; border-radius: 6px; padding: 10px; margin-bottom: 10px; }
.row .rm { margin-top: 8px; }
.hint { color: #66798a; }
.req { color: #b3261e; }
.flash { padding: 10px 14px; border-radius: 6px; margin-bottom: 14px; font-size: 14px; }
.flash.ok { background: #e3f5e8; border: 1px solid #9fd5ae; }
.flash.error { background: #fde8e6; border: 1px solid #f0aaa4; }
dl { display: grid; grid-template-columns: 170px 1fr; gap: 10px 12px; margin: 0; }
dt { font-weight: 600; }
dd { margin: 0; }
"""


@app.route("/style.css")
def stylesheet():
    return Response(CSS, mimetype="text/css")


# ---------------------------------------------------------------- routes
@app.route("/")
def index():
    def total(coll, field):
        n = 0
        for d in db[coll].find({}, {field: 1}):
            v = d.get(field)
            n += len(v) if isinstance(v, list) else 0
        return n

    counts = [("Patients", "Patients", db.Patients.count_documents({})),
              ("Staff", "Staff", db.Staff.count_documents({})),
              ("Medical records", "MedicalRecords", db.MedicalRecords.count_documents({})),
              ("Admissions (inside patients)", None, total("Patients", "admissions")),
              ("Lab tests (inside records)", None, total("MedicalRecords", "labTests"))]
    docs = list(db.MedicalRecords.find().sort("recordId", -1).limit(8))
    headers, rows = table_rows("MedicalRecords", docs)
    return render_template("index.html", counts=counts, headers=headers, rows=rows)


@app.route("/<coll>")
def list_view(coll):
    coll, cfg = get_config(coll)
    q = request.args.get("q", "").strip()
    docs = list(db[coll].find(search_query(coll, q) if q else {}))
    idf = cfg["id"]
    docs.sort(key=lambda d: (not isinstance(d.get(idf), (int, float)),
                             d.get(idf) if isinstance(d.get(idf), (int, float)) else 0))
    headers, rows = table_rows(coll, docs)
    return render_template("list.html", coll=coll, cfg=cfg, headers=headers, rows=rows, q=q)


def render_form(coll, view, errors, doc_id=None):
    cfg = COLLECTIONS[coll]
    fields = []
    for f in all_fields(coll):
        f = dict(f)
        blank = field_view(f, None)
        f["view"] = view.get(f["name"], blank)
        if is_group(f) and f["type"] == "array":
            f["blank"] = sub_view(f["sub"], {}, f.get("idkey"))
        if f["type"] == "ref":
            f["choices"] = [(str(i), n) for i, n in name_map(f["ref"][0]).items()]
        fields.append(f)
    return render_template("form.html", coll=coll, cfg=cfg, fields=fields,
                           errors=errors, doc_id=doc_id)


@app.route("/<coll>/new", methods=["GET", "POST"])
def create(coll):
    coll, cfg = get_config(coll)
    if request.method == "POST":
        doc, errors = parse(coll, request.form)
        errors += validate(coll, doc)
        if not errors:
            doc[cfg["id"]] = next_id(coll)
            db[coll].insert_one(doc)
            flash(f"{cfg['single']} added.", "ok")
            return redirect(url_for("list_view", coll=coll))
        return render_form(coll, form_to_view(coll, request.form), errors)
    return render_form(coll, {}, [])


@app.route("/<coll>/<doc_id>/edit", methods=["GET", "POST"])
def edit(coll, doc_id):
    coll, cfg = get_config(coll)
    oid = to_oid(doc_id)
    existing = db[coll].find_one({"_id": oid}) or abort(404)
    if request.method == "POST":
        doc, errors = parse(coll, request.form, existing)
        errors += validate(coll, doc, oid)
        if not errors:
            db[coll].update_one({"_id": oid}, {"$set": doc})
            flash(f"{cfg['single']} updated.", "ok")
            return redirect(url_for("list_view", coll=coll))
        return render_form(coll, form_to_view(coll, request.form), errors, doc_id)
    return render_form(coll, doc_to_view(coll, existing), [], doc_id)


@app.route("/<coll>/<doc_id>/delete", methods=["POST"])
def delete(coll, doc_id):
    coll, cfg = get_config(coll)
    oid = to_oid(doc_id)
    doc = db[coll].find_one({"_id": oid}) or abort(404)
    for child, field in DEPENDENTS.get(coll, []):
        key = doc.get(cfg["id"])
        n = db[child].count_documents({field: key}) if key is not None else 0
        if n:
            flash(f"Cannot delete: {n} record(s) in {COLLECTIONS[child]['title']} "
                  f"still refer to it.", "error")
            return redirect(url_for("list_view", coll=coll))
    db[coll].delete_one({"_id": oid})
    flash(f"{cfg['single']} deleted.", "ok")
    return redirect(url_for("list_view", coll=coll))


@app.route("/<coll>/<doc_id>")
def view(coll, doc_id):
    coll, cfg = get_config(coll)
    oid = to_oid(doc_id)
    doc = db[coll].find_one({"_id": oid}) or abort(404)
    names = {c: name_map(c) for c in ("Patients", "Staff")}
    info = [("ID", doc.get(cfg["id"]), "")]
    for f in all_fields(coll):
        v = doc.get(f["name"])
        if f["type"] == "ref" and v is not None:
            v = names[f["ref"][0]].get(v, f"(missing: {v})")
        info.append((f["label"], v, f["name"]))
    related = None
    if coll in RELATED:
        rcoll, rfield = RELATED[coll]
        key = doc.get(cfg["id"])
        rdocs = list(db[rcoll].find({rfield: key})) if key is not None else []
        headers, rows = table_rows(rcoll, rdocs, skip=(rfield,))
        related = dict(title=COLLECTIONS[rcoll]["title"], coll=rcoll, headers=headers, rows=rows)
    return render_template("detail.html", coll=coll, cfg=cfg, doc=doc, name=cfg["label"](doc),
                           info=info, related=related)


if __name__ == "__main__":
    app.run(debug=True)
