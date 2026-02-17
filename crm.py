import streamlit as st
import hashlib
import json
import pandas as pd
import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from dotenv import load_dotenv
from sqlalchemy import (
    create_engine, Column, Integer, String, Text,
    Float, Boolean, func
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

load_dotenv()

# --------------------------------------------------
# Database
# --------------------------------------------------
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///crm.db")
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

engine = create_engine(
    DATABASE_URL, pool_pre_ping=True,
    pool_size=10, max_overflow=20, pool_recycle=3600, echo=False
)
Base = declarative_base()

# --------------------------------------------------
# Models
# --------------------------------------------------
class CRMUser(Base):
    __tablename__ = "crm_users"
    id            = Column(Integer, primary_key=True, autoincrement=True)
    username      = Column(String(255), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role          = Column(String(50), default="admin")
    created_at    = Column(String(255))
    last_login    = Column(String(255))

class Contact(Base):
    __tablename__ = "crm_contacts"
    id            = Column(Integer, primary_key=True, autoincrement=True)
    first_name    = Column(String(255), nullable=False)
    last_name     = Column(String(255))
    company       = Column(String(255))
    role          = Column(String(255))
    email         = Column(String(255))
    phone         = Column(String(100))
    suburb        = Column(String(255))
    status        = Column(String(50), default="Active")
    tags          = Column(String(500))
    notes         = Column(Text)
    file_url      = Column(String(1000))
    created_at    = Column(String(255))
    updated_at    = Column(String(255))

class Advertiser(Base):
    __tablename__ = "crm_advertisers"
    id            = Column(Integer, primary_key=True, autoincrement=True)
    company       = Column(String(255), nullable=False)
    contact_name  = Column(String(255))
    email         = Column(String(255))
    phone         = Column(String(100))
    suburb        = Column(String(255))
    status        = Column(String(50), default="Lead")
    ad_package    = Column(String(255))
    preferred_mag = Column(String(255))
    social_media  = Column(Boolean, default=False)
    deal_value    = Column(Float, default=0.0)
    deal_stage    = Column(String(100), default="New")
    file_url      = Column(String(1000))
    notes         = Column(Text)
    created_at    = Column(String(255))
    updated_at    = Column(String(255))

class Lead(Base):
    __tablename__ = "crm_leads"
    id            = Column(Integer, primary_key=True, autoincrement=True)
    first_name    = Column(String(255), nullable=False)
    last_name     = Column(String(255))
    company       = Column(String(255))
    email         = Column(String(255))
    phone         = Column(String(100))
    source        = Column(String(255))
    status        = Column(String(50), default="New")
    interest      = Column(String(255))
    notes         = Column(Text)
    file_url      = Column(String(1000))
    created_at    = Column(String(255))
    updated_at    = Column(String(255))

class InteractionLog(Base):
    __tablename__ = "crm_interactions"
    id            = Column(Integer, primary_key=True, autoincrement=True)
    entity_type   = Column(String(100))
    entity_id     = Column(Integer)
    entity_name   = Column(String(255))
    type          = Column(String(50))
    subject       = Column(String(500))
    detail        = Column(Text)
    performed_by  = Column(String(255))
    performed_at  = Column(String(255))

class EmailTemplate(Base):
    __tablename__ = "crm_email_templates"
    id            = Column(Integer, primary_key=True, autoincrement=True)
    name          = Column(String(255), nullable=False)
    subject       = Column(String(500))
    body_html     = Column(Text)
    category      = Column(String(100), default="General")
    created_by    = Column(String(255))
    created_at    = Column(String(255))
    updated_at    = Column(String(255))

class EmailCampaign(Base):
    __tablename__ = "crm_email_campaigns"
    id            = Column(Integer, primary_key=True, autoincrement=True)
    name          = Column(String(255), nullable=False)
    subject       = Column(String(500))
    body_html     = Column(Text)
    segment       = Column(String(255))
    status        = Column(String(50), default="Draft")
    sent_count    = Column(Integer, default=0)
    created_by    = Column(String(255))
    created_at    = Column(String(255))
    sent_at       = Column(String(255))

class EmailSend(Base):
    __tablename__ = "crm_email_sends"
    id              = Column(Integer, primary_key=True, autoincrement=True)
    campaign_id     = Column(Integer)
    recipient_email = Column(String(255))
    recipient_name  = Column(String(255))
    status          = Column(String(50), default="Sent")
    sent_at         = Column(String(255))

class Unsubscribe(Base):
    __tablename__ = "crm_unsubscribes"
    id                = Column(Integer, primary_key=True, autoincrement=True)
    email             = Column(String(255), unique=True)
    unsubscribed_at   = Column(String(255))

# --------------------------------------------------
# Migration & session
# --------------------------------------------------
def run_migrations():
    try:
        Base.metadata.create_all(engine)
    except Exception as e:
        print(f"Migration error: {e}")

run_migrations()
SessionLocal = sessionmaker(bind=engine)

def get_db():
    db = SessionLocal()
    try:
        return db
    except Exception as e:
        db.close()
        raise e

def create_default_admin():
    db = get_db()
    try:
        if not db.query(CRMUser).filter_by(username="admin").first():
            db.add(CRMUser(
                username="admin",
                password_hash=hashlib.sha256("admin123".encode()).hexdigest(),
                role="admin",
                created_at=datetime.utcnow().isoformat()
            ))
            db.commit()
    except:
        db.rollback()
    finally:
        db.close()

create_default_admin()

# --------------------------------------------------
# Helpers
# --------------------------------------------------
def hash_pw(p): return hashlib.sha256(p.encode()).hexdigest()
def now_str():  return datetime.utcnow().isoformat()
def today():    return datetime.utcnow().strftime("%d %b %Y %H:%M")

def verify_login(username, password):
    db = get_db()
    try:
        user = db.query(CRMUser).filter_by(
            username=username, password_hash=hash_pw(password)
        ).first()
        if user:
            user.last_login = now_str()
            db.commit()
            return {"id": user.id, "username": user.username, "role": user.role}
        return None
    except:
        return None
    finally:
        db.close()

def log_interaction(entity_type, entity_id, entity_name, itype, subject="", detail=""):
    db = get_db()
    try:
        db.add(InteractionLog(
            entity_type=entity_type, entity_id=entity_id,
            entity_name=entity_name, type=itype,
            subject=subject, detail=detail,
            performed_by=st.session_state.get("user", {}).get("username", "system"),
            performed_at=now_str()
        ))
        db.commit()
    except:
        db.rollback()
    finally:
        db.close()

def is_unsubscribed(email):
    db = get_db()
    try:
        return db.query(Unsubscribe).filter_by(email=email.lower().strip()).first() is not None
    finally:
        db.close()

def search_filter(records, query, fields):
    if not query: return records
    q = query.lower()
    return [r for r in records if any(q in str(getattr(r, f, "") or "").lower() for f in fields)]

STAGE_ORDER = ["New", "Contacted", "Proposal", "Negotiation", "Won", "Lost"]

# --------------------------------------------------
# SMTP email sender
# --------------------------------------------------
def send_email_smtp(to_email, to_name, subject, body_html):
    smtp_user = os.getenv("SMTP_USER", "")
    smtp_pass = os.getenv("SMTP_PASS", "")
    smtp_host = os.getenv("SMTP_HOST", "smtp.gmail.com")
    smtp_port = int(os.getenv("SMTP_PORT", "587"))
    if not smtp_user or not smtp_pass:
        return False, "SMTP_USER / SMTP_PASS environment variables not configured"
    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"]    = f"SA Footballer <{smtp_user}>"
        msg["To"]      = f"{to_name} <{to_email}>"
        msg.attach(MIMEText(body_html, "html"))
        with smtplib.SMTP(smtp_host, smtp_port) as server:
            server.ehlo()
            server.starttls()
            server.login(smtp_user, smtp_pass)
            server.sendmail(smtp_user, to_email, msg.as_string())
        return True, "OK"
    except Exception as e:
        return False, str(e)

# --------------------------------------------------
# Page config & CSS
# --------------------------------------------------
st.set_page_config(
    page_title="SA Footballer CRM",
    page_icon="🏈",
    layout="wide",
    initial_sidebar_state="expanded"
)

ACCENT = "#e85d26"

st.markdown(f"""
<style>
    .stApp {{ background: linear-gradient(135deg,#0f172a 0%,#1a1f35 60%,#0d1b2a 100%); }}
    .block-container {{ padding-top:2rem; padding-bottom:2rem; max-width:1400px; }}

    section[data-testid="stSidebar"] {{ background:linear-gradient(180deg,#1e293b 0%,#0f172a 100%); }}
    section[data-testid="stSidebar"] > div {{ background:transparent; }}
    section[data-testid="stSidebar"] h1,
    section[data-testid="stSidebar"] h2,
    section[data-testid="stSidebar"] h3,
    section[data-testid="stSidebar"] p,
    section[data-testid="stSidebar"] label,
    section[data-testid="stSidebar"] span {{ color:#fff !important; }}
    section[data-testid="stSidebar"] div[role="radiogroup"] label {{
        background:rgba(255,255,255,0.07); padding:0.65rem 1rem;
        border-radius:10px; margin:0.2rem 0; transition:all 0.2s ease; color:#fff !important;
    }}
    section[data-testid="stSidebar"] div[role="radiogroup"] label:hover {{
        background:rgba(232,93,38,0.25); transform:translateX(4px);
    }}

    h1 {{ color:#fff !important; font-weight:800 !important; }}
    h2 {{ color:#fff !important; font-weight:700 !important;
         border-bottom:2px solid rgba(255,255,255,0.1); padding-bottom:0.4rem; }}
    h3 {{ color:#e2e8f0 !important; font-weight:600 !important; }}

    div[data-testid="metric-container"] {{
        background:rgba(255,255,255,0.06); border:1px solid rgba(255,255,255,0.1);
        border-radius:14px; padding:1.2rem; transition:all 0.25s ease;
    }}
    div[data-testid="metric-container"]:hover {{
        background:rgba(232,93,38,0.12); border-color:rgba(232,93,38,0.4);
        transform:translateY(-3px);
    }}
    div[data-testid="stMetricValue"] {{ color:{ACCENT} !important; font-weight:800 !important; }}
    div[data-testid="stMetricLabel"] {{ color:#94a3b8 !important; font-size:0.8rem !important; text-transform:uppercase; }}

    .stTextInput>div>div>input,
    .stTextArea textarea,
    .stSelectbox>div>div,
    .stNumberInput>div>div>input {{
        background:#1e293b !important; color:#e2e8f0 !important;
        border:1px solid rgba(255,255,255,0.12) !important; border-radius:10px;
    }}
    .stTextInput>div>div>input::placeholder {{ color:#475569 !important; }}
    .stTextInput>div>div>input:focus, .stTextArea textarea:focus {{
        border-color:{ACCENT} !important; box-shadow:0 0 0 3px rgba(232,93,38,0.2) !important;
    }}
    .stTextInput>label,.stTextArea>label,.stSelectbox>label,
    .stNumberInput>label,.stCheckbox>label {{ color:#94a3b8 !important; font-size:0.83rem !important; font-weight:600; }}

    div[data-testid="stExpander"] {{
        background:rgba(255,255,255,0.04) !important;
        border:1px solid rgba(255,255,255,0.08) !important; border-radius:12px; margin:0.35rem 0;
    }}
    div[data-testid="stExpander"]:hover {{ border-color:rgba(232,93,38,0.35) !important; }}
    div[data-testid="stExpander"] summary,
    div[data-testid="stExpander"] p,
    div[data-testid="stExpander"] span,
    div[data-testid="stExpander"] strong,
    div[data-testid="stExpander"] label {{ color:#e2e8f0 !important; }}
    div[data-testid="stExpander"] .stTextInput>div>div>input,
    div[data-testid="stExpander"] .stTextArea textarea,
    div[data-testid="stExpander"] .stSelectbox>div>div {{
        background:#0f172a !important; color:#e2e8f0 !important;
    }}
    div[data-testid="stExpander"] .stTextInput>label,
    div[data-testid="stExpander"] .stTextArea>label,
    div[data-testid="stExpander"] .stSelectbox>label {{ color:#94a3b8 !important; }}

    .stButton>button {{
        background:linear-gradient(135deg,{ACCENT} 0%,#c44a1a 100%);
        color:white !important; border:none; border-radius:10px; font-weight:600;
        transition:all 0.22s ease; box-shadow:0 4px 14px rgba(232,93,38,0.3);
    }}
    .stButton>button:hover {{
        background:linear-gradient(135deg,#c44a1a 0%,#9e3a12 100%);
        transform:translateY(-2px); box-shadow:0 6px 20px rgba(232,93,38,0.45);
    }}
    .stDownloadButton>button {{
        background:linear-gradient(135deg,#10b981 0%,#059669 100%) !important;
        color:white !important; border:none !important; border-radius:10px; font-weight:600;
    }}

    div[data-testid="stDataFrame"] {{
        background:rgba(255,255,255,0.03); border-radius:12px;
        border:1px solid rgba(255,255,255,0.07);
    }}

    .stSuccess {{ background:rgba(16,185,129,0.12) !important; color:#6ee7b7 !important; border-left-color:#10b981 !important; }}
    .stInfo    {{ background:rgba(59,130,246,0.12) !important; color:#93c5fd !important; border-left-color:#3b82f6 !important; }}
    .stWarning {{ background:rgba(245,158,11,0.12) !important; color:#fde68a !important; border-left-color:#f59e0b !important; }}
    .stError   {{ background:rgba(239,68,68,0.12) !important;  color:#fca5a5 !important; border-left-color:#ef4444 !important; }}

    .pill {{ display:inline-block; padding:0.2rem 0.7rem; border-radius:20px; font-size:0.76rem; font-weight:700; }}
    .pill-active      {{ background:#10b981; color:#fff; }}
    .pill-lead        {{ background:#f59e0b; color:#fff; }}
    .pill-inactive    {{ background:#475569; color:#fff; }}
    .pill-new         {{ background:#3b82f6; color:#fff; }}
    .pill-contacted   {{ background:#8b5cf6; color:#fff; }}
    .pill-proposal    {{ background:#f59e0b; color:#fff; }}
    .pill-negotiation {{ background:{ACCENT}; color:#fff; }}
    .pill-won         {{ background:#10b981; color:#fff; }}
    .pill-lost        {{ background:#ef4444; color:#fff; }}
    .pill-qualified   {{ background:#06b6d4; color:#fff; }}
    .pill-converted   {{ background:#10b981; color:#fff; }}
    .pill-dead        {{ background:#475569; color:#fff; }}
    .pill-draft       {{ background:#475569; color:#fff; }}
    .pill-sent        {{ background:#10b981; color:#fff; }}

    .rec-card {{
        background:rgba(255,255,255,0.05); border:1px solid rgba(255,255,255,0.09);
        border-radius:14px; padding:1.1rem 1.4rem; margin-bottom:0.6rem; transition:all 0.22s ease;
    }}
    .rec-card:hover {{ border-color:rgba(232,93,38,0.35); background:rgba(232,93,38,0.07); }}

    .deal-col {{
        background:rgba(255,255,255,0.04); border:1px solid rgba(255,255,255,0.08);
        border-radius:14px; padding:1rem; min-height:200px;
    }}
    .deal-card {{
        background:rgba(255,255,255,0.08); border:1px solid rgba(255,255,255,0.1);
        border-radius:10px; padding:0.75rem 0.9rem; margin-bottom:0.5rem; font-size:0.85rem;
    }}
    .deal-card:hover {{ border-color:rgba(232,93,38,0.5); }}

    .login-wrap {{
        background:rgba(255,255,255,0.05); border:1px solid rgba(255,255,255,0.1);
        border-radius:20px; padding:3rem; box-shadow:0 20px 60px rgba(0,0,0,0.5);
    }}
    hr {{ border-color:rgba(255,255,255,0.08) !important; }}
</style>
""", unsafe_allow_html=True)

def pill(label):
    cls = f"pill-{label.lower().replace(' ','').replace('/','')}" if label else "pill-inactive"
    return f'<span class="pill {cls}">{label or "—"}</span>'

# ==================================================
# LOGIN
# ==================================================
def login_page():
    col1, col2, col3 = st.columns([1, 1.3, 1])
    with col2:
        try: st.image("assets/logo.png", width=160)
        except: st.markdown("<h2 style='text-align:center;color:white'>🏈</h2>", unsafe_allow_html=True)
        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown('<div class="login-wrap">', unsafe_allow_html=True)
        st.markdown("## 🔐 CRM Login")
        st.markdown("<p style='color:#94a3b8'>SA Footballer · Business & Contacts CRM</p>", unsafe_allow_html=True)
        st.markdown("<br>", unsafe_allow_html=True)
        username = st.text_input("👤 Username", placeholder="Enter username")
        password = st.text_input("🔒 Password", type="password", placeholder="Enter password")
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("🚀 Sign In", use_container_width=True):
            if username and password:
                user = verify_login(username, password)
                if user:
                    st.session_state.logged_in = True
                    st.session_state.user = user
                    st.success(f"✅ Welcome, {user['username']}!")
                    st.rerun()
                else:
                    st.error("❌ Invalid credentials")
            else:
                st.warning("⚠️ Please enter both fields")
        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown("<p style='color:#334155;font-size:0.8rem;text-align:center'>Default: admin / admin123</p>", unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)

def logout():
    st.session_state.logged_in = False
    st.session_state.user = None
    st.rerun()

# ==================================================
# OVERVIEW
# ==================================================
def page_overview():
    st.header("📊 CRM Overview")
    st.markdown("<br>", unsafe_allow_html=True)
    db = get_db()
    try:
        c1,c2,c3,c4,c5 = st.columns(5)
        c1.metric("👤 Contacts",    db.query(Contact).count())
        c2.metric("📣 Advertisers", db.query(Advertiser).filter_by(status="Active").count(),
                  f"{db.query(Advertiser).count()} total")
        c3.metric("🎯 Leads",       db.query(Lead).filter(Lead.status.notin_(["Converted","Dead"])).count())
        won = db.query(func.sum(Advertiser.deal_value)).filter_by(deal_stage="Won").scalar() or 0
        c4.metric("💰 Won Value",   f"${won:,.0f}")
        c5.metric("📧 Campaigns",   db.query(EmailCampaign).filter_by(status="Sent").count())

        st.markdown("<br>", unsafe_allow_html=True)
        st.divider()
        col_l, col_r = st.columns([1.7, 1])

        with col_l:
            st.subheader("🕒 Recent Interactions")
            st.markdown("<br>", unsafe_allow_html=True)
            logs = db.query(InteractionLog).order_by(InteractionLog.id.desc()).limit(10).all()
            if not logs:
                st.info("📭 No interactions yet.")
            for lg in logs:
                icon = {"Email":"📧","Call":"📞","Note":"📝","Meeting":"🤝"}.get(lg.type,"📋")
                ent_icon = {"Contact":"👤","Advertiser":"📣","Lead":"🎯"}.get(lg.entity_type,"📋")
                st.markdown(f"""
                <div class="rec-card" style="padding:0.8rem 1.1rem;">
                    {icon} <strong style="color:#e2e8f0;">{lg.subject or lg.type}</strong>
                    &nbsp;{ent_icon} <span style="color:#94a3b8;font-size:0.85rem;">{lg.entity_name}</span>
                    <span style="float:right;color:#475569;font-size:0.78rem;">
                        {lg.performed_by} · {lg.performed_at[:16] if lg.performed_at else ''}
                    </span>
                    {"<br><span style='color:#64748b;font-size:0.8rem;margin-left:1.5rem;'>" + (lg.detail or '')[:100] + "</span>" if lg.detail else ""}
                </div>
                """, unsafe_allow_html=True)

        with col_r:
            st.subheader("📈 Deal Pipeline")
            st.markdown("<br>", unsafe_allow_html=True)
            stage_colours = {"New":"#3b82f6","Contacted":"#8b5cf6","Proposal":"#f59e0b",
                             "Negotiation":ACCENT,"Won":"#10b981","Lost":"#ef4444"}
            for stage in STAGE_ORDER:
                ads = db.query(Advertiser).filter_by(deal_stage=stage).all()
                val = sum(a.deal_value or 0 for a in ads)
                col = stage_colours.get(stage, "#64748b")
                st.markdown(f"""
                <div style="display:flex;justify-content:space-between;padding:0.6rem 1rem;
                    background:rgba(255,255,255,0.05);border-radius:10px;margin-bottom:0.4rem;
                    border-left:3px solid {col};">
                    <span style="color:#e2e8f0;font-weight:600;">{stage}</span>
                    <span style="color:#94a3b8;font-size:0.85rem;">{len(ads)} · ${val:,.0f}</span>
                </div>
                """, unsafe_allow_html=True)
    finally:
        db.close()

# ==================================================
# INLINE EMAIL SENDER (shared across sections)
# ==================================================
def inline_send_email(entity_type, entity_id, entity_name, to_email):
    db = get_db()
    try:
        templates = db.query(EmailTemplate).order_by(EmailTemplate.name).all()
    finally:
        db.close()

    tpl_opts = ["— Blank —"] + [t.name for t in templates]
    chosen   = st.selectbox("Use Template", tpl_opts, key=f"tpl_{entity_type}_{entity_id}")
    def_subj, def_body = "", ""
    if chosen != "— Blank —":
        tpl = next((t for t in templates if t.name == chosen), None)
        if tpl:
            def_subj = tpl.subject or ""
            def_body = tpl.body_html or ""

    subj = st.text_input("Subject", value=def_subj, key=f"esubj_{entity_type}_{entity_id}")
    body = st.text_area("Body (HTML or plain text)", value=def_body, height=150,
                        key=f"ebody_{entity_type}_{entity_id}")
    if st.button("🚀 Send", key=f"dosend_{entity_type}_{entity_id}"):
        if not subj or not body:
            st.error("⚠️ Subject and body required")
        elif is_unsubscribed(to_email):
            st.error(f"❌ {to_email} is unsubscribed")
        else:
            ok, msg = send_email_smtp(to_email, entity_name, subj, body)
            if ok:
                log_interaction(entity_type, entity_id, entity_name, "Email", subj, body[:300])
                st.success(f"✅ Sent to {to_email}")
                st.session_state[f"show_email_{entity_type}_{entity_id}"] = False
                st.rerun()
            else:
                st.error(f"❌ Failed: {msg}")

def interaction_history(entity_type, entity_id):
    db = get_db()
    try:
        hist = db.query(InteractionLog)\
            .filter_by(entity_type=entity_type, entity_id=entity_id)\
            .order_by(InteractionLog.id.desc()).limit(6).all()
    finally:
        db.close()
    if hist:
        st.markdown("**🕒 Interaction History**")
        for h in hist:
            icon = {"Email":"📧","Call":"📞","Note":"📝","Meeting":"🤝"}.get(h.type,"📋")
            st.markdown(
                f"<span style='color:#64748b;font-size:0.8rem;'>"
                f"{icon} {h.performed_at[:16] if h.performed_at else ''} · "
                f"<strong style='color:#94a3b8'>{h.subject or h.type}</strong>"
                f"{' — ' + (h.detail or '')[:80] if h.detail else ''}</span>",
                unsafe_allow_html=True
            )

# ==================================================
# CONTACTS
# ==================================================
def page_contacts():
    st.header("👤 Contacts")
    st.markdown("<br>", unsafe_allow_html=True)

    with st.expander("➕ Add New Contact"):
        with st.form("add_contact"):
            c1,c2 = st.columns(2)
            fn    = c1.text_input("First Name *")
            ln    = c2.text_input("Last Name")
            comp  = c1.text_input("Company")
            role  = c2.text_input("Role / Title")
            email = c1.text_input("📧 Email")
            phone = c2.text_input("📞 Phone")
            suburb= c1.text_input("📍 Suburb")
            status= c2.selectbox("Status", ["Active","Lead","Inactive"])
            tags  = st.text_input("🏷️ Tags (comma-separated)", placeholder="advertiser, vip, 2026")
            furl  = st.text_input("🔗 File URL", placeholder="Google Drive or Dropbox link")
            notes = st.text_area("📝 Notes", height=80)
            sub   = st.form_submit_button("💾 Save Contact", use_container_width=True)
        if sub:
            if not fn:
                st.error("⚠️ First name required")
            else:
                db = get_db()
                try:
                    c = Contact(first_name=fn, last_name=ln, company=comp, role=role,
                                email=email, phone=phone, suburb=suburb, status=status,
                                tags=tags, notes=notes, file_url=furl,
                                created_at=now_str(), updated_at=now_str())
                    db.add(c); db.commit()
                    log_interaction("Contact", c.id, f"{fn} {ln}", "Note", "Record created")
                    st.success(f"✅ {fn} {ln} added!"); st.rerun()
                except Exception as e:
                    db.rollback(); st.error(f"Error: {e}")
                finally:
                    db.close()

    with st.expander("📥 Bulk Import (CSV)"):
        st.markdown("<p style='color:#94a3b8;font-size:0.83rem;'>Columns: first_name, last_name, company, email, phone, suburb, status</p>", unsafe_allow_html=True)
        csv_file = st.file_uploader("Upload CSV", type=["csv"], key="contact_csv")
        if csv_file:
            try:
                df = pd.read_csv(csv_file)
                st.dataframe(df.head(), use_container_width=True)
                if st.button("📥 Import All", key="import_contacts"):
                    db = get_db(); count = 0
                    try:
                        for _, row in df.iterrows():
                            db.add(Contact(
                                first_name=str(row.get("first_name","")),
                                last_name=str(row.get("last_name","")),
                                company=str(row.get("company","")),
                                email=str(row.get("email","")),
                                phone=str(row.get("phone","")),
                                suburb=str(row.get("suburb","")),
                                status=str(row.get("status","Active")),
                                created_at=now_str(), updated_at=now_str()
                            ))
                            count += 1
                        db.commit()
                        st.success(f"✅ {count} contacts imported!"); st.rerun()
                    except Exception as e:
                        db.rollback(); st.error(f"Import error: {e}")
                    finally:
                        db.close()
            except Exception as e:
                st.error(f"CSV error: {e}")

    st.markdown("<br>", unsafe_allow_html=True)
    c1,c2 = st.columns([3,1])
    srch  = c1.text_input("🔍 Search", placeholder="Name, company, email, tag...", label_visibility="collapsed")
    fstat = c2.selectbox("Status", ["All","Active","Lead","Inactive"], label_visibility="collapsed")

    db = get_db()
    try:
        q = db.query(Contact).order_by(Contact.last_name, Contact.first_name)
        if fstat != "All": q = q.filter_by(status=fstat)
        contacts = q.all()
    finally:
        db.close()
    contacts = search_filter(contacts, srch, ["first_name","last_name","company","email","phone","tags"])

    st.markdown(f"<p style='color:#64748b;font-size:0.85rem;'>{len(contacts)} record(s)</p>", unsafe_allow_html=True)
    if contacts:
        exp_df = pd.DataFrame([{"First":c.first_name,"Last":c.last_name,"Company":c.company,
            "Email":c.email,"Phone":c.phone,"Suburb":c.suburb,"Status":c.status} for c in contacts])
        st.download_button("📥 Export CSV", exp_df.to_csv(index=False),
                           f"contacts_{datetime.utcnow().strftime('%Y%m%d')}.csv", "text/csv")

    for ct in contacts:
        full = f"{ct.first_name} {ct.last_name or ''}".strip()
        with st.expander(f"👤  {full}  ·  {ct.company or ''}  ·  {ct.role or ''}"):
            c1,c2,c3 = st.columns([2,2,1])
            with c1:
                st.markdown(f"**📧** {ct.email or '—'}")
                st.markdown(f"**📞** {ct.phone or '—'}")
                st.markdown(f"**📍** {ct.suburb or '—'}")
                if ct.file_url:
                    st.markdown(f"**🔗** [View File]({ct.file_url})")
            with c2:
                st.markdown(f"**Status:** {pill(ct.status)}", unsafe_allow_html=True)
                if ct.tags: st.markdown(f"**Tags:** `{ct.tags}`")
                if ct.notes:
                    st.markdown(f"**Notes:**")
                    st.markdown(f"<pre style='color:#94a3b8;font-size:0.8rem;white-space:pre-wrap;'>{ct.notes}</pre>", unsafe_allow_html=True)
            with c3:
                if st.button("✏️ Edit",   key=f"edt_ct_{ct.id}", use_container_width=True):
                    st.session_state[f"edit_ct_{ct.id}"] = True
                if st.button("🗑️ Delete", key=f"del_ct_{ct.id}", use_container_width=True):
                    db = get_db()
                    try:
                        obj = db.query(Contact).filter_by(id=ct.id).first()
                        if obj: db.delete(obj); db.commit(); st.success("✅ Deleted"); st.rerun()
                    finally: db.close()

            st.markdown("---")
            qc1,qc2,qc3 = st.columns(3)
            with qc1:
                note = st.text_input("📝 Note", key=f"note_ct_{ct.id}", placeholder="Add quick note...")
                if note and st.button("Save", key=f"svn_ct_{ct.id}"):
                    db = get_db()
                    try:
                        obj = db.query(Contact).filter_by(id=ct.id).first()
                        obj.notes = f"{obj.notes or ''}\n[{today()}] {note}".strip()
                        obj.updated_at = now_str(); db.commit()
                        log_interaction("Contact", ct.id, full, "Note", "Note added", note)
                        st.success("✅ Saved"); st.rerun()
                    finally: db.close()
            with qc2:
                call = st.text_input("📞 Log Call", key=f"call_ct_{ct.id}", placeholder="Call summary...")
                if call and st.button("Log", key=f"lgc_ct_{ct.id}"):
                    log_interaction("Contact", ct.id, full, "Call", f"Call with {full}", call)
                    st.success("✅ Logged"); st.rerun()
            with qc3:
                if ct.email:
                    if st.button("📧 Send Email", key=f"tog_email_ct_{ct.id}", use_container_width=True):
                        st.session_state[f"show_email_Contact_{ct.id}"] = not st.session_state.get(f"show_email_Contact_{ct.id}", False)

            if st.session_state.get(f"show_email_Contact_{ct.id}"):
                inline_send_email("Contact", ct.id, full, ct.email)

            interaction_history("Contact", ct.id)

            if st.session_state.get(f"edit_ct_{ct.id}"):
                st.divider()
                st.markdown("**✏️ Edit Contact**")
                with st.form(f"ef_ct_{ct.id}"):
                    ec1,ec2 = st.columns(2)
                    nfn  = ec1.text_input("First Name", value=ct.first_name)
                    nln  = ec2.text_input("Last Name",  value=ct.last_name or "")
                    ncom = ec1.text_input("Company",    value=ct.company or "")
                    nrol = ec2.text_input("Role",       value=ct.role or "")
                    nem  = ec1.text_input("Email",      value=ct.email or "")
                    nph  = ec2.text_input("Phone",      value=ct.phone or "")
                    nsub = ec1.text_input("Suburb",     value=ct.suburb or "")
                    opts = ["Active","Lead","Inactive"]
                    nst  = ec2.selectbox("Status", opts, index=opts.index(ct.status) if ct.status in opts else 0)
                    ntag = st.text_input("Tags",     value=ct.tags or "")
                    nfrl = st.text_input("File URL", value=ct.file_url or "")
                    nnot = st.text_area("Notes",     value=ct.notes or "")
                    sav  = st.form_submit_button("💾 Save", use_container_width=True)
                if sav:
                    db = get_db()
                    try:
                        obj = db.query(Contact).filter_by(id=ct.id).first()
                        obj.first_name=nfn; obj.last_name=nln; obj.company=ncom; obj.role=nrol
                        obj.email=nem; obj.phone=nph; obj.suburb=nsub; obj.status=nst
                        obj.tags=ntag; obj.file_url=nfrl; obj.notes=nnot; obj.updated_at=now_str()
                        db.commit()
                        log_interaction("Contact", ct.id, f"{nfn} {nln}", "Note", "Record updated")
                        st.session_state[f"edit_ct_{ct.id}"] = False
                        st.success("✅ Updated"); st.rerun()
                    finally: db.close()

# ==================================================
# ADVERTISERS + DEAL BOARD
# ==================================================
def page_advertisers():
    st.header("📣 Advertisers & Deal Management")
    st.markdown("<br>", unsafe_allow_html=True)
    tab1, tab2 = st.tabs(["📋 Advertiser List", "🗂️ Visual Deal Board"])

    with tab1:
        with st.expander("➕ Add New Advertiser"):
            with st.form("add_ad"):
                c1,c2 = st.columns(2)
                comp   = c1.text_input("Company Name *")
                cname  = c2.text_input("Contact Name")
                email  = c1.text_input("📧 Email")
                phone  = c2.text_input("📞 Phone")
                suburb = c1.text_input("📍 Suburb")
                pkg    = c2.selectbox("Ad Package", ["Full Page","Half Page","Quarter Page","Digital Banner","Social Media Post","Custom"])
                pmag   = c1.text_input("Preferred Magazine / Edition")
                social = c2.checkbox("Includes Social Media Ads")
                val    = c1.number_input("💰 Deal Value ($)", min_value=0.0, step=50.0)
                stage  = c2.selectbox("Deal Stage", STAGE_ORDER)
                status = st.selectbox("Status", ["Lead","Active","Inactive","Won","Lost"])
                furl   = st.text_input("🔗 File URL", placeholder="Contract / artwork / invoice link")
                notes  = st.text_area("📝 Notes", height=80)
                sub    = st.form_submit_button("💾 Save Advertiser", use_container_width=True)
            if sub:
                if not comp:
                    st.error("⚠️ Company name required")
                else:
                    db = get_db()
                    try:
                        ad = Advertiser(company=comp, contact_name=cname, email=email,
                                        phone=phone, suburb=suburb, ad_package=pkg,
                                        preferred_mag=pmag, social_media=social,
                                        deal_value=val, deal_stage=stage, status=status,
                                        file_url=furl, notes=notes,
                                        created_at=now_str(), updated_at=now_str())
                        db.add(ad); db.commit()
                        log_interaction("Advertiser", ad.id, comp, "Note", "Record created",
                                        f"Package: {pkg}, Stage: {stage}, Value: ${val}")
                        st.success(f"✅ {comp} added!"); st.rerun()
                    except Exception as e:
                        db.rollback(); st.error(f"Error: {e}")
                    finally:
                        db.close()

        st.markdown("<br>", unsafe_allow_html=True)
        c1,c2,c3 = st.columns([2,1,1])
        srch  = c1.text_input("🔍 Search", placeholder="Company, contact, package...", label_visibility="collapsed")
        fstat = c2.selectbox("Status", ["All","Active","Lead","Inactive","Won","Lost"], label_visibility="collapsed")
        fstg  = c3.selectbox("Stage",  ["All"]+STAGE_ORDER, label_visibility="collapsed")

        db = get_db()
        try:
            q = db.query(Advertiser).order_by(Advertiser.company)
            if fstat != "All": q = q.filter_by(status=fstat)
            if fstg  != "All": q = q.filter_by(deal_stage=fstg)
            advertisers = q.all()
        finally:
            db.close()
        advertisers = search_filter(advertisers, srch, ["company","contact_name","email","ad_package","preferred_mag"])
        st.markdown(f"<p style='color:#64748b;font-size:0.85rem;'>{len(advertisers)} record(s)</p>", unsafe_allow_html=True)

        for ad in advertisers:
            soc = " · 📱 Social" if ad.social_media else ""
            with st.expander(f"📣  {ad.company}  ·  {ad.ad_package or ''}  ·  ${ad.deal_value or 0:,.0f}{soc}"):
                c1,c2,c3 = st.columns([2,2,1])
                with c1:
                    st.markdown(f"**👤** {ad.contact_name or '—'}")
                    st.markdown(f"**📧** {ad.email or '—'}")
                    st.markdown(f"**📞** {ad.phone or '—'}")
                    st.markdown(f"**📦** {ad.ad_package or '—'}")
                    st.markdown(f"**📰** {ad.preferred_mag or '—'}")
                    if ad.file_url: st.markdown(f"**🔗** [View File]({ad.file_url})")
                with c2:
                    st.markdown(f"**Status:** {pill(ad.status)}", unsafe_allow_html=True)
                    st.markdown(f"**Stage:** {pill(ad.deal_stage)}", unsafe_allow_html=True)
                    st.markdown(f"**💰 Value:** ${ad.deal_value or 0:,.2f}")
                    if ad.notes:
                        st.markdown(f"**Notes:**")
                        st.markdown(f"<pre style='color:#94a3b8;font-size:0.8rem;white-space:pre-wrap;'>{ad.notes}</pre>", unsafe_allow_html=True)
                with c3:
                    if st.button("✏️ Edit",   key=f"edt_ad_{ad.id}", use_container_width=True):
                        st.session_state[f"edit_ad_{ad.id}"] = True
                    if st.button("🗑️ Delete", key=f"del_ad_{ad.id}", use_container_width=True):
                        db = get_db()
                        try:
                            obj = db.query(Advertiser).filter_by(id=ad.id).first()
                            if obj: db.delete(obj); db.commit(); st.success("✅ Deleted"); st.rerun()
                        finally: db.close()

                st.markdown("---")
                qc1,qc2 = st.columns(2)
                with qc1:
                    nstg = st.selectbox("Move Stage →", STAGE_ORDER,
                                        index=STAGE_ORDER.index(ad.deal_stage) if ad.deal_stage in STAGE_ORDER else 0,
                                        key=f"stg_ad_{ad.id}")
                    if st.button("Update Stage", key=f"upstg_{ad.id}"):
                        db = get_db()
                        try:
                            obj = db.query(Advertiser).filter_by(id=ad.id).first()
                            old = obj.deal_stage; obj.deal_stage=nstg; obj.updated_at=now_str(); db.commit()
                            log_interaction("Advertiser", ad.id, ad.company, "Note", f"Stage: {old} → {nstg}")
                            st.success("✅ Stage updated"); st.rerun()
                        finally: db.close()
                with qc2:
                    note = st.text_input("📝 Note", key=f"note_ad_{ad.id}", placeholder="Add note...")
                    if note and st.button("Save", key=f"svn_ad_{ad.id}"):
                        db = get_db()
                        try:
                            obj = db.query(Advertiser).filter_by(id=ad.id).first()
                            obj.notes = f"{obj.notes or ''}\n[{today()}] {note}".strip()
                            obj.updated_at = now_str(); db.commit()
                            log_interaction("Advertiser", ad.id, ad.company, "Note", "Note added", note)
                            st.success("✅ Saved"); st.rerun()
                        finally: db.close()

                if ad.email:
                    if st.button("📧 Send Email", key=f"tog_email_ad_{ad.id}"):
                        st.session_state[f"show_email_Advertiser_{ad.id}"] = not st.session_state.get(f"show_email_Advertiser_{ad.id}", False)
                    if st.session_state.get(f"show_email_Advertiser_{ad.id}"):
                        inline_send_email("Advertiser", ad.id, ad.company, ad.email)

                interaction_history("Advertiser", ad.id)

                if st.session_state.get(f"edit_ad_{ad.id}"):
                    st.divider(); st.markdown("**✏️ Edit Advertiser**")
                    with st.form(f"ef_ad_{ad.id}"):
                        ec1,ec2 = st.columns(2)
                        ncom  = ec1.text_input("Company",    value=ad.company)
                        ncn   = ec2.text_input("Contact",    value=ad.contact_name or "")
                        nem   = ec1.text_input("Email",      value=ad.email or "")
                        nph   = ec2.text_input("Phone",      value=ad.phone or "")
                        nsub  = ec1.text_input("Suburb",     value=ad.suburb or "")
                        pkgs  = ["Full Page","Half Page","Quarter Page","Digital Banner","Social Media Post","Custom"]
                        npkg  = ec2.selectbox("Package", pkgs, index=pkgs.index(ad.ad_package) if ad.ad_package in pkgs else 0)
                        npmag = ec1.text_input("Preferred Magazine", value=ad.preferred_mag or "")
                        nsoc  = ec2.checkbox("Social Media Ads", value=bool(ad.social_media))
                        nval  = ec1.number_input("Deal Value ($)", value=float(ad.deal_value or 0), min_value=0.0, step=50.0)
                        nstg2 = ec2.selectbox("Stage",  STAGE_ORDER, index=STAGE_ORDER.index(ad.deal_stage) if ad.deal_stage in STAGE_ORDER else 0)
                        sops  = ["Lead","Active","Inactive","Won","Lost"]
                        nstat = ec1.selectbox("Status", sops, index=sops.index(ad.status) if ad.status in sops else 0)
                        nfrl  = st.text_input("File URL", value=ad.file_url or "")
                        nnot  = st.text_area("Notes",    value=ad.notes or "")
                        sav   = st.form_submit_button("💾 Save", use_container_width=True)
                    if sav:
                        db = get_db()
                        try:
                            obj = db.query(Advertiser).filter_by(id=ad.id).first()
                            obj.company=ncom; obj.contact_name=ncn; obj.email=nem; obj.phone=nph
                            obj.suburb=nsub; obj.ad_package=npkg; obj.preferred_mag=npmag
                            obj.social_media=nsoc; obj.deal_value=nval; obj.deal_stage=nstg2
                            obj.status=nstat; obj.file_url=nfrl; obj.notes=nnot; obj.updated_at=now_str()
                            db.commit()
                            log_interaction("Advertiser", ad.id, ncom, "Note", "Record updated")
                            st.session_state[f"edit_ad_{ad.id}"] = False
                            st.success("✅ Updated"); st.rerun()
                        finally: db.close()

    with tab2:
        st.subheader("🗂️ Visual Deal Board")
        st.markdown("<br>", unsafe_allow_html=True)
        db = get_db()
        try:
            stage_colours = {"New":"#3b82f6","Contacted":"#8b5cf6","Proposal":"#f59e0b",
                             "Negotiation":ACCENT,"Won":"#10b981","Lost":"#ef4444"}
            cols = st.columns(len(STAGE_ORDER))
            for i, stage in enumerate(STAGE_ORDER):
                ads   = db.query(Advertiser).filter_by(deal_stage=stage).all()
                total = sum(a.deal_value or 0 for a in ads)
                col   = stage_colours.get(stage, "#64748b")
                with cols[i]:
                    st.markdown(f"""
                    <div class="deal-col">
                        <div style="color:{col};font-weight:700;font-size:0.88rem;
                            text-transform:uppercase;letter-spacing:1px;margin-bottom:0.4rem;">
                            {stage}
                        </div>
                        <div style="color:#64748b;font-size:0.78rem;margin-bottom:0.9rem;">
                            {len(ads)} deals · ${total:,.0f}
                        </div>
                    """, unsafe_allow_html=True)
                    for a in ads:
                        st.markdown(f"""
                        <div class="deal-card">
                            <strong style="color:#e2e8f0;">{a.company}</strong><br>
                            <span style="color:#94a3b8;font-size:0.78rem;">{a.ad_package or '—'}</span><br>
                            <span style="color:{col};font-weight:700;">${a.deal_value or 0:,.0f}</span>
                            {"&nbsp;📱" if a.social_media else ""}
                        </div>
                        """, unsafe_allow_html=True)
                    st.markdown("</div>", unsafe_allow_html=True)
        finally:
            db.close()

# ==================================================
# LEADS + TEMPLATE LIBRARY
# ==================================================
def page_leads():
    st.header("🎯 Leads & Templates")
    st.markdown("<br>", unsafe_allow_html=True)
    tab1, tab2 = st.tabs(["🎯 Leads", "📄 Template Library"])

    with tab1:
        with st.expander("➕ Add New Lead"):
            with st.form("add_lead"):
                c1,c2  = st.columns(2)
                fn     = c1.text_input("First Name *")
                ln     = c2.text_input("Last Name")
                comp   = c1.text_input("Company")
                email  = c2.text_input("📧 Email")
                phone  = c1.text_input("📞 Phone")
                source = c2.selectbox("Source", ["Cold","Referral","Website","Event","Social Media","Other"])
                interest=c1.selectbox("Interest", ["Advertising","Subscription","Partnership","Sponsorship","Other"])
                status = c2.selectbox("Status", ["New","Contacted","Qualified","Converted","Dead"])
                notes  = st.text_area("📝 Notes", height=80)
                sub    = st.form_submit_button("💾 Save Lead", use_container_width=True)
            if sub:
                if not fn:
                    st.error("⚠️ First name required")
                else:
                    db = get_db()
                    try:
                        ld = Lead(first_name=fn, last_name=ln, company=comp, email=email,
                                  phone=phone, source=source, interest=interest,
                                  status=status, notes=notes,
                                  created_at=now_str(), updated_at=now_str())
                        db.add(ld); db.commit()
                        log_interaction("Lead", ld.id, f"{fn} {ln}", "Note", "Lead created",
                                        f"Source: {source}, Interest: {interest}")
                        st.success(f"✅ {fn} {ln} added!"); st.rerun()
                    except Exception as e:
                        db.rollback(); st.error(f"Error: {e}")
                    finally:
                        db.close()

        st.markdown("<br>", unsafe_allow_html=True)
        c1,c2,c3 = st.columns([2,1,1])
        srch   = c1.text_input("🔍 Search leads...", placeholder="Name, company, source...", label_visibility="collapsed")
        fstat  = c2.selectbox("Status", ["All","New","Contacted","Qualified","Converted","Dead"], label_visibility="collapsed")
        fsrc   = c3.selectbox("Source", ["All","Cold","Referral","Website","Event","Social Media","Other"], label_visibility="collapsed")

        db = get_db()
        try:
            q = db.query(Lead).order_by(Lead.created_at.desc())
            if fstat != "All": q = q.filter_by(status=fstat)
            if fsrc  != "All": q = q.filter_by(source=fsrc)
            leads = q.all()
        finally:
            db.close()
        leads = search_filter(leads, srch, ["first_name","last_name","company","email","source","interest"])
        st.markdown(f"<p style='color:#64748b;font-size:0.85rem;'>{len(leads)} lead(s)</p>", unsafe_allow_html=True)

        for ld in leads:
            full = f"{ld.first_name} {ld.last_name or ''}".strip()
            with st.expander(f"🎯  {full}  ·  {ld.company or ''}  ·  {ld.source}"):
                c1,c2,c3 = st.columns([2,2,1])
                with c1:
                    st.markdown(f"**📧** {ld.email or '—'}")
                    st.markdown(f"**📞** {ld.phone or '—'}")
                    st.markdown(f"**🏢** {ld.company or '—'}")
                with c2:
                    st.markdown(f"**Status:** {pill(ld.status)}", unsafe_allow_html=True)
                    st.markdown(f"**Source:** {ld.source}")
                    st.markdown(f"**Interest:** {ld.interest}")
                    if ld.notes:
                        st.markdown(f"**Notes:**")
                        st.markdown(f"<pre style='color:#94a3b8;font-size:0.8rem;white-space:pre-wrap;'>{ld.notes}</pre>", unsafe_allow_html=True)
                with c3:
                    if st.button("✏️ Edit",    key=f"edt_ld_{ld.id}", use_container_width=True):
                        st.session_state[f"edit_ld_{ld.id}"] = True
                    if st.button("🗑️ Delete",  key=f"del_ld_{ld.id}", use_container_width=True):
                        db = get_db()
                        try:
                            obj = db.query(Lead).filter_by(id=ld.id).first()
                            if obj: db.delete(obj); db.commit(); st.success("✅ Deleted"); st.rerun()
                        finally: db.close()
                    if st.button("⬆️ Convert", key=f"conv_ld_{ld.id}", use_container_width=True):
                        db = get_db()
                        try:
                            obj = db.query(Lead).filter_by(id=ld.id).first()
                            obj.status="Converted"; obj.updated_at=now_str(); db.commit()
                            log_interaction("Lead", ld.id, full, "Note", "Lead converted")
                            st.success("✅ Converted"); st.rerun()
                        finally: db.close()

                st.markdown("---")
                qc1,qc2 = st.columns(2)
                with qc1:
                    note = st.text_input("📝 Note", key=f"note_ld_{ld.id}", placeholder="Add note...")
                    if note and st.button("Save", key=f"svn_ld_{ld.id}"):
                        db = get_db()
                        try:
                            obj = db.query(Lead).filter_by(id=ld.id).first()
                            obj.notes = f"{obj.notes or ''}\n[{today()}] {note}".strip()
                            obj.updated_at = now_str(); db.commit()
                            log_interaction("Lead", ld.id, full, "Note", "Note added", note)
                            st.success("✅ Saved"); st.rerun()
                        finally: db.close()
                with qc2:
                    sops = ["New","Contacted","Qualified","Converted","Dead"]
                    nst  = st.selectbox("Update Status", sops,
                                        index=sops.index(ld.status) if ld.status in sops else 0,
                                        key=f"statsel_ld_{ld.id}")
                    if st.button("Update", key=f"upstat_ld_{ld.id}"):
                        db = get_db()
                        try:
                            obj = db.query(Lead).filter_by(id=ld.id).first()
                            obj.status=nst; obj.updated_at=now_str(); db.commit()
                            log_interaction("Lead", ld.id, full, "Note", f"Status → {nst}")
                            st.success("✅ Updated"); st.rerun()
                        finally: db.close()

                if ld.email:
                    if st.button("📧 Send Email", key=f"tog_email_ld_{ld.id}"):
                        st.session_state[f"show_email_Lead_{ld.id}"] = not st.session_state.get(f"show_email_Lead_{ld.id}", False)
                    if st.session_state.get(f"show_email_Lead_{ld.id}"):
                        inline_send_email("Lead", ld.id, full, ld.email)

                interaction_history("Lead", ld.id)

                if st.session_state.get(f"edit_ld_{ld.id}"):
                    st.divider(); st.markdown("**✏️ Edit Lead**")
                    with st.form(f"ef_ld_{ld.id}"):
                        ec1,ec2 = st.columns(2)
                        nfn  = ec1.text_input("First Name", value=ld.first_name)
                        nln  = ec2.text_input("Last Name",  value=ld.last_name or "")
                        ncom = ec1.text_input("Company",    value=ld.company or "")
                        nem  = ec2.text_input("Email",      value=ld.email or "")
                        nph  = ec1.text_input("Phone",      value=ld.phone or "")
                        srcs = ["Cold","Referral","Website","Event","Social Media","Other"]
                        nsrc = ec2.selectbox("Source", srcs, index=srcs.index(ld.source) if ld.source in srcs else 0)
                        ints = ["Advertising","Subscription","Partnership","Sponsorship","Other"]
                        nint = ec1.selectbox("Interest", ints, index=ints.index(ld.interest) if ld.interest in ints else 0)
                        nsops= ["New","Contacted","Qualified","Converted","Dead"]
                        nst2 = ec2.selectbox("Status", nsops, index=nsops.index(ld.status) if ld.status in nsops else 0)
                        nnot = st.text_area("Notes", value=ld.notes or "")
                        sav  = st.form_submit_button("💾 Save", use_container_width=True)
                    if sav:
                        db = get_db()
                        try:
                            obj = db.query(Lead).filter_by(id=ld.id).first()
                            obj.first_name=nfn; obj.last_name=nln; obj.company=ncom
                            obj.email=nem; obj.phone=nph; obj.source=nsrc
                            obj.interest=nint; obj.status=nst2; obj.notes=nnot
                            obj.updated_at=now_str(); db.commit()
                            log_interaction("Lead", ld.id, f"{nfn} {nln}", "Note", "Record updated")
                            st.session_state[f"edit_ld_{ld.id}"] = False
                            st.success("✅ Updated"); st.rerun()
                        finally: db.close()

    with tab2:
        st.subheader("📄 Email Template Library")
        st.markdown("<br>", unsafe_allow_html=True)

        with st.expander("➕ Create New Template"):
            with st.form("add_tpl"):
                name     = st.text_input("Template Name *")
                category = st.selectbox("Category", ["Sales Outreach","Follow Up","Invoice","Proposal","General"])
                subject  = st.text_input("Email Subject")
                body     = st.text_area("Body (HTML or plain text)", height=200,
                                        placeholder="Hi {{name}},\n\nYour message here...")
                sub = st.form_submit_button("💾 Save Template", use_container_width=True)
            if sub:
                if not name:
                    st.error("⚠️ Name required")
                else:
                    db = get_db()
                    try:
                        db.add(EmailTemplate(name=name, category=category, subject=subject,
                                             body_html=body,
                                             created_by=st.session_state.user["username"],
                                             created_at=now_str(), updated_at=now_str()))
                        db.commit()
                        st.success(f"✅ Template '{name}' saved!"); st.rerun()
                    except Exception as e:
                        db.rollback(); st.error(f"Error: {e}")
                    finally:
                        db.close()

        db = get_db()
        try:
            templates = db.query(EmailTemplate).order_by(EmailTemplate.category, EmailTemplate.name).all()
        finally:
            db.close()

        if not templates:
            st.info("📭 No templates yet.")
        else:
            cats = sorted(set(t.category for t in templates))
            for cat in cats:
                st.markdown(f"**{cat}**")
                for tpl in [t for t in templates if t.category == cat]:
                    with st.expander(f"📄  {tpl.name}  ·  {tpl.subject or '(no subject)'}"):
                        st.markdown(f"**Subject:** {tpl.subject or '—'}")
                        st.code(tpl.body_html or "", language="html")
                        tc1,tc2 = st.columns(2)
                        if tc1.button("✏️ Edit",   key=f"edt_tpl_{tpl.id}", use_container_width=True):
                            st.session_state[f"edit_tpl_{tpl.id}"] = True
                        if tc2.button("🗑️ Delete", key=f"del_tpl_{tpl.id}", use_container_width=True):
                            db = get_db()
                            try:
                                obj = db.query(EmailTemplate).filter_by(id=tpl.id).first()
                                if obj: db.delete(obj); db.commit(); st.success("✅ Deleted"); st.rerun()
                            finally: db.close()
                        if st.session_state.get(f"edit_tpl_{tpl.id}"):
                            with st.form(f"ef_tpl_{tpl.id}"):
                                nn   = st.text_input("Name",    value=tpl.name)
                                cats2= ["Sales Outreach","Follow Up","Invoice","Proposal","General"]
                                nc   = st.selectbox("Category", cats2, index=cats2.index(tpl.category) if tpl.category in cats2 else 0)
                                ns   = st.text_input("Subject", value=tpl.subject or "")
                                nb   = st.text_area("Body",     value=tpl.body_html or "", height=200)
                                sv   = st.form_submit_button("💾 Save", use_container_width=True)
                            if sv:
                                db = get_db()
                                try:
                                    obj = db.query(EmailTemplate).filter_by(id=tpl.id).first()
                                    obj.name=nn; obj.category=nc; obj.subject=ns
                                    obj.body_html=nb; obj.updated_at=now_str(); db.commit()
                                    st.session_state[f"edit_tpl_{tpl.id}"] = False
                                    st.success("✅ Updated"); st.rerun()
                                finally: db.close()

# ==================================================
# EMAIL CAMPAIGNS
# ==================================================
def page_campaigns():
    st.header("📧 Email Campaigns")
    st.markdown("<br>", unsafe_allow_html=True)
    tab1, tab2, tab3 = st.tabs(["📋 All Campaigns", "➕ New Campaign", "🚫 Unsubscribes"])

    with tab1:
        db = get_db()
        try:
            campaigns = db.query(EmailCampaign).order_by(EmailCampaign.id.desc()).all()
        finally:
            db.close()
        if not campaigns:
            st.info("📭 No campaigns yet. Create one in the next tab.")
        for camp in campaigns:
            status_icon = "✅" if camp.status == "Sent" else "📝"
            with st.expander(f"{status_icon}  {camp.name}  ·  {pill(camp.status)}  ·  {camp.sent_count or 0} sent", unsafe_allow_html=True):
                st.markdown(f"**Subject:** {camp.subject}")
                st.markdown(f"**Segment:** {camp.segment}")
                st.markdown(f"**Created:** {camp.created_at[:10] if camp.created_at else '—'}  |  **Sent:** {camp.sent_at[:16] if camp.sent_at else 'Not yet'}")
                if camp.status == "Draft":
                    if st.button(f"🚀 Send Campaign Now", key=f"send_camp_{camp.id}", use_container_width=True):
                        _execute_campaign(camp)

                db2 = get_db()
                try:
                    sends = db2.query(EmailSend).filter_by(campaign_id=camp.id).all()
                finally:
                    db2.close()
                if sends:
                    ok_c  = sum(1 for s in sends if s.status=="Sent")
                    fail_c= sum(1 for s in sends if s.status=="Failed")
                    un_c  = sum(1 for s in sends if s.status=="Unsubscribed")
                    mc1,mc2,mc3 = st.columns(3)
                    mc1.metric("✅ Sent",        ok_c)
                    mc2.metric("❌ Failed",       fail_c)
                    mc3.metric("🚫 Unsubscribed", un_c)
                    df_s = pd.DataFrame([{"Recipient":s.recipient_name,"Email":s.recipient_email,
                                          "Status":s.status,"Sent At":s.sent_at} for s in sends])
                    st.dataframe(df_s, use_container_width=True, hide_index=True)

    with tab2:
        st.subheader("✉️ Create New Campaign")
        st.markdown("<br>", unsafe_allow_html=True)
        db = get_db()
        try:
            templates = db.query(EmailTemplate).all()
        finally:
            db.close()

        with st.form("create_campaign"):
            name    = st.text_input("Campaign Name *", placeholder="e.g. Round 5 Advertiser Outreach")
            tpl_opts= ["— Start Blank —"] + [t.name for t in templates]
            chosen  = st.selectbox("Pre-fill from Template (optional)", tpl_opts)
            def_subj, def_body = "", ""
            if chosen != "— Start Blank —":
                tpl = next((t for t in templates if t.name == chosen), None)
                if tpl: def_subj = tpl.subject or ""; def_body = tpl.body_html or ""
            subject = st.text_input("Subject *", value=def_subj)
            body    = st.text_area("Body (HTML or plain text) *", value=def_body, height=250,
                                   placeholder="Hi {{name}},\n\nYour message here...")
            segment = st.selectbox("Send To", ["All Contacts","All Advertisers","Active Advertisers",
                                               "All Leads","Active Leads","Everyone"])
            sub = st.form_submit_button("💾 Save as Draft", use_container_width=True)
        if sub:
            if not name or not subject or not body:
                st.error("⚠️ Name, subject, and body required")
            else:
                db = get_db()
                try:
                    db.add(EmailCampaign(name=name, subject=subject, body_html=body,
                                         segment=segment, status="Draft",
                                         created_by=st.session_state.user["username"],
                                         created_at=now_str()))
                    db.commit()
                    st.success(f"✅ '{name}' saved as draft — go to All Campaigns to send!")
                    st.rerun()
                except Exception as e:
                    db.rollback(); st.error(f"Error: {e}")
                finally:
                    db.close()

    with tab3:
        st.subheader("🚫 Unsubscribe List")
        st.markdown("<br>", unsafe_allow_html=True)
        with st.form("add_unsub"):
            ue  = st.text_input("Add email to unsubscribe list")
            sub = st.form_submit_button("🚫 Add", use_container_width=True)
        if sub and ue:
            db = get_db()
            try:
                if not db.query(Unsubscribe).filter_by(email=ue.lower().strip()).first():
                    db.add(Unsubscribe(email=ue.lower().strip(), unsubscribed_at=now_str()))
                    db.commit(); st.success(f"✅ {ue} added"); st.rerun()
                else:
                    st.warning("⚠️ Already on the list")
            finally:
                db.close()

        db = get_db()
        try:
            unsubs = db.query(Unsubscribe).order_by(Unsubscribe.unsubscribed_at.desc()).all()
        finally:
            db.close()
        st.markdown(f"<p style='color:#64748b;font-size:0.85rem;'>{len(unsubs)} unsubscribed</p>", unsafe_allow_html=True)
        for u in unsubs:
            uc1,uc2 = st.columns([4,1])
            uc1.markdown(f"<span style='color:#e2e8f0;'>🚫 {u.email}</span> <span style='color:#475569;font-size:0.8rem;'>· {u.unsubscribed_at[:10] if u.unsubscribed_at else ''}</span>", unsafe_allow_html=True)
            if uc2.button("Remove", key=f"del_unsub_{u.id}"):
                db = get_db()
                try:
                    obj = db.query(Unsubscribe).filter_by(id=u.id).first()
                    if obj: db.delete(obj); db.commit(); st.rerun()
                finally: db.close()

def _execute_campaign(camp):
    db = get_db()
    try:
        recipients = []
        seg = camp.segment

        if seg in ("All Contacts", "Everyone"):
            for c in db.query(Contact).filter(Contact.email != None, Contact.email != "").all():
                recipients.append((c.email, f"{c.first_name} {c.last_name or ''}".strip()))
        if seg in ("All Advertisers", "Everyone"):
            for a in db.query(Advertiser).filter(Advertiser.email != None, Advertiser.email != "").all():
                recipients.append((a.email, a.company))
        if seg == "Active Advertisers":
            for a in db.query(Advertiser).filter(Advertiser.email != None, Advertiser.email != "", Advertiser.status=="Active").all():
                recipients.append((a.email, a.company))
        if seg in ("All Leads", "Everyone"):
            for l in db.query(Lead).filter(Lead.email != None, Lead.email != "").all():
                recipients.append((l.email, f"{l.first_name} {l.last_name or ''}".strip()))
        if seg == "Active Leads":
            for l in db.query(Lead).filter(Lead.email != None, Lead.email != "", Lead.status.notin_(["Converted","Dead"])).all():
                recipients.append((l.email, f"{l.first_name} {l.last_name or ''}".strip()))

        # Deduplicate
        seen = set(); unique = []
        for email, name in recipients:
            if email.lower().strip() not in seen:
                seen.add(email.lower().strip()); unique.append((email, name))

        if not unique:
            st.warning("⚠️ No recipients found for this segment"); return

        prog = st.progress(0); sent_ok = 0; sent_fail = 0; total = len(unique)
        st.info(f"📤 Sending to {total} recipients...")

        for i, (email, name) in enumerate(unique):
            if is_unsubscribed(email):
                db.add(EmailSend(campaign_id=camp.id, recipient_email=email,
                                 recipient_name=name, status="Unsubscribed", sent_at=now_str()))
                db.commit(); prog.progress((i+1)/total); continue

            body = (camp.body_html or "").replace("{{name}}", name.split()[0] if name else "there")
            ok, msg = send_email_smtp(email, name, camp.subject, body)
            db.add(EmailSend(campaign_id=camp.id, recipient_email=email, recipient_name=name,
                             status="Sent" if ok else "Failed", sent_at=now_str()))
            db.commit()
            if ok: sent_ok += 1
            else:  sent_fail += 1
            prog.progress((i+1)/total)

        obj = db.query(EmailCampaign).filter_by(id=camp.id).first()
        obj.status="Sent"; obj.sent_count=sent_ok; obj.sent_at=now_str(); db.commit()
        st.success(f"🎉 Done! ✅ {sent_ok} sent · ❌ {sent_fail} failed"); st.rerun()
    finally:
        db.close()

# ==================================================
# SETTINGS
# ==================================================
def page_settings():
    st.header("⚙️ Settings")
    st.markdown("<br>", unsafe_allow_html=True)

    st.subheader("📧 SMTP Email Setup")
    st.info("""
Set these in your **Render → Environment Variables**:

| Variable | Value |
|---|---|
| `SMTP_USER` | Your Gmail address |
| `SMTP_PASS` | Gmail **App Password** (not your real password) |
| `SMTP_HOST` | `smtp.gmail.com` |
| `SMTP_PORT` | `587` |

**How to create a Gmail App Password:**
Google Account → Security → 2-Step Verification → App Passwords → Select app: Mail
    """)
    c1,c2,c3 = st.columns(3)
    c1.metric("SMTP User", os.getenv("SMTP_USER","❌ Not set"))
    c2.metric("SMTP Host", os.getenv("SMTP_HOST","smtp.gmail.com"))
    c3.metric("SMTP Port", os.getenv("SMTP_PORT","587"))

    if st.button("🧪 Send Test Email"):
        smtp_user = os.getenv("SMTP_USER","")
        if smtp_user:
            ok, msg = send_email_smtp(smtp_user, "Admin", "CRM Test Email",
                                      "<h2>✅ CRM email is working!</h2><p>Your SMTP is configured correctly.</p>")
            if ok: st.success("✅ Test email sent to your SMTP address!")
            else:  st.error(f"❌ Failed: {msg}")
        else:
            st.error("❌ SMTP_USER not set")

    st.divider()
    st.subheader("🔐 User Management")
    st.markdown("<br>", unsafe_allow_html=True)

    with st.expander("➕ Add CRM User"):
        with st.form("add_crm_user"):
            c1,c2 = st.columns(2)
            uname = c1.text_input("Username *")
            upass = c2.text_input("Password *", type="password")
            urole = st.selectbox("Role", ["admin","viewer"])
            sub   = st.form_submit_button("💾 Create User", use_container_width=True)
        if sub:
            if not uname or not upass:
                st.error("⚠️ Both fields required")
            else:
                db = get_db()
                try:
                    if db.query(CRMUser).filter_by(username=uname).first():
                        st.error("❌ Username already exists")
                    else:
                        db.add(CRMUser(username=uname, password_hash=hash_pw(upass),
                                       role=urole, created_at=now_str()))
                        db.commit(); st.success(f"✅ '{uname}' created!"); st.rerun()
                except Exception as e:
                    db.rollback(); st.error(f"Error: {e}")
                finally:
                    db.close()

    db = get_db()
    try:
        users = db.query(CRMUser).order_by(CRMUser.created_at.desc()).all()
    finally:
        db.close()
    for u in users:
        uc1,uc2,uc3 = st.columns([2,2,1])
        uc1.markdown(f"<span style='color:#e2e8f0;'>👤 **{u.username}**</span>", unsafe_allow_html=True)
        uc2.markdown(f"<span style='color:#94a3b8;'>{u.role.upper()} · Last login: {u.last_login[:10] if u.last_login else 'Never'}</span>", unsafe_allow_html=True)
        if u.username != "admin":
            if uc3.button("🗑️", key=f"del_usr_{u.id}"):
                db = get_db()
                try:
                    obj = db.query(CRMUser).filter_by(id=u.id).first()
                    if obj: db.delete(obj); db.commit(); st.rerun()
                finally: db.close()

# ==================================================
# MAIN
# ==================================================
def main_app():
    with st.sidebar:
        try: st.image("assets/logo.png", width=140)
        except: st.markdown("### 🏈 SA Footballer")
        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown(f"<span style='color:#94a3b8;font-size:0.85rem;'>👤 {st.session_state.user['username']}</span>", unsafe_allow_html=True)
        st.divider()
        page = st.radio("", [
            "📊 Overview",
            "👤 Contacts",
            "📣 Advertisers",
            "🎯 Leads",
            "📧 Campaigns",
            "⚙️ Settings",
        ], label_visibility="collapsed")
        st.divider()
        if st.button("🚪 Logout", use_container_width=True):
            logout()

    if   page == "📊 Overview":    page_overview()
    elif page == "👤 Contacts":    page_contacts()
    elif page == "📣 Advertisers": page_advertisers()
    elif page == "🎯 Leads":       page_leads()
    elif page == "📧 Campaigns":   page_campaigns()
    elif page == "⚙️ Settings":    page_settings()

# --------------------------------------------------
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if st.session_state.logged_in:
    main_app()
else:
    login_page()
