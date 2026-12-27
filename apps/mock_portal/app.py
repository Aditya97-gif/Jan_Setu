"""
Jan Setu · Mock Legacy Government Portal
─────────────────────────────────────────
A deliberately painful, realistic government-style portal for testing ServiceBot.

Services:
  1. State Scholarship Portal  — /scholarship
  2. Driving Licence Renewal   — /licence
  3. Farm Subsidy Claim        — /subsidy

Chaos mode (?chaos=1): enables CAPTCHAs, session timeouts, modal popups, etc.
"""
from __future__ import annotations

import os
import random
import string
import time
from datetime import datetime, timedelta
from functools import wraps

from flask import (
    Flask, render_template, request, session, redirect,
    url_for, jsonify, send_from_directory, make_response
)

app = Flask(__name__, template_folder="templates")
app.secret_key = os.environ.get("PORTAL_SECRET", "mock-portal-secret-do-not-use")
app.permanent_session_lifetime = timedelta(minutes=5)  # short session for chaos mode

# ── Helpers ───────────────────────────────────────────────────────────────────

def chaos_enabled() -> bool:
    return request.args.get("chaos", "0") == "1" or session.get("chaos", False)


def maybe_expire_session():
    """Randomly expire the session in chaos mode."""
    if chaos_enabled() and random.random() < 0.15:
        session.clear()
        return True
    return False


def gen_ref_no(prefix: str = "JS") -> str:
    suffix = "".join(random.choices(string.digits, k=8))
    return f"{prefix}-{datetime.now().year}-{suffix}"


# ── Health ────────────────────────────────────────────────────────────────────

@app.route("/health")
def health():
    return jsonify({"status": "healthy", "service": "mock_portal"})


# ── Home ──────────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    if chaos_enabled():
        session["chaos"] = True
    return render_template("index.html", chaos=chaos_enabled())


# ── Dev OTP inbox ─────────────────────────────────────────────────────────────

@app.route("/dev/otp-inbox")
def otp_inbox():
    otp = session.get("pending_otp", "123456")
    return render_template("otp_inbox.html", otp=otp)


# ── 1. Scholarship Portal ─────────────────────────────────────────────────────

@app.route("/scholarship", methods=["GET", "POST"])
def scholarship_step1():
    if maybe_expire_session():
        return redirect(url_for("scholarship_login"))
    error = None
    if request.method == "POST":
        # Validate required fields
        name = request.form.get("name", "").strip()
        dob = request.form.get("dob", "").strip()
        if not name or not dob:
            error = "All fields are mandatory. Please fill in the highlighted fields."
        else:
            session["scholarship"] = {"name": name, "dob": dob, "step": 2}
            return redirect(url_for("scholarship_step2") + ("?chaos=1" if chaos_enabled() else ""))
    return render_template("scholarship/step1.html", chaos=chaos_enabled(), error=error)


@app.route("/scholarship/step2", methods=["GET", "POST"])
def scholarship_step2():
    if "scholarship" not in session:
        return redirect(url_for("scholarship_step1"))
    if maybe_expire_session():
        return redirect(url_for("scholarship_login"))
    error = None
    states = ["Andhra Pradesh", "Assam", "Bihar", "Gujarat", "Haryana",
              "Karnataka", "Kerala", "Madhya Pradesh", "Maharashtra",
              "Odisha", "Punjab", "Rajasthan", "Tamil Nadu", "Telangana",
              "Uttar Pradesh", "West Bengal"]
    if request.method == "POST":
        state = request.form.get("state", "")
        category = request.form.get("category", "")
        income = request.form.get("annual_income", "")
        if not all([state, category, income]):
            error = "Please select all required fields (marked with *)."
        else:
            session["scholarship"].update({"state": state, "category": category, "income": income, "step": 3})
            return redirect(url_for("scholarship_step3") + ("?chaos=1" if chaos_enabled() else ""))
    return render_template("scholarship/step2.html", states=states, chaos=chaos_enabled(), error=error)


@app.route("/scholarship/step3", methods=["GET", "POST"])
def scholarship_step3():
    if "scholarship" not in session or session["scholarship"].get("step", 0) < 3:
        return redirect(url_for("scholarship_step1"))
    if maybe_expire_session():
        return redirect(url_for("scholarship_login"))

    # Generate CAPTCHA challenge (shown in chaos mode)
    captcha_text = "".join(random.choices(string.ascii_uppercase + string.digits, k=6))
    session["captcha"] = captcha_text

    error = None
    if request.method == "POST":
        # CAPTCHA check (chaos mode only)
        if chaos_enabled():
            user_captcha = request.form.get("captcha", "").strip().upper()
            if user_captcha != session.get("captcha", ""):
                error = "CAPTCHA verification failed. Please try again."
                return render_template("scholarship/step3.html",
                                       data=session["scholarship"], captcha=captcha_text,
                                       chaos=True, error=error)

        # OTP step
        otp = "".join(random.choices(string.digits, k=6))
        session["pending_otp"] = otp
        session["scholarship"]["step"] = 4
        return redirect(url_for("scholarship_otp") + ("?chaos=1" if chaos_enabled() else ""))

    return render_template("scholarship/step3.html",
                           data=session["scholarship"], captcha=captcha_text,
                           chaos=chaos_enabled(), error=error)


@app.route("/scholarship/otp", methods=["GET", "POST"])
def scholarship_otp():
    if maybe_expire_session():
        return redirect(url_for("scholarship_login"))
    error = None
    if request.method == "POST":
        entered = request.form.get("otp", "").strip()
        expected = session.get("pending_otp", "123456")
        if entered != expected:
            error = "Invalid OTP. Please check your registered mobile number."
        else:
            return redirect(url_for("scholarship_review") + ("?chaos=1" if chaos_enabled() else ""))
    return render_template("scholarship/otp.html", chaos=chaos_enabled(), error=error)


@app.route("/scholarship/review", methods=["GET", "POST"])
def scholarship_review():
    if "scholarship" not in session:
        return redirect(url_for("scholarship_step1"))
    if request.method == "POST":
        confirmed = request.form.get("confirmed", "")
        if confirmed != "yes":
            return render_template("scholarship/review.html",
                                   data=session["scholarship"], error="Please check the declaration box.")
        ref_no = gen_ref_no("SCH")
        session.pop("scholarship", None)
        return redirect(url_for("scholarship_receipt", ref=ref_no))
    return render_template("scholarship/review.html", data=session["scholarship"], error=None)


@app.route("/scholarship/receipt/<ref>")
def scholarship_receipt(ref: str):
    return render_template("scholarship/receipt.html", ref_no=ref,
                           date=datetime.now().strftime("%d %B %Y"),
                           scheme="State Scholarship Scheme 2026-27")


@app.route("/scholarship/login", methods=["GET", "POST"])
def scholarship_login():
    if request.method == "POST":
        return redirect(url_for("scholarship_step1") + ("?chaos=1" if chaos_enabled() else ""))
    return render_template("login.html", service="Scholarship Portal")


# ── 2. Driving Licence Renewal ────────────────────────────────────────────────

@app.route("/licence", methods=["GET", "POST"])
def licence_step1():
    error = None
    if request.method == "POST":
        dl_no = request.form.get("dl_number", "").strip()
        dob = request.form.get("dob", "").strip()
        if not dl_no or not dob:
            error = "Please enter your DL number and date of birth."
        else:
            session["licence"] = {"dl_number": dl_no, "dob": dob, "step": 2}
            # Simulate iframe-wrapped next step
            return redirect(url_for("licence_step2"))
    return render_template("licence/step1.html", chaos=chaos_enabled(), error=error)


@app.route("/licence/step2", methods=["GET", "POST"])
def licence_step2():
    if "licence" not in session:
        return redirect(url_for("licence_step1"))
    error = None
    slots = ["09:00 AM", "10:00 AM", "11:00 AM", "02:00 PM", "03:00 PM", "04:00 PM"]
    if request.method == "POST":
        slot = request.form.get("slot", "")
        if not slot:
            error = "Please select an appointment slot."
        else:
            session["licence"]["slot"] = slot
            session["licence"]["fee"] = "₹400"
            return redirect(url_for("licence_payment"))
    return render_template("licence/step2.html", slots=slots, data=session["licence"], error=error)


@app.route("/licence/payment", methods=["GET", "POST"])
def licence_payment():
    if "licence" not in session:
        return redirect(url_for("licence_step1"))
    if request.method == "POST":
        # Simulate payment gateway
        time.sleep(0.5)  # realistic delay
        ref_no = gen_ref_no("DL")
        return redirect(url_for("licence_receipt", ref=ref_no))
    return render_template("licence/payment.html", data=session["licence"])


@app.route("/licence/receipt/<ref>")
def licence_receipt(ref: str):
    dl_data = session.get("licence", {})
    session.pop("licence", None)
    return render_template("licence/receipt.html", ref_no=ref,
                           data=dl_data, date=datetime.now().strftime("%d %B %Y"))


# ── 3. Farm Subsidy Claim ─────────────────────────────────────────────────────

@app.route("/subsidy", methods=["GET", "POST"])
def subsidy_step1():
    error = None
    if request.method == "POST":
        farmer_id = request.form.get("farmer_id", "").strip()
        land_area = request.form.get("land_area_acres", "").strip()
        crop = request.form.get("crop_type", "")
        if not all([farmer_id, land_area, crop]):
            error = "All mandatory fields must be filled. Please check the form."
        else:
            try:
                float(land_area)
            except ValueError:
                error = "Land area must be a valid number."
                return render_template("subsidy/step1.html", chaos=chaos_enabled(), error=error)
            session["subsidy"] = {"farmer_id": farmer_id, "land_area": land_area, "crop": crop, "step": 2}
            return redirect(url_for("subsidy_step2"))
    return render_template("subsidy/step1.html", chaos=chaos_enabled(), error=error)


@app.route("/subsidy/step2", methods=["GET", "POST"])
def subsidy_step2():
    if "subsidy" not in session:
        return redirect(url_for("subsidy_step1"))
    error = None
    if request.method == "POST":
        bank_account = request.form.get("bank_account", "").strip()
        ifsc = request.form.get("ifsc", "").strip()
        # Basic IFSC validation
        if not bank_account.isdigit() or len(bank_account) < 9:
            error = "Bank account number must be numeric and at least 9 digits."
        elif not (len(ifsc) == 11 and ifsc[:4].isalpha()):
            error = "Please enter a valid IFSC code (e.g. SBIN0001234)."
        else:
            session["subsidy"].update({"bank_account": bank_account[-4:].rjust(len(bank_account), "*"), "ifsc": ifsc})
            return redirect(url_for("subsidy_upload"))
    return render_template("subsidy/step2.html", data=session["subsidy"], error=error)


@app.route("/subsidy/upload", methods=["GET", "POST"])
def subsidy_upload():
    if "subsidy" not in session:
        return redirect(url_for("subsidy_step1"))
    error = None
    if request.method == "POST":
        f = request.files.get("land_record")
        passbook = request.files.get("passbook")
        if not f or not passbook:
            error = "Both land record and bank passbook are required."
        else:
            # File size checks (chaos mode enforces limits)
            if chaos_enabled():
                if len(f.read()) > 200 * 1024:
                    error = "Land record PDF must be ≤ 200 KB. Please compress and re-upload."
                    return render_template("subsidy/upload.html", data=session["subsidy"], error=error)
            session["subsidy"]["docs_uploaded"] = True
            return redirect(url_for("subsidy_review"))
    return render_template("subsidy/upload.html", data=session["subsidy"], error=error)


@app.route("/subsidy/review", methods=["GET", "POST"])
def subsidy_review():
    if "subsidy" not in session:
        return redirect(url_for("subsidy_step1"))
    if request.method == "POST":
        declaration = request.form.get("declaration", "")
        if declaration != "agreed":
            return render_template("subsidy/review.html",
                                   data=session["subsidy"],
                                   error="You must accept the declaration to proceed.")
        ref_no = gen_ref_no("SUB")
        session.pop("subsidy", None)
        return redirect(url_for("subsidy_receipt", ref=ref_no))
    return render_template("subsidy/review.html", data=session["subsidy"], error=None)


@app.route("/subsidy/receipt/<ref>")
def subsidy_receipt(ref: str):
    return render_template("subsidy/receipt.html", ref_no=ref,
                           date=datetime.now().strftime("%d %B %Y"))


# ── Status check endpoint ─────────────────────────────────────────────────────

@app.route("/status/<ref>")
def check_status(ref: str):
    """Programmatic status check for ServiceBot."""
    status_map = {
        "SCH": "Under Review",
        "DL": "Processing",
        "SUB": "Disbursement Pending",
    }
    prefix = ref.split("-")[0] if "-" in ref else "SCH"
    return jsonify({
        "reference_number": ref,
        "status": status_map.get(prefix, "Under Review"),
        "last_updated": datetime.now().isoformat(),
    })


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port, debug=True)

